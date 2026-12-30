# etablissements/views/administrator.py
"""
Vues administrateur pour Hopital, Service, Unite, Chambre, Lit.

RÈGLE : aucune vue clinicien ici (spec §13 règle 1).
"""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import (
    ACTION_HOPITAL_CREE, ACTION_HOPITAL_MODIFIE, ACTION_HOPITAL_SUPPRIME,
    ACTION_SERVICE_CREE, ACTION_SERVICE_MODIFIE, ACTION_SERVICE_SUPPRIME,
    ACTION_UNITE_CREE, ACTION_UNITE_MODIFIE, ACTION_UNITE_SUPPRIME,
    ACTION_CHAMBRE_CREE, ACTION_CHAMBRE_MODIFIE, ACTION_CHAMBRE_SUPPRIME,
    ACTION_LIT_CREE, ACTION_LIT_MODIFIE, ACTION_LIT_SUPPRIME,
    CATEGORIE_ETABLISSEMENT,
    NIVEAU_INFO, NIVEAU_WARNING,
)
from etablissements.models import (
    Hopital, Service, Unite, Chambre, Lit, StatutLit,
)
from etablissements.forms.administrator import (
    HopitalForm, ServiceForm, UniteForm, ChambreForm, LitForm,
)


# =============================================================================
# Hopital
# =============================================================================
class HopitalAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Hopital
    template_name = 'etablissements/administrator/hopital_list.html'
    context_object_name = 'hopitaux'
    paginate_by = 25

    def get_queryset(self):
        qs = Hopital.objects.filter(is_deleted=False).annotate(
            nb_services=Count('services', filter=Q(services__is_deleted=False)),
        ).order_by('nom')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(nom__icontains=q) | Q(code__icontains=q),
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {'q': self.request.GET.get('q', '')}
        return ctx


class HopitalAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Hopital
    form_class = HopitalForm
    template_name = 'etablissements/administrator/hopital_form.html'
    success_url = reverse_lazy('etablissements_admin:hopital_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_HOPITAL_CREE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
        )
        messages.success(self.request, f"Hôpital « {self.object.nom} » créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvel hôpital"
        return ctx


class HopitalAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Hopital
    form_class = HopitalForm
    template_name = 'etablissements/administrator/hopital_form.html'
    success_url = reverse_lazy('etablissements_admin:hopital_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_HOPITAL_MODIFIE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Hôpital mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.nom}"
        return ctx


class HopitalAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Hopital
    template_name = 'etablissements/administrator/hopital_confirm_delete.html'
    context_object_name = 'hopital'
    success_url = reverse_lazy('etablissements_admin:hopital_list')

    def form_valid(self, form):
        hopital = self.get_object()

        # Garde-fou : ne pas supprimer si des services actifs existent
        if hopital.services.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer cet hôpital : il contient des services actifs.",
            )
            return redirect('etablissements_admin:hopital_list')

        hopital_pk = str(hopital.pk)
        hopital_libelle = hopital.nom
        hopital.is_deleted = True
        hopital.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_HOPITAL_SUPPRIME,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible_type='Hopital',
            cible_id=hopital_pk,
            cible_libelle=hopital_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Hôpital supprimé.")
        return redirect(self.success_url)


# =============================================================================
# Service
# =============================================================================
class ServiceAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Service
    template_name = 'etablissements/administrator/service_list.html'
    context_object_name = 'services'
    paginate_by = 25

    def get_queryset(self):
        qs = Service.objects.filter(is_deleted=False).select_related('hopital').annotate(
            nb_unites=Count('unites', filter=Q(unites__is_deleted=False), distinct=True),
            nb_chambres=Count('chambres', filter=Q(chambres__is_deleted=False), distinct=True),
        ).order_by('hopital__nom', 'nom')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(code__icontains=q))

        hopital_id = self.request.GET.get('hopital', '').strip()
        if hopital_id:
            qs = qs.filter(hopital_id=hopital_id)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'hopital': self.request.GET.get('hopital', ''),
        }
        ctx['hopitaux_choices'] = Hopital.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        return ctx


class ServiceAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = 'etablissements/administrator/service_form.html'
    success_url = reverse_lazy('etablissements_admin:service_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_SERVICE_CREE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'hopital': self.object.hopital.nom},
        )
        messages.success(self.request, f"Service « {self.object.nom} » créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouveau service"
        return ctx


class ServiceAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Service
    form_class = ServiceForm
    template_name = 'etablissements/administrator/service_form.html'
    success_url = reverse_lazy('etablissements_admin:service_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_SERVICE_MODIFIE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Service mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.nom}"
        return ctx


class ServiceAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Service
    template_name = 'etablissements/administrator/service_confirm_delete.html'
    context_object_name = 'service'
    success_url = reverse_lazy('etablissements_admin:service_list')

    def form_valid(self, form):
        service = self.get_object()

        # Garde-fou 1 : profils actifs liés à ce service
        from utilisateur.models import Profil
        if Profil.objects.filter(service=service, actif=True, is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer ce service : des utilisateurs y ont "
                "un profil actif. Désactivez d'abord leurs profils.",
            )
            return redirect('etablissements_admin:service_list')

        # Garde-fou 2 : unités ou chambres actives
        if service.unites.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer ce service : il contient des unités actives.",
            )
            return redirect('etablissements_admin:service_list')

        if service.chambres.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer ce service : il contient des chambres actives.",
            )
            return redirect('etablissements_admin:service_list')

        service_pk = str(service.pk)
        service_libelle = service.nom
        service.is_deleted = True
        service.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_SERVICE_SUPPRIME,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible_type='Service',
            cible_id=service_pk,
            cible_libelle=service_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Service supprimé.")
        return redirect(self.success_url)


# =============================================================================
# Unite
# =============================================================================
class UniteAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Unite
    template_name = 'etablissements/administrator/unite_list.html'
    context_object_name = 'unites'
    paginate_by = 25

    def get_queryset(self):
        qs = Unite.objects.filter(is_deleted=False).select_related(
            'service', 'service__hopital',
        ).annotate(
            nb_chambres=Count('chambres', filter=Q(chambres__is_deleted=False)),
        ).order_by('service__hopital__nom', 'service__nom', 'nom')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(code__icontains=q))

        service_id = self.request.GET.get('service', '').strip()
        if service_id:
            qs = qs.filter(service_id=service_id)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'service': self.request.GET.get('service', ''),
        }
        ctx['services_choices'] = Service.objects.filter(
            is_deleted=False,
        ).select_related('hopital').order_by('hopital__nom', 'nom')
        return ctx


class UniteAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Unite
    form_class = UniteForm
    template_name = 'etablissements/administrator/unite_form.html'
    success_url = reverse_lazy('etablissements_admin:unite_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_UNITE_CREE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'service': self.object.service.nom},
        )
        messages.success(self.request, f"Unité « {self.object.nom} » créée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle unité"
        return ctx


class UniteAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Unite
    form_class = UniteForm
    template_name = 'etablissements/administrator/unite_form.html'
    success_url = reverse_lazy('etablissements_admin:unite_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_UNITE_MODIFIE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Unité mise à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.nom}"
        return ctx


class UniteAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Unite
    template_name = 'etablissements/administrator/unite_confirm_delete.html'
    context_object_name = 'unite'
    success_url = reverse_lazy('etablissements_admin:unite_list')

    def form_valid(self, form):
        unite = self.get_object()
        if unite.chambres.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer cette unité : elle contient des chambres actives.",
            )
            return redirect('etablissements_admin:unite_list')

        unite_pk = str(unite.pk)
        unite_libelle = unite.nom
        unite.is_deleted = True
        unite.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_UNITE_SUPPRIME,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible_type='Unite',
            cible_id=unite_pk,
            cible_libelle=unite_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Unité supprimée.")
        return redirect(self.success_url)


# =============================================================================
# Chambre
# =============================================================================
class ChambreAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Chambre
    template_name = 'etablissements/administrator/chambre_list.html'
    context_object_name = 'chambres'
    paginate_by = 25

    def get_queryset(self):
        qs = Chambre.objects.filter(is_deleted=False).select_related(
            'service', 'service__hopital', 'unite',
        ).annotate(
            nb_lits=Count('lits', filter=Q(lits__is_deleted=False)),
        ).order_by('service__hopital__nom', 'service__nom', 'numero')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(code__icontains=q))

        service_id = self.request.GET.get('service', '').strip()
        if service_id:
            qs = qs.filter(service_id=service_id)

        unite_id = self.request.GET.get('unite', '').strip()
        if unite_id:
            qs = qs.filter(unite_id=unite_id)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'service': self.request.GET.get('service', ''),
            'unite': self.request.GET.get('unite', ''),
        }
        ctx['services_choices'] = Service.objects.filter(
            is_deleted=False,
        ).select_related('hopital').order_by('hopital__nom', 'nom')
        ctx['unites_choices'] = Unite.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        return ctx


class ChambreAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Chambre
    form_class = ChambreForm
    template_name = 'etablissements/administrator/chambre_form.html'
    success_url = reverse_lazy('etablissements_admin:chambre_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_CHAMBRE_CREE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'service': self.object.service.nom},
        )
        messages.success(self.request, f"Chambre « {self.object.nom} » créée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle chambre"
        return ctx


class ChambreAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Chambre
    form_class = ChambreForm
    template_name = 'etablissements/administrator/chambre_form.html'
    success_url = reverse_lazy('etablissements_admin:chambre_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_CHAMBRE_MODIFIE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Chambre mise à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.numero}"
        return ctx


class ChambreAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Chambre
    template_name = 'etablissements/administrator/chambre_confirm_delete.html'
    context_object_name = 'chambre'
    success_url = reverse_lazy('etablissements_admin:chambre_list')

    def form_valid(self, form):
        chambre = self.get_object()
        if chambre.lits.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer cette chambre : elle contient des lits actifs.",
            )
            return redirect('etablissements_admin:chambre_list')

        chambre_pk = str(chambre.pk)
        chambre_libelle = chambre.nom
        chambre.is_deleted = True
        chambre.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_CHAMBRE_SUPPRIME,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible_type='Chambre',
            cible_id=chambre_pk,
            cible_libelle=chambre_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Chambre supprimée.")
        return redirect(self.success_url)


# =============================================================================
# Lit
# =============================================================================
class LitAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Lit
    template_name = 'etablissements/administrator/lit_list.html'
    context_object_name = 'lits'
    paginate_by = 25

    def get_queryset(self):
        qs = Lit.objects.filter(is_deleted=False).select_related(
            'chambre', 'chambre__service', 'chambre__service__hopital', 'statut',
        ).order_by(
            'chambre__service__hopital__nom',
            'chambre__service__nom',
            'chambre__numero',
            'numero',
        )

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(numero__icontains=q) | Q(notes__icontains=q))

        chambre_id = self.request.GET.get('chambre', '').strip()
        if chambre_id:
            qs = qs.filter(chambre_id=chambre_id)

        service_id = self.request.GET.get('service', '').strip()
        if service_id:
            qs = qs.filter(chambre__service_id=service_id)

        statut_id = self.request.GET.get('statut', '').strip()
        if statut_id:
            qs = qs.filter(statut_id=statut_id)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'chambre': self.request.GET.get('chambre', ''),
            'service': self.request.GET.get('service', ''),
            'statut': self.request.GET.get('statut', ''),
        }
        ctx['chambres_choices'] = Chambre.objects.filter(
            is_deleted=False,
        ).select_related('service').order_by('service__nom', 'numero')
        ctx['services_choices'] = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        ctx['statuts_choices'] = StatutLit.objects.filter(
            is_deleted=False,
        ).order_by('libelle')
        return ctx


class LitAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Lit
    form_class = LitForm
    template_name = 'etablissements/administrator/lit_form.html'
    success_url = reverse_lazy('etablissements_admin:lit_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_LIT_CREE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'chambre': self.object.chambre.numero},
        )
        messages.success(self.request, f"Lit « {self.object.numero} » créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouveau lit"
        return ctx


class LitAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Lit
    form_class = LitForm
    template_name = 'etablissements/administrator/lit_form.html'
    success_url = reverse_lazy('etablissements_admin:lit_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_LIT_MODIFIE,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Lit mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier le lit {self.object.numero}"
        return ctx


class LitAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Lit
    template_name = 'etablissements/administrator/lit_confirm_delete.html'
    context_object_name = 'lit'
    success_url = reverse_lazy('etablissements_admin:lit_list')

    def form_valid(self, form):
        lit = self.get_object()

        # Garde-fou : ne pas supprimer un lit occupé
        # On suppose que StatutLit a un champ `code` avec 'occupe' pour occupé
        if hasattr(lit.statut, 'code') and lit.statut.code == 'occupe':
            messages.error(
                self.request,
                "Impossible de supprimer un lit occupé. Libérez-le d'abord.",
            )
            return redirect('etablissements_admin:lit_list')

        lit_pk = str(lit.pk)
        lit_libelle = f"Lit {lit.numero} — {lit.chambre.nom}"
        lit.is_deleted = True
        lit.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_LIT_SUPPRIME,
            categorie=CATEGORIE_ETABLISSEMENT,
            cible_type='Lit',
            cible_id=lit_pk,
            cible_libelle=lit_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Lit supprimé.")
        return redirect(self.success_url)




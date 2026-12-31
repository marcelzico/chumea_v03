# consultations/views/administrator.py
"""
Vues administrateur — CRUD complet, champ `patient` visible.
"""

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import (
    ACTION_VISITE_CREE, ACTION_VISITE_MODIFIE, ACTION_VISITE_CLOTURE,
    ACTION_VISITE_ANNULE, ACTION_VISITE_SUPPRIME,
    CATEGORIE_CONSULTATION, NIVEAU_INFO, NIVEAU_WARNING,
)
from consultations.models import Visite
from consultations.forms.administrator import VisiteAdministratorForm
from consultations import constants


class VisiteAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Visite
    template_name = 'consultations/administrator/visite_list.html'
    context_object_name = 'visites'
    paginate_by = 25

    def get_queryset(self):
        qs = Visite.objects.filter(is_deleted=False).select_related(
            'patient', 'service', 'id_medecin',
        ).order_by('-date', '-heure_debut')

        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(patient__nom__icontains=q)
                | Q(patient__prenom__icontains=q)
                | Q(patient__numero_patient__icontains=q)
                | Q(motif__icontains=q)
            )

        statut = (self.request.GET.get('statut') or '').strip()
        if statut:
            qs = qs.filter(statut=statut)

        type_visite = (self.request.GET.get('type_visite') or '').strip()
        if type_visite:
            qs = qs.filter(type_visite=type_visite)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'statut': self.request.GET.get('statut', ''),
            'type_visite': self.request.GET.get('type_visite', ''),
        }
        ctx['statuts_choices'] = constants.STATUT_VISITE_CHOICES
        ctx['types_choices'] = constants.TYPE_VISITE_CHOICES
        return ctx


class VisiteAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Visite
    form_class = VisiteAdministratorForm
    template_name = 'consultations/administrator/visite_form.html'
    success_url = reverse_lazy('consultations_admin:visite_list')

    def form_valid(self, form):
        form.instance.cree_par = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_VISITE_CREE,
            categorie=CATEGORIE_CONSULTATION,
            cible=self.object,
        )
        messages.success(self.request, "Visite créée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle visite"
        return ctx


class VisiteAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Visite
    form_class = VisiteAdministratorForm
    template_name = 'consultations/administrator/visite_form.html'
    success_url = reverse_lazy('consultations_admin:visite_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_VISITE_MODIFIE,
            categorie=CATEGORIE_CONSULTATION,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Visite mise à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier la visite du {self.object.date}"
        return ctx


class VisiteAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = Visite
    template_name = 'consultations/administrator/visite_detail.html'
    context_object_name = 'visite'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Admissions liées
        from parcours.models import Admission
        ctx['admissions_liees'] = Admission.objects.filter(
            visite=self.object, is_deleted=False,
        )
        return ctx


class VisiteAdministratorClotureView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        visite = get_object_or_404(Visite, pk=pk, is_deleted=False)
        conclusion = request.POST.get('conclusion', '').strip()
        decision = request.POST.get('decision', '').strip()
        visite.clore(conclusion=conclusion, decision=decision)
        log_evenement(
            request=request,
            action=ACTION_VISITE_CLOTURE,
            categorie=CATEGORIE_CONSULTATION,
            cible=visite,
        )
        messages.success(request, "Visite clôturée.")
        return redirect('consultations_admin:visite_detail', pk=visite.pk)


class VisiteAdministratorAnnulerView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        visite = get_object_or_404(Visite, pk=pk, is_deleted=False)
        visite.statut = 'annulee'
        visite.save(update_fields=['statut', 'updated_at'])
        log_evenement(
            request=request,
            action=ACTION_VISITE_ANNULE,
            categorie=CATEGORIE_CONSULTATION,
            cible=visite,
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, "Visite annulée.")
        return redirect('consultations_admin:visite_detail', pk=visite.pk)


class VisiteAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Visite
    template_name = 'consultations/administrator/visite_confirm_delete.html'
    context_object_name = 'visite'
    success_url = reverse_lazy('consultations_admin:visite_list')

    def form_valid(self, form):
        visite = self.get_object()

        # Garde-fou : ne pas supprimer si des admissions sont liées
        from parcours.models import Admission, EpisodeATU
        if Admission.objects.filter(visite=visite, is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer cette visite : des admissions y sont liées.",
            )
            return redirect('consultations_admin:visite_detail', pk=visite.pk)

        if EpisodeATU.objects.filter(visite=visite, is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer cette visite : des épisodes ATU y sont liés.",
            )
            return redirect('consultations_admin:visite_detail', pk=visite.pk)

        pk = str(visite.pk)
        libelle = str(visite)
        visite.is_deleted = True
        visite.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_VISITE_SUPPRIME,
            categorie=CATEGORIE_CONSULTATION,
            cible_type='Visite',
            cible_id=pk,
            cible_libelle=libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Visite supprimée.")
        return redirect(self.success_url)



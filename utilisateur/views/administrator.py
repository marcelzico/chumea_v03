# utilisateur/views/administrator.py
"""
Vues administrateur CHUMEA pour Utilisateur et Profil.

RÈGLE : aucune vue clinicien ici (spec §13 règle 1).
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.crypto import get_random_string
from django.views import View
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from utilisateur.constants import (
    PROFIL_CHOICES,
    PROFILS_ADMINISTRATEUR,
)
from utilisateur.models import Utilisateur, Profil
from utilisateur.forms.administrator import (
    UtilisateurCreateForm,
    UtilisateurUpdateForm,
    ProfilForm,
)

from audit.services import log_evenement
from audit.constants import (
    ACTION_UTILISATEUR_CREE, ACTION_UTILISATEUR_MODIFIE,
    ACTION_UTILISATEUR_SUPPRIME, ACTION_UTILISATEUR_MDP_REINIT,
    ACTION_PROFIL_CREE, ACTION_PROFIL_MODIFIE, ACTION_PROFIL_SUPPRIME,
    CATEGORIE_UTILISATEUR, CATEGORIE_PROFIL,
    NIVEAU_INFO, NIVEAU_WARNING, NIVEAU_CRITICAL,
)

# =============================================================================
# Utilisateur — liste
# =============================================================================
class UtilisateurAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Utilisateur
    template_name = 'utilisateur/administrator/user_list.html'
    context_object_name = 'utilisateurs'
    paginate_by = 25

    def get_queryset(self):
        qs = Utilisateur.objects.filter(is_deleted=False).order_by('nom', 'prenom')

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(email__icontains=q)
                | Q(nom__icontains=q)
                | Q(prenom__icontains=q)
                | Q(telephone__icontains=q)
            )

        actif = self.request.GET.get('actif')
        if actif == '1':
            qs = qs.filter(is_active=True)
        elif actif == '0':
            qs = qs.filter(is_active=False)

        role = self.request.GET.get('role', '').strip()
        if role:
            qs = qs.filter(profils__profil=role, profils__actif=True,
                           profils__is_deleted=False).distinct()

        service_id = self.request.GET.get('service', '').strip()
        if service_id:
            qs = qs.filter(profils__service_id=service_id, profils__actif=True,
                           profils__is_deleted=False).distinct()

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'actif': self.request.GET.get('actif', ''),
            'role': self.request.GET.get('role', ''),
            'service': self.request.GET.get('service', ''),
        }
        ctx['profils_choices'] = PROFIL_CHOICES
        from etablissements.models import Service
        ctx['services_choices'] = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        return ctx


# =============================================================================
# Utilisateur — création
# =============================================================================
class UtilisateurAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Utilisateur
    form_class = UtilisateurCreateForm
    template_name = 'utilisateur/administrator/user_form.html'
    success_url = reverse_lazy('utilisateur_admin:user_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_UTILISATEUR_CREE,
            categorie=CATEGORIE_UTILISATEUR,
            cible=self.object,
            metadata={'email': self.object.email},
        )
        messages.success(self.request, f"Utilisateur « {self.object.nom_complet} » créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvel utilisateur"
        ctx['mode'] = 'create'
        return ctx


# =============================================================================
# Utilisateur — modification
# =============================================================================
class UtilisateurAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Utilisateur
    form_class = UtilisateurUpdateForm
    template_name = 'utilisateur/administrator/user_form.html'

    def get_queryset(self):
        return Utilisateur.objects.filter(
            is_deleted=False,
            visible_pour_admin=True,
        )
        
    def get_success_url(self):
        return reverse('utilisateur_admin:user_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_UTILISATEUR_MODIFIE,
            categorie=CATEGORIE_UTILISATEUR,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Utilisateur mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.nom_complet}"
        ctx['mode'] = 'update'
        return ctx


# =============================================================================
# Utilisateur — détail
# =============================================================================
class UtilisateurAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = Utilisateur
    template_name = 'utilisateur/administrator/user_detail.html'
    context_object_name = 'utilisateur'

    def get_queryset(self):
        return Utilisateur.objects.filter(is_deleted=False, visible_pour_admin=True,)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['profils'] = self.object.profils.filter(
            is_deleted=False,
        ).select_related('service').order_by('-actif', 'profil')
        return ctx


# =============================================================================
# Utilisateur — suppression (soft)
# =============================================================================
class UtilisateurAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Utilisateur
    template_name = 'utilisateur/administrator/user_confirm_delete.html'
    context_object_name = 'utilisateur'
    success_url = reverse_lazy('utilisateur_admin:user_list')

    def get_queryset(self):
        return Utilisateur.objects.filter(
            is_deleted=False,
            visible_pour_admin=True,
        )
    
    def form_valid(self, form):
        utilisateur = self.get_object()
        if self._est_dernier_administrateur(utilisateur):
            messages.error(self.request, "...")
            return redirect('utilisateur_admin:user_detail', pk=utilisateur.pk)

        user_pk = str(utilisateur.pk)
        user_libelle = utilisateur.nom_complet
        user_email = utilisateur.email

        utilisateur.is_deleted = True
        utilisateur.is_active = False
        utilisateur.save(update_fields=['is_deleted', 'is_active', 'updated_at'])
        utilisateur.profils.filter(is_deleted=False).update(is_deleted=True)

        log_evenement(
            request=self.request,
            action=ACTION_UTILISATEUR_SUPPRIME,
            categorie=CATEGORIE_UTILISATEUR,
            cible_type='Utilisateur',
            cible_id=user_pk,
            cible_libelle=user_libelle,
            metadata={'email': user_email, 'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, f"Utilisateur « {utilisateur.nom_complet} » supprimé.")
        return redirect(self.success_url)

    def _est_dernier_administrateur(self, utilisateur):
        """
        Vrai si `utilisateur` est le seul à avoir un profil administrateur
        actif parmi tous les utilisateurs actifs non supprimés.
        """
        autres_admins = Utilisateur.objects.filter(
            is_deleted=False,
            is_active=True,
            profils__profil__in=PROFILS_ADMINISTRATEUR,
            profils__actif=True,
            profils__is_deleted=False,
        ).exclude(pk=utilisateur.pk).distinct()

        # L'utilisateur lui-même est-il admin actif ?
        est_admin = utilisateur.profils_actifs().filter(
            profil__in=PROFILS_ADMINISTRATEUR,
        ).exists()

        return est_admin and not autres_admins.exists()


# =============================================================================
# Utilisateur — réinitialisation du mot de passe par l'admin
# =============================================================================
class UtilisateurAdministratorPasswordResetView(AdministratorRequiredMixin, View):
    """
    GET  /administration/utilisateurs/<pk>/mot-de-passe/  → confirmation
    POST                                                → génère un mot de passe
    """

    template_name = 'utilisateur/administrator/user_password_reset.html'

    def get(self, request, pk):
        utilisateur = get_object_or_404(
            Utilisateur,
            pk=pk,
            is_deleted=False,
            visible_pour_admin=True,
        )
        return render(request, self.template_name, {
            'utilisateur': utilisateur,
            'mode': 'confirm',
        })

    def post(self, request, pk):
        utilisateur = get_object_or_404(Utilisateur, pk=pk, is_deleted=False)
        nouveau_mdp = get_random_string(length=12)
        utilisateur.set_password(nouveau_mdp)
        utilisateur.save(update_fields=['password', 'updated_at'])

        log_evenement(
            request=request,
            action=ACTION_UTILISATEUR_MDP_REINIT,
            categorie=CATEGORIE_UTILISATEUR,
            cible=utilisateur,
            metadata={'email': utilisateur.email},
            niveau=NIVEAU_CRITICAL,
        )

        return render(request, self.template_name, {
            'utilisateur': utilisateur,
            'mode': 'done',
            'nouveau_mdp': nouveau_mdp,
        })
        

# =============================================================================
# Profil — liste
# =============================================================================
class ProfilAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Profil
    template_name = 'utilisateur/administrator/profil_list.html'
    context_object_name = 'profils'
    paginate_by = 25

    def get_queryset(self):
        qs = (
            Profil.objects
            .filter(
                is_deleted=False,
                utilisateur__is_deleted=False,
                utilisateur__visible_pour_admin=True,
            )
            .select_related('utilisateur', 'service')
            .order_by('utilisateur__nom', 'utilisateur__prenom', 'profil')
        )

        role = self.request.GET.get('role', '').strip()
        if role:
            qs = qs.filter(profil=role)

        service_id = self.request.GET.get('service', '').strip()
        if service_id:
            qs = qs.filter(service_id=service_id)

        actif = self.request.GET.get('actif')
        if actif == '1':
            qs = qs.filter(actif=True)
        elif actif == '0':
            qs = qs.filter(actif=False)

        user_pk = self.request.GET.get('utilisateur', '').strip()
        if user_pk:
            qs = qs.filter(utilisateur_id=user_pk)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'role': self.request.GET.get('role', ''),
            'service': self.request.GET.get('service', ''),
            'actif': self.request.GET.get('actif', ''),
            'utilisateur': self.request.GET.get('utilisateur', ''),
        }
        ctx['profils_choices'] = PROFIL_CHOICES
        from etablissements.models import Service
        ctx['services_choices'] = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        ctx['utilisateurs_choices'] = Utilisateur.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        return ctx


# =============================================================================
# Profil — création
# =============================================================================
class ProfilAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Profil
    form_class = ProfilForm
    template_name = 'utilisateur/administrator/profil_form.html'

    def get_initial(self):
        initial = super().get_initial()
        user_pk = self.request.GET.get('utilisateur')
        if user_pk:
            initial['utilisateur'] = user_pk
        return initial

    def get_success_url(self):
        # Retour au détail de l'utilisateur si on a un utilisateur
        if self.object and self.object.utilisateur_id:
            return reverse(
                'utilisateur_admin:user_detail',
                kwargs={'pk': self.object.utilisateur_id},
            )
        return reverse('utilisateur_admin:profil_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_PROFIL_CREE,
            categorie=CATEGORIE_PROFIL,
            cible=self.object,
            metadata={
                'utilisateur': self.object.utilisateur.nom_complet,
                'profil': self.object.profil,
                'service': self.object.service.nom,
            },
        )
        messages.success(self.request, "Profil créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouveau profil"
        ctx['mode'] = 'create'
        return ctx


# =============================================================================
# Profil — modification
# =============================================================================
class ProfilAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Profil
    form_class = ProfilForm
    template_name = 'utilisateur/administrator/profil_form.html'

    def get_queryset(self):
        return Profil.objects.filter(
            is_deleted=False,
            utilisateur__is_deleted=False,
            utilisateur__visible_pour_admin=True,
        )

    def get_success_url(self):
        if self.object and self.object.utilisateur_id:
            return reverse(
                'utilisateur_admin:user_detail',
                kwargs={'pk': self.object.utilisateur_id},
            )
        return reverse('utilisateur_admin:profil_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_PROFIL_MODIFIE,
            categorie=CATEGORIE_PROFIL,
            cible=self.object,
            metadata={
                'utilisateur': self.object.utilisateur.nom_complet,
                'champs_modifies': list(form.changed_data),
            },
        )
        messages.success(self.request, "Profil mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier le profil"
        ctx['mode'] = 'update'
        return ctx


# =============================================================================
# Profil — suppression (soft)
# =============================================================================
class ProfilAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Profil
    template_name = 'utilisateur/administrator/profil_confirm_delete.html'
    context_object_name = 'profil'

    def get_queryset(self):
        return Profil.objects.filter(
            is_deleted=False,
            utilisateur__is_deleted=False,
            utilisateur__visible_pour_admin=True,
        )
    
    def get_success_url(self):
        if self.object.utilisateur_id:
            return reverse(
                'utilisateur_admin:user_detail',
                kwargs={'pk': self.object.utilisateur_id},
            )
        return reverse('utilisateur_admin:profil_list')

    def form_valid(self, form):
        profil = self.get_object()
        profil_pk = str(profil.pk)
        profil_libelle = f"{profil.utilisateur.nom_complet} — {profil.get_profil_display()}"
        profil.is_deleted = True
        profil.actif = False
        profil.save(update_fields=['is_deleted', 'actif', 'updated_at'])

        log_evenement(
            request=self.request,
            action=ACTION_PROFIL_SUPPRIME,
            categorie=CATEGORIE_PROFIL,
            cible_type='Profil',
            cible_id=profil_pk,
            cible_libelle=profil_libelle,
            metadata={
                'utilisateur': profil.utilisateur.nom_complet,
                'profil': profil.profil,
                'service': profil.service.nom,
            },
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Profil supprimé.")
        return redirect(self.get_success_url())


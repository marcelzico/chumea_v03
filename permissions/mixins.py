# permissions/mixins.py
"""
Mixins réutilisables pour les vues Administrator et Clinician.

RÈGLE : aucune référence à `is_superuser` dans ce module.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from .services import (
    filter_queryset_by_service,
    require_service_access,
    get_user_services,
)


# =============================================================================
# Mixins d'accès par espace
# =============================================================================
class AdministratorRequiredMixin(LoginRequiredMixin):
    """
    Restreint aux utilisateurs ayant AU MOINS UN profil actif dont le rôle
    appartient à PROFILS_ADMINISTRATEUR.

    - N'utilise JAMAIS is_superuser ni is_staff.
    - Ne redirige JAMAIS vers /admin/.
    - Lève PermissionDenied (403) sinon.
    """
    raise_exception = True

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_administrator():
            raise PermissionDenied(
                "Accès réservé aux administrateurs CHUMEA. "
                "Votre compte n'a pas de profil administrateur actif."
            )
        return super().dispatch(request, *args, **kwargs)


class ClinicianRequiredMixin(LoginRequiredMixin):
    """
    Restreint aux utilisateurs ayant AU MOINS UN profil actif dont le rôle
    appartient à PROFILS_CLINICIEN.

    - N'utilise JAMAIS is_superuser.
    - Ne redirige JAMAIS vers /admin/.
    - Lève PermissionDenied (403) sinon.
    """
    raise_exception = True

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_clinician():
            raise PermissionDenied(
                "Accès réservé aux cliniciens CHUMEA. "
                "Votre compte n'a pas de profil clinicien actif."
            )
        return super().dispatch(request, *args, **kwargs)


# =============================================================================
# Mixins de portée par service
# =============================================================================
class ServiceScopeQuerysetMixin:
    """
    À combiner avec ListView. Filtre `get_queryset()` pour ne garder que
    les objets des services de l'utilisateur.

    Attributs configurables :
    - service_field : chemin vers le Service (ex. 'service', 'admission__service').
      Si None, détection automatique (voir `filter_queryset_by_service`).
    """
    service_field = None

    def get_queryset(self):
        qs = super().get_queryset()
        return filter_queryset_by_service(
            self.request.user, qs, service_field=self.service_field,
        )


class ServiceScopeObjectMixin:
    """
    À combiner avec DetailView / UpdateView / DeleteView.
    Vérifie que l'objet récupéré appartient à un service de l'utilisateur.
    """
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        require_service_access(self.request.user, obj)
        return obj


# =============================================================================
# Mixin de contexte patient (côté clinicien)
# =============================================================================
class ClinicianPatientContextMixin:
    """
    Pour les vues clinicien qui travaillent dans le contexte d'un patient.

    - Récupère le patient depuis l'URL (`patient_pk`).
    - L'injecte dans `self.patient` et dans le contexte du template.
    - ⚠️ Ne vérifie PAS l'accès complet — c'est aux vues de le faire via
      `patients.permissions.patient_acces_clinique_complet()` (Couches 2/3/4).
      La Couche 1 (identité) est déjà ouverte à tout clinicien.
    """
    patient_url_kwarg = 'patient_pk'
    patient = None

    def dispatch(self, request, *args, **kwargs):
        from patients.models import Patient
        patient_pk = kwargs.get(self.patient_url_kwarg)
        if patient_pk:
            self.patient = get_object_or_404(Patient, pk=patient_pk)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.patient:
            ctx['patient'] = self.patient
        return ctx


# =============================================================================
# Mixin de formulaire scopé
# =============================================================================
class ServiceScopedFormMixin:
    """
    À combiner avec CreateView / UpdateView côté clinicien.
    Limite les choix des champs ForeignKey vers Service aux services
    accessibles par l'utilisateur.

    Attribut configurable :
    - service_form_fields : tuple de noms de champs de formulaire à restreindre.
      Défaut : ('service',).
    """
    service_form_fields = ('service',)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        user = self.request.user
        services = get_user_services(user)
        for field_name in self.service_form_fields:
            if hasattr(form, 'fields') and field_name in form.fields:
                form.fields[field_name].queryset = services
        return form


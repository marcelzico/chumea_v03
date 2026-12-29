# permissions/mixins.py
"""
Mixins réutilisables pour les vues Administrator et Clinician.
"""

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from .services import (
    filter_queryset_by_service,
    user_can_access_object,
    require_service_access,
    get_user_services,
)


class AdministratorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Autorise uniquement les utilisateurs ayant un profil administrateur
    (ou superuser).
    """
    def test_func(self):
        user = self.request.user
        return user.is_superuser or (
            hasattr(user, 'is_administrator') and user.is_administrator()
        )

    def handle_no_permission(self):
        raise PermissionDenied("Accès réservé aux administrateurs.")


class ClinicianRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Autorise uniquement les utilisateurs ayant un profil clinicien
    (ou superuser).
    """
    def test_func(self):
        user = self.request.user
        return user.is_superuser or (
            hasattr(user, 'is_clinician') and user.is_clinician()
        )

    def handle_no_permission(self):
        raise PermissionDenied("Accès réservé aux cliniciens.")


class ServiceScopeQuerysetMixin:
    """
    À utiliser sur les ListView / DetailView / UpdateView…
    Filtre automatiquement le queryset selon les services de l'utilisateur.
    """
    def get_queryset(self):
        qs = super().get_queryset()
        return filter_queryset_by_service(self.request.user, qs)


class ServiceScopeObjectMixin:
    """
    Vérifie que l'utilisateur a le droit d'accéder à l'objet
    (DetailView, UpdateView, DeleteView…).
    """
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        require_service_access(self.request.user, obj)
        return obj


class ClinicianPatientContextMixin:
    """
    Pour les vues clinicien qui travaillent dans le contexte d'un patient.
    Récupère le patient depuis l'URL (patient_pk) et le met à disposition.
    """
    patient_url_kwarg = 'patient_pk'
    patient = None

    def dispatch(self, request, *args, **kwargs):
        from patients.models import Patient
        patient_pk = kwargs.get(self.patient_url_kwarg)
        if patient_pk:
            self.patient = get_object_or_404(Patient, pk=patient_pk)
            # On pourrait aussi vérifier ici que le clinicien
            # a le droit de voir ce patient (via ses admissions/services)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.patient:
            ctx['patient'] = self.patient
        return ctx


class ServiceScopedFormMixin:
    """
    Pour les CreateView / UpdateView côté clinicien.
    Limite les choix de Service dans le formulaire
    aux services autorisés de l'utilisateur.
    """
    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        user = self.request.user

        if hasattr(form, 'fields') and 'service' in form.fields:
            form.fields['service'].queryset = get_user_services(user)

        return form



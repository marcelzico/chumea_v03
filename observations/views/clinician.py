# observations/views/clinician.py
"""
Vues clinicien — observation initiale et saisie des signes.
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, UpdateView, DetailView

from permissions.mixins import ClinicianRequiredMixin, ClinicianPatientContextMixin
from patients.models import Patient
from patients.permissions import patient_acces_clinique_complet
from audit.services import log_evenement
from audit.constants import (
    ACTION_OBSERVATION_CREE, ACTION_OBSERVATION_MODIFIE,
    ACTION_OBSERVATION_VALIDE, ACTION_OBSERVATION_REJETE,
    CATEGORIE_OBSERVATION, NIVEAU_WARNING,
)
from observations.models import ObservationInstance
from observations.forms.clinician import ObservationInstanceClinicianForm
from observations.permissions import (
    user_can_access_observation,
    user_can_valider_observation,
    user_can_modifier_observation,
)
from observations.services import (
    creer_observation_instance,
    materialiser_observation,
)


class ObservationInstanceClinicianCreateView(
    ClinicianRequiredMixin, ClinicianPatientContextMixin, CreateView,
):
    model = ObservationInstance
    form_class = ObservationInstanceClinicianForm
    template_name = 'observations/clinician/instance_form.html'

    def dispatch(self, request, *args, **kwargs):
        patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, patient):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        statut_validation = 'en_attente' if user.is_under_supervision() else 'valide'
        instance = creer_observation_instance(
            patient=self.patient,
            template=form.cleaned_data['template'],
            cree_par=user,
            type_observation=form.cleaned_data.get('type_observation', 'consultation'),
            statut_validation=statut_validation,
        )
        # Mettre à jour les champs restants
        for field in ('date_heure', 'statut', 'conclusion'):
            if field in form.cleaned_data:
                setattr(instance, field, form.cleaned_data[field])
        instance.save()

        log_evenement(
            request=self.request,
            action=ACTION_OBSERVATION_CREE,
            categorie=CATEGORIE_OBSERVATION,
            cible=instance,
        )
        messages.success(self.request, "Observation créée.")
        self.object = instance
        return redirect('observations_clinician:instance_detail', pk=instance.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle observation"
        return ctx


class ObservationInstanceClinicianDetailView(ClinicianRequiredMixin, DetailView):
    model = ObservationInstance
    template_name = 'observations/clinician/instance_detail.html'
    context_object_name = 'instance'

    def get_object(self, queryset=None):
        instance = get_object_or_404(ObservationInstance, pk=self.kwargs['pk'])
        if not user_can_access_observation(self.request.user, instance):
            raise PermissionDenied
        # Idempotent : s'assure que la structure est matérialisée
        materialiser_observation(instance)
        return instance

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        instance = self.object
        ctx['peut_valider'] = user_can_valider_observation(self.request.user, instance)
        ctx['peut_modifier'] = user_can_modifier_observation(self.request.user, instance)
        ctx['appareils'] = instance.appareils.filter(is_deleted=False).order_by('ordre')
        return ctx


class ObservationInstanceClinicianValiderView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        instance = get_object_or_404(ObservationInstance, pk=pk)
        if not user_can_valider_observation(request.user, instance):
            raise PermissionDenied
        instance.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_OBSERVATION_VALIDE,
            categorie=CATEGORIE_OBSERVATION,
            cible=instance,
        )
        messages.success(request, "Observation validée.")
        return redirect('observations_clinician:instance_detail', pk=instance.pk)


class ObservationInstanceClinicianRejeterView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        instance = get_object_or_404(ObservationInstance, pk=pk)
        if not user_can_valider_observation(request.user, instance):
            raise PermissionDenied
        motif = request.POST.get('motif', '').strip()
        if not motif:
            messages.error(request, "Un motif de rejet est obligatoire.")
            return redirect('observations_clinician:instance_detail', pk=instance.pk)
        instance.rejeter(request.user, motif)
        log_evenement(
            request=request,
            action=ACTION_OBSERVATION_REJETE,
            categorie=CATEGORIE_OBSERVATION,
            cible=instance,
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, "Observation rejetée.")
        return redirect('observations_clinician:instance_detail', pk=instance.pk)



from observations.views.saisie import SaisieObservationView


class ObservationInstanceClinicianSaisieView(SaisieObservationView):
    """Saisie des signes pour une observation (hérite de SaisieObservationView)."""
    template_name = 'observations/clinician/instance_saisie.html'

    def get(self, request, pk):
        return super().get(request, pk)

    def post(self, request, pk):
        return super().post(request, pk)





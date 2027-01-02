# observations/views/clinician.py
"""
Vues clinicien — observation initiale et saisie des signes.
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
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
from observations.views.saisie import SaisieObservationView


class ObservationInstanceClinicianCreateView(
    ClinicianRequiredMixin, ClinicianPatientContextMixin, View,
):
    """
    Création d'une observation initiale depuis le dossier patient.

    Contexte automatique :
    - Si le patient a une visite `en_cours` dans un service de l'utilisateur
      → injectée dans `visite`
    - Si le patient a une admission `valide` active dans un service de
      l'utilisateur → injectée dans `admission`
    - Le médecin peut override (choisir explicitement une autre visite/admission)
      via le formulaire.

    Flux :
    - GET  : affiche le formulaire (choix du template)
    - POST : crée l'instance, matérialise, redirige vers `instance_saisie`
    """
    template_name = 'observations/clinician/instance_form.html'

    def dispatch(self, request, *args, **kwargs):
        patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, patient):
            raise PermissionDenied
        self.patient = patient
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        from permissions.services import get_user_services
        from observations.models import ObservationTemplate
        from observations.forms.clinician import ObservationInstanceClinicianForm

        services = get_user_services(request.user)

        # Templates actifs du service de l'utilisateur
        templates = ObservationTemplate.objects.filter(
            is_deleted=False, est_actif=True,
            service__in=services,
        ).select_related('service').order_by('service__nom', 'nom')

        # Visite en cours du patient (dans un service de l'utilisateur)
        from consultations.models import Visite
        visite_en_cours = Visite.objects.filter(
            patient=self.patient,
            statut='en_cours',
            service__in=services,
            is_deleted=False,
        ).select_related('service').first()

        # Admission active du patient (validée) dans un service de l'utilisateur
        from parcours.models import Admission
        admission_active = Admission.objects.filter(
            patient=self.patient,
            statut='valide',
            service__in=services,
            is_deleted=False,
        ).select_related('service').first()

        form = ObservationInstanceClinicianForm(user=request.user)
        return render(request, self.template_name, {
            'patient': self.patient,
            'form': form,
            'templates_disponibles': templates,
            'visite_en_cours': visite_en_cours,
            'admission_active': admission_active,
            'titre': "Nouvelle observation",
        })

    def post(self, request, *args, **kwargs):
        from observations.services import creer_observation_instance
        from observations.models import ObservationTemplate
        from observations.forms.clinician import ObservationInstanceClinicianForm

        form = ObservationInstanceClinicianForm(request.POST, user=request.user)
        if not form.is_valid():
            return render(request, self.template_name, {
                'patient': self.patient,
                'form': form,
                'titre': "Nouvelle observation",
            })

        user = request.user
        statut_validation = 'en_attente' if user.is_under_supervision() else 'valide'

        # Contexte : visite / admission
        visite_id = request.POST.get('visite')
        admission_id = request.POST.get('admission')
        visite = None
        admission = None
        if visite_id:
            from consultations.models import Visite
            visite = Visite.objects.filter(pk=visite_id, patient=self.patient).first()
        if admission_id:
            from parcours.models import Admission
            admission = Admission.objects.filter(pk=admission_id, patient=self.patient).first()

        instance = creer_observation_instance(
            patient=self.patient,
            template=form.cleaned_data['template'],
            cree_par=user,
            visite=visite,
            admission=admission,
            type_observation=form.cleaned_data.get('type_observation', 'consultation'),
            statut_validation=statut_validation,
        )
        # Mise à jour des champs restants
        for field in ('date_heure', 'statut', 'conclusion'):
            if field in form.cleaned_data and form.cleaned_data[field]:
                setattr(instance, field, form.cleaned_data[field])
        instance.save()

        log_evenement(
            request=request,
            action=ACTION_OBSERVATION_CREE,
            categorie=CATEGORIE_OBSERVATION,
            cible=instance,
            metadata={
                'template': instance.template.nom,
                'visite': str(visite.pk) if visite else None,
                'admission': str(admission.pk) if admission else None,
            },
        )
        messages.success(
            request,
            "Observation créée. Vous pouvez maintenant saisir les signes.",
        )
        # ⚠️ Redirection DIRECTE vers la page de saisie (flux B demandé)
        return redirect('observations_clinician:instance_saisie', pk=instance.pk)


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


class ObservationInstanceClinicianSaisieView(SaisieObservationView):
    """Saisie des signes pour une observation (hérite de SaisieObservationView)."""
    template_name = 'observations/clinician/instance_saisie.html'

    def get(self, request, pk):
        return super().get(request, pk)

    def post(self, request, pk):
        return super().post(request, pk)





# parcours/views/clinician.py
"""
Vues clinicien — patient injecté depuis l'URL, PAS de champ `patient`.

RÈGLE spec §5.3 / §13 règle 2.
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, UpdateView, DetailView, ListView

from permissions.mixins import ClinicianRequiredMixin, ClinicianPatientContextMixin
from patients.models import Patient
from patients.permissions import patient_acces_clinique_complet
from audit.services import log_evenement
from audit.constants import (
    ACTION_ATU_CREE, ACTION_ADMISSION_CREE, ACTION_ADMISSION_VALIDE,
    ACTION_HOSPITALISATION_CREE, ACTION_MOUVEMENT_CREE,
    ACTION_SORTIE_CREE, ACTION_DECES_CREE,
    CATEGORIE_PARCOURS, NIVEAU_WARNING,
)
from parcours.models import (
    EpisodeATU, Admission, Hospitalisation, MouvementPatient, Sortie, Deces,
)
from parcours.forms.clinician import (
    EpisodeATUClinicianForm, AdmissionClinicianForm,
    HospitalisationClinicianForm, MouvementClinicianForm,
    SortieClinicianForm, DecesClinicianForm,
)
from parcours.permissions import (
    user_can_access_admission,
    user_can_valider_admission,
    user_can_modifier_admission,
)


# =============================================================================
# Création d'épisode ATU depuis le dossier patient
# =============================================================================
class EpisodeATUClinicianCreateView(
    ClinicianRequiredMixin, ClinicianPatientContextMixin, CreateView,
):
    model = EpisodeATU
    form_class = EpisodeATUClinicianForm
    template_name = 'parcours/clinician/atu_form.html'

    def dispatch(self, request, *args, **kwargs):
        patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, patient):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        # ⚠️ CORRIGÉ : plus besoin de créer une Visite.
        # L'épisode ATU peut exister sans visite (patient anonyme ou
        # arrivée directe aux urgences).
        # On tente juste de rattacher une visite existante si elle existe.
        if not form.instance.visite_id:
            try:
                from consultations.models import Visite
                visite = Visite.objects.filter(
                    patient=self.patient,
                    is_deleted=False,
                ).order_by('-id').first()
                if visite:
                    form.instance.visite = visite
            except Exception:
                # L'app consultations n'existe pas encore — on ignore
                pass

        form.instance.cree_par = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_ATU_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Épisode ATU créé.")
        return response

    def get_success_url(self):
        return reverse('patients_clinician:dossier', kwargs={'patient_pk': self.patient.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvel épisode ATU"
        return ctx
    

# =============================================================================
# Création d'admission depuis le dossier patient
# =============================================================================
class AdmissionClinicianCreateView(
    ClinicianRequiredMixin, ClinicianPatientContextMixin, CreateView,
):
    model = Admission
    form_class = AdmissionClinicianForm
    template_name = 'parcours/clinician/admission_form.html'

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
        form.instance.patient = self.patient
        form.instance.id_utilisateur_enregistreur = self.request.user

        # Workflow de validation
        if self.request.user.is_under_supervision():
            form.instance.statut = 'en_attente'
        else:
            form.instance.statut = 'valide'
            form.instance.id_utilisateur_validateur = self.request.user
            from django.utils import timezone
            form.instance.date_heure_validation = timezone.now()

        # ⚠️ NOUVEAU : lier automatiquement l'épisode ATU en cours s'il existe
        # (facilite le parcours, mais reste optionnel)
        episode = EpisodeATU.objects.filter(
            visite__patient=self.patient,
            statut_episode='en_cours',
            is_deleted=False,
        ).first()
        if episode:
            form.instance.episode_atu = episode

        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_ADMISSION_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            metadata={'numero_admission': self.object.numero_admission},
        )
        messages.success(
            self.request,
            f"Admission {self.object.numero_admission} créée"
            + (" (en attente de validation)." if form.instance.statut == 'en_attente' else "."),
        )
        return response

    def get_success_url(self):
        return reverse('patients_clinician:dossier', kwargs={'patient_pk': self.patient.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle admission"
        return ctx


# =============================================================================
# Détail admission clinicien
# =============================================================================
class AdmissionClinicianDetailView(ClinicianRequiredMixin, DetailView):
    model = Admission
    template_name = 'parcours/clinician/admission_detail.html'
    context_object_name = 'admission'

    def get_object(self, queryset=None):
        admission = get_object_or_404(Admission, pk=self.kwargs['pk'])
        if not user_can_access_admission(self.request.user, admission):
            raise PermissionDenied
        return admission

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        admission = self.object
        ctx['peut_valider'] = user_can_valider_admission(self.request.user, admission)
        ctx['peut_modifier'] = user_can_modifier_admission(self.request.user, admission)
        ctx['hospitalisations'] = admission.hospitalisations.filter(is_deleted=False)
        ctx['mouvements'] = MouvementPatient.objects.filter(
            admission=admission, is_deleted=False,
        ).order_by('-date_heure')
        ctx['sorties'] = admission.sorties.filter(is_deleted=False)
        return ctx


# =============================================================================
# Validation admission
# =============================================================================
class AdmissionClinicianValiderView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        admission = get_object_or_404(Admission, pk=pk)
        if not user_can_valider_admission(request.user, admission):
            raise PermissionDenied
        admission.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_ADMISSION_VALIDE,
            categorie=CATEGORIE_PARCOURS,
            cible=admission,
        )
        messages.success(request, f"Admission {admission.numero_admission} validée.")
        return redirect('parcours_clinician:admission_detail', pk=admission.pk)


# =============================================================================
# Hospitalisation depuis une admission
# =============================================================================
class HospitalisationClinicianCreateView(
    ClinicianRequiredMixin, CreateView,
):
    model = Hospitalisation
    form_class = HospitalisationClinicianForm
    template_name = 'parcours/clinician/hospitalisation_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.admission = get_object_or_404(Admission, pk=kwargs['admission_pk'])
        if not user_can_access_admission(request.user, self.admission):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.admission = self.admission
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_HOSPITALISATION_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Hospitalisation créée.")
        return response

    def get_success_url(self):
        return reverse('parcours_clinician:admission_detail', kwargs={'pk': self.admission.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['admission'] = self.admission
        ctx['titre'] = "Entrée en hospitalisation"
        return ctx


# =============================================================================
# Mouvement depuis une admission
# =============================================================================
class MouvementClinicianCreateView(ClinicianRequiredMixin, CreateView):
    model = MouvementPatient
    form_class = MouvementClinicianForm
    template_name = 'parcours/clinician/mouvement_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.admission = get_object_or_404(Admission, pk=kwargs['admission_pk'])
        if not user_can_access_admission(request.user, self.admission):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.admission = self.admission
        form.instance.hospitalisation = self.admission.hospitalisation_active
        form.instance.id_utilisateur = self.request.user
        # Ancien emplacement = celui de l'admission
        form.instance.ancien_service = self.admission.service
        form.instance.ancienne_unite = self.admission.unite
        form.instance.ancienne_chambre = self.admission.chambre
        form.instance.ancien_lit = self.admission.lit
        response = super().form_valid(form)
        # Mettre à jour l'admission avec le nouvel emplacement
        self.admission.service = form.instance.nouveau_service or self.admission.service
        self.admission.unite = form.instance.nouvelle_unite or self.admission.unite
        self.admission.chambre = form.instance.nouvelle_chambre or self.admission.chambre
        self.admission.lit = form.instance.nouveau_lit or self.admission.lit
        self.admission.save(update_fields=['service', 'unite', 'chambre', 'lit', 'updated_at'])
        log_evenement(
            request=self.request,
            action=ACTION_MOUVEMENT_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Mouvement enregistré.")
        return response

    def get_success_url(self):
        return reverse('parcours_clinician:admission_detail', kwargs={'pk': self.admission.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['admission'] = self.admission
        ctx['titre'] = "Nouveau mouvement"
        return ctx


# =============================================================================
# Sortie depuis une admission
# =============================================================================
class SortieClinicianCreateView(ClinicianRequiredMixin, CreateView):
    model = Sortie
    form_class = SortieClinicianForm
    template_name = 'parcours/clinician/sortie_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.admission = get_object_or_404(Admission, pk=kwargs['admission_pk'])
        if not user_can_access_admission(request.user, self.admission):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.patient = self.admission.patient
        form.instance.admission = self.admission
        form.instance.hospitalisation = self.admission.hospitalisation_active
        form.instance.id_medecin = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_SORTIE_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Sortie enregistrée.")
        return response

    def get_success_url(self):
        return reverse('parcours_clinician:admission_detail', kwargs={'pk': self.admission.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['admission'] = self.admission
        ctx['titre'] = "Nouvelle sortie"
        return ctx


# =============================================================================
# Décès depuis une admission
# =============================================================================
class DecesClinicianCreateView(ClinicianRequiredMixin, CreateView):
    model = Deces
    form_class = DecesClinicianForm
    template_name = 'parcours/clinician/deces_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.admission = get_object_or_404(Admission, pk=kwargs['admission_pk'])
        if not user_can_access_admission(request.user, self.admission):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.patient = self.admission.patient
        form.instance.admission = self.admission
        form.instance.episode_atu = self.admission.episode_atu
        form.instance.id_medecin_constat = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_DECES_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Décès enregistré.")
        return response

    def get_success_url(self):
        return reverse('parcours_clinician:admission_detail', kwargs={'pk': self.admission.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['admission'] = self.admission
        ctx['titre'] = "Enregistrer un décès"
        return ctx




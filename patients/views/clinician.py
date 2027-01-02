"""
Vues clinicien — le patient est injecté depuis l'URL (patient_pk).
Aucun formulaire de création ne contient de champ `patient`.

Namespaces URL : patients:clinician:*
"""
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import (
    TemplateView, UpdateView, CreateView, DetailView,
)

from permissions.mixins import ClinicianRequiredMixin
from patients.models import (
    Patient, PersonneContacter, DocumentPatient, MedecinReferent,
)
from patients.permissions import (
    patient_identite_visible,
    patient_acces_clinique_complet,
    patient_peut_etre_modifie,
)
from patients.forms.clinician import (
    PatientClinicianForm,
    PersonneContacterClinicianForm,
    DocumentPatientClinicianForm,
    MedecinReferentClinicianForm,
)
from utilisateur.constants import PROFILS_SOUS_SUPERVISION
from django.utils import timezone
from django.core.exceptions import PermissionDenied


# -----------------------------------------------------------------------------
# Recherche patient (point d'entrée du tableau de bord clinicien)
# -----------------------------------------------------------------------------
# patients/views/clinician.py

class PatientRechercheView(ClinicianRequiredMixin, TemplateView):
    template_name = 'patients/clinician/patient_search.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()

        qs = Patient.objects.filter(is_deleted=False)
        if q:
            qs = qs.rechercher_global(q)
        else:
            qs = qs.none()

        ctx['q'] = q
        ctx['patients'] = qs[:50]
        return ctx


# -----------------------------------------------------------------------------
# Dossier clinique patient (point d'entrée principal après recherche)
# -----------------------------------------------------------------------------
class DossierCliniquePatientView(ClinicianRequiredMixin, DetailView):
    model = Patient
    template_name = 'patients/clinician/dossier_clinique.html'
    context_object_name = 'patient'
    slug_field = 'pk'
    slug_url_kwarg = 'patient_pk'

    def get_object(self, queryset=None):
        patient = get_object_or_404(Patient, pk=self.kwargs['patient_pk'])
        if not patient_identite_visible(self.request.user, patient):
            raise PermissionDenied
        return patient

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        patient = self.object
        ctx['acces_complet'] = patient_acces_clinique_complet(self.request.user, patient)
        ctx['peut_modifier'] = patient_peut_etre_modifie(self.request.user, patient)
        ctx['onglet'] = (self.request.GET.get('onglet') or 'overview').strip()

        # Identité toujours disponible (Couche 1)
        ctx['identite'] = {
            'numero_patient': patient.numero_patient,
            'nom_complet': patient.nom_complet,
            'date_naissance': patient.date_naissance,
            'age': getattr(patient, 'age', None),
            'genre': patient.get_genre_display() if hasattr(patient, 'get_genre_display') else patient.genre,
            'telephone': patient.telephone,
            'adresse': getattr(patient, 'fokontany_affiche', '') or '',
        }

        # Listes vides par défaut (accès identité seule)
        ctx.setdefault('contacts', [])
        ctx.setdefault('documents', [])
        ctx.setdefault('medecins_referents', [])
        ctx.setdefault('admissions_patient', [])
        ctx.setdefault('visites_patient', [])
        ctx.setdefault('observations_patient', [])
        ctx.setdefault('evolutions_patient', [])
        ctx.setdefault('hospitalisation_active', None)

        if ctx['acces_complet']:
            ctx['contacts'] = list(
                patient.contacts.filter(is_deleted=False).order_by('-principal', 'nom')
            )
            ctx['documents'] = list(
                patient.documents.filter(is_deleted=False).order_by('-created_at')[:30]
            )
            ctx['medecins_referents'] = list(
                patient.medecins_referents.filter(actif=True, is_deleted=False)
                .select_related('medecin')
                .order_by('-date_debut')
            )

            from parcours.models import Admission
            admissions = list(
                Admission.objects.filter(patient=patient, is_deleted=False)
                .select_related('service', 'unite', 'lit')
                .order_by('-date_heure_admission')[:15]
            )
            ctx['admissions_patient'] = admissions

            # Hospitalisation active (pour bouton créer template d'évolution)
            ctx['hospitalisation_active'] = None
            for a in admissions:
                h = getattr(a, 'hospitalisation_active', None)
                if h:
                    ctx['hospitalisation_active'] = h
                    break

            from consultations.models import Visite
            ctx['visites_patient'] = list(
                Visite.objects.filter(patient=patient, is_deleted=False)
                .select_related('service', 'id_medecin')
                .order_by('-date', '-heure_debut')[:15]
            )

            from observations.models import ObservationInstance
            ctx['observations_patient'] = list(
                ObservationInstance.objects.filter(patient=patient, is_deleted=False)
                .select_related('template__service')
                .order_by('-date_heure')[:15]
            )

            from evolutions.models import EvolutionInstance
            ctx['evolutions_patient'] = list(
                EvolutionInstance.objects.filter(patient=patient, is_deleted=False)
                .select_related('template')
                .order_by('-date_heure')[:15]
            )

            # Compteurs pour la vue d'ensemble
            ctx['stats'] = {
                'contacts': len(ctx['contacts']),
                'documents': len(ctx['documents']),
                'admissions': len(admissions),
                'visites': len(ctx['visites_patient']),
                'observations': len(ctx['observations_patient']),
                'evolutions': len(ctx['evolutions_patient']),
            }
        else:
            ctx['stats'] = {
                'contacts': 0, 'documents': 0, 'admissions': 0,
                'visites': 0, 'observations': 0, 'evolutions': 0,
            }

        # Templates d'évolution du patient (via ses hospitalisations)
        from evolutions.models import EvolutionTemplate
        ctx['evolution_templates_patient'] = EvolutionTemplate.objects.filter(
            patient=patient, is_deleted=False,
        ).select_related('hospitalisation').order_by('-updated_at')[:5]

        # Hospitalisation active (pour le bouton « Créer template »)
        ctx['hospitalisation_active'] = None
        for a in ctx.get('admissions_patient', []):
            h = a.hospitalisation_active
            if h:
                ctx['hospitalisation_active'] = h
                break
    
        return ctx


# -----------------------------------------------------------------------------
# Édition patient (identité) — réservée aux médecins référents / admin
# -----------------------------------------------------------------------------
class PatientClinicianUpdateView(ClinicianRequiredMixin, UpdateView):
    model = Patient
    form_class = PatientClinicianForm
    template_name = 'patients/clinician/patient_form.html'
    slug_field = 'pk'
    slug_url_kwarg = 'patient_pk'

    def get_object(self, queryset=None):
        patient = get_object_or_404(Patient, pk=self.kwargs['patient_pk'])
        if not patient_peut_etre_modifie(self.request.user, patient):
            raise PermissionDenied
        return patient

    def get_success_url(self):
        return reverse('patients:clinician:dossier', kwargs={'patient_pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, "Patient mis à jour.")
        return super().form_valid(form)


# -----------------------------------------------------------------------------
# Contact — création depuis le dossier patient
# -----------------------------------------------------------------------------
class PersonneContacterClinicianCreateView(ClinicianRequiredMixin, CreateView):
    model = PersonneContacter
    form_class = PersonneContacterClinicianForm
    template_name = 'patients/clinician/contact_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, self.patient):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.patient = self.patient
        messages.success(self.request, "Contact ajouté.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('patients:clinician:dossier', kwargs={'patient_pk': self.patient.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient'] = self.patient
        return ctx


# -----------------------------------------------------------------------------
# Document — création depuis le dossier patient
# -----------------------------------------------------------------------------
class DocumentPatientClinicianCreateView(ClinicianRequiredMixin, CreateView):
    model = DocumentPatient
    form_class = DocumentPatientClinicianForm
    template_name = 'patients/clinician/document_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, self.patient):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.patient = self.patient
        user = self.request.user

        if user.is_under_supervision():
            form.instance.statut_validation = 'en_attente'
        else:
            form.instance.statut_validation = 'valide'
            form.instance.valide_par = user
            form.instance.date_validation = timezone.now()

        messages.success(self.request, "Document ajouté.")
        return super().form_valid(form)
        messages.success(self.request, "Document ajouté.")
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('patients:clinician:dossier', kwargs={'patient_pk': self.patient.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient'] = self.patient
        return ctx


# -----------------------------------------------------------------------------
# Médecin référent — ajout depuis le dossier patient
# -----------------------------------------------------------------------------
class MedecinReferentClinicianCreateView(ClinicianRequiredMixin, CreateView):
    model = MedecinReferent
    form_class = MedecinReferentClinicianForm
    template_name = 'patients/clinician/medecin_referent_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, self.patient):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.patient = self.patient
        messages.success(self.request, "Médecin référent ajouté.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('patients:clinician:dossier', kwargs={'patient_pk': self.patient.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient'] = self.patient
        return ctx


class DocumentPatientValiderView(ClinicianRequiredMixin, View):
    """POST — un médecin valide un document en attente."""

    def post(self, request, patient_pk, document_pk):
        patient = get_object_or_404(Patient, pk=patient_pk)
        if not patient_acces_clinique_complet(request.user, patient):
            raise PermissionDenied
        document = get_object_or_404(DocumentPatient, pk=document_pk, patient=patient)

        if request.user.is_under_supervision():
            messages.error(request, "Vous n'êtes pas autorisé à valider un document.")
            return redirect('patients_clinician:dossier', patient_pk=patient.pk)

        document.valider(request.user)
        messages.success(request, "Document validé.")
        return redirect('patients_clinician:dossier', patient_pk=patient.pk)


class DocumentPatientRejeterView(ClinicianRequiredMixin, View):
    """POST — un médecin rejette un document en attente avec motif."""

    def post(self, request, patient_pk, document_pk):
        patient = get_object_or_404(Patient, pk=patient_pk)
        if not patient_acces_clinique_complet(request.user, patient):
            raise PermissionDenied
        document = get_object_or_404(DocumentPatient, pk=document_pk, patient=patient)

        if request.user.is_under_supervision():
            messages.error(request, "Vous n'êtes pas autorisé à valider un document.")
            return redirect('patients_clinician:dossier', patient_pk=patient.pk)

        document.valider(request.user)
        messages.success(request, "Document validé.")
        return redirect('patients_clinician:dossier', patient_pk=patient.pk)




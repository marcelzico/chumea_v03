"""
Vues clinicien — le patient est injecté depuis l'URL (patient_pk).
Aucun formulaire de création ne contient de champ `patient`.

Namespaces URL : patients:clinician:*
"""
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


# -----------------------------------------------------------------------------
# Recherche patient (point d'entrée du tableau de bord clinicien)
# -----------------------------------------------------------------------------
class PatientRechercheView(ClinicianRequiredMixin, TemplateView):
    template_name = 'patients/clinician/patient_search.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()
        # Couche 1 : recherche d'identité toujours accessible
        qs = Patient.objects.identite_pour(self.request.user)
        if q:
            qs = qs.rechercher(numero_patient=q, nom=q, prenom=q)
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
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return patient

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        patient = self.object
        ctx['acces_complet'] = patient_acces_clinique_complet(self.request.user, patient)
        ctx['peut_modifier'] = patient_peut_etre_modifie(self.request.user, patient)
        # Couche 1 : toujours visible
        ctx['identite'] = {
            'numero_patient': patient.numero_patient,
            'nom_complet': patient.nom_complet,
            'date_naissance': patient.date_naissance,
            'age': patient.age,
            'genre': patient.get_genre_display(),
            'telephone': patient.telephone,
            'adresse': patient.fokontany_affiche,
        }
        # Couches 2/3/4 : seulement si accès complet
        if ctx['acces_complet']:
            ctx['contacts'] = patient.contacts.filter(is_deleted=False)
            ctx['documents'] = patient.documents.filter(is_deleted=False)
            ctx['medecins_referents'] = patient.medecins_referents.filter(
                actif=True, is_deleted=False,
            )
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
            from django.core.exceptions import PermissionDenied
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
            from django.core.exceptions import PermissionDenied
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
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.patient = self.patient
        user = self.request.user

        # Déterminer si l'utilisateur est sous supervision
        profils_actifs = user.profils_actifs().values_list('role', flat=True)
        sous_supervision = any(
            r in PROFILS_SOUS_SUPERVISION for r in profils_actifs
        )

        if sous_supervision:
            form.instance.statut_validation = 'en_attente'
        else:
            form.instance.statut_validation = 'valide'
            form.instance.valide_par = user
            from django.utils import timezone
            form.instance.date_validation = timezone.now()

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
            from django.core.exceptions import PermissionDenied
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



from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST


class DocumentPatientValiderView(ClinicianRequiredMixin, View):
    """POST — un médecin valide un document en attente."""

    def post(self, request, patient_pk, document_pk):
        patient = get_object_or_404(Patient, pk=patient_pk)
        if not patient_acces_clinique_complet(request.user, patient):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        document = get_object_or_404(DocumentPatient, pk=document_pk, patient=patient)

        # Seul un médecin (pas sous supervision) peut valider
        profils_actifs = request.user.profils_actifs().values_list('role', flat=True)
        if any(r in PROFILS_SOUS_SUPERVISION for r in profils_actifs):
            messages.error(request, "Vous n'êtes pas autorisé à valider un document.")
            return redirect('patients:clinician:dossier', patient_pk=patient.pk)

        document.valider(request.user)
        messages.success(request, "Document validé.")
        return redirect('patients:clinician:dossier', patient_pk=patient.pk)


class DocumentPatientRejeterView(ClinicianRequiredMixin, View):
    """POST — un médecin rejette un document en attente avec motif."""

    def post(self, request, patient_pk, document_pk):
        patient = get_object_or_404(Patient, pk=patient_pk)
        if not patient_acces_clinique_complet(request.user, patient):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        document = get_object_or_404(DocumentPatient, pk=document_pk, patient=patient)

        profils_actifs = request.user.profils_actifs().values_list('role', flat=True)
        if any(r in PROFILS_SOUS_SUPERVISION for r in profils_actifs):
            messages.error(request, "Vous n'êtes pas autorisé à rejeter un document.")
            return redirect('patients:clinician:dossier', patient_pk=patient.pk)

        motif = request.POST.get('motif', '').strip()
        if not motif:
            messages.error(request, "Un motif de rejet est obligatoire.")
            return redirect('patients:clinician:dossier', patient_pk=patient.pk)

        document.rejeter(request.user, motif)
        messages.success(request, "Document rejeté.")
        return redirect('patients:clinician:dossier', patient_pk=patient.pk)



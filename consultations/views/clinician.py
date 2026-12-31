# consultations/views/clinician.py
"""
Vues clinicien — patient injecté depuis l'URL, PAS de champ `patient`.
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
    ACTION_VISITE_CREE, ACTION_VISITE_MODIFIE, ACTION_VISITE_CLOTURE,
    ACTION_VISITE_VALIDE, ACTION_VISITE_REJETE,
    CATEGORIE_CONSULTATION, NIVEAU_WARNING,
)
from consultations.models import Visite
from consultations.forms.clinician import VisiteClinicianForm
from consultations.permissions import (
    user_can_access_visite,
    user_can_valider_visite,
    user_can_modifier_visite,
)


class VisiteClinicianCreateView(
    ClinicianRequiredMixin, ClinicianPatientContextMixin, CreateView,
):
    model = Visite
    form_class = VisiteClinicianForm
    template_name = 'consultations/clinician/visite_form.html'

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
        form.instance.cree_par = self.request.user
        form.instance.id_medecin = self.request.user

        # Service par défaut : premier service autorisé de l'utilisateur
        from permissions.services import get_user_services
        form.instance.service = get_user_services(self.request.user).first()

        # Workflow de validation
        if self.request.user.is_under_supervision():
            form.instance.statut_validation = 'en_attente'
        else:
            form.instance.statut_validation = 'valide'
            form.instance.valide_par = self.request.user
            from django.utils import timezone
            form.instance.date_validation = timezone.now()

        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_VISITE_CREE,
            categorie=CATEGORIE_CONSULTATION,
            cible=self.object,
        )
        messages.success(
            self.request,
            "Visite créée"
            + (" (en attente de validation)." if form.instance.statut_validation == 'en_attente' else "."),
        )
        return response

    def get_success_url(self):
        return reverse('patients_clinician:dossier', kwargs={'patient_pk': self.patient.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle visite"
        return ctx


class VisiteClinicianDetailView(ClinicianRequiredMixin, DetailView):
    model = Visite
    template_name = 'consultations/clinician/visite_detail.html'
    context_object_name = 'visite'

    def get_object(self, queryset=None):
        visite = get_object_or_404(Visite, pk=self.kwargs['pk'])
        if not user_can_access_visite(self.request.user, visite):
            raise PermissionDenied
        return visite

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        visite = self.object
        ctx['peut_valider'] = user_can_valider_visite(self.request.user, visite)
        ctx['peut_modifier'] = user_can_modifier_visite(self.request.user, visite)
        from parcours.models import Admission
        ctx['admissions_liees'] = Admission.objects.filter(
            visite=visite, is_deleted=False,
        )
        return ctx


class VisiteClinicianUpdateView(ClinicianRequiredMixin, UpdateView):
    model = Visite
    form_class = VisiteClinicianForm
    template_name = 'consultations/clinician/visite_form.html'

    def get_object(self, queryset=None):
        visite = get_object_or_404(Visite, pk=self.kwargs['pk'])
        if not user_can_modifier_visite(self.request.user, visite):
            raise PermissionDenied
        return visite

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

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

    def get_success_url(self):
        return reverse('consultations_clinician:visite_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Modifier la visite"
        return ctx


class VisiteClinicianClotureView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        visite = get_object_or_404(Visite, pk=pk)
        if not user_can_modifier_visite(request.user, visite):
            raise PermissionDenied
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
        return redirect('consultations_clinician:visite_detail', pk=visite.pk)


class VisiteClinicianValiderView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        visite = get_object_or_404(Visite, pk=pk)
        if not user_can_valider_visite(request.user, visite):
            raise PermissionDenied
        visite.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_VISITE_VALIDE,
            categorie=CATEGORIE_CONSULTATION,
            cible=visite,
        )
        messages.success(request, "Visite validée.")
        return redirect('consultations_clinician:visite_detail', pk=visite.pk)


class VisiteClinicianRejeterView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        visite = get_object_or_404(Visite, pk=pk)
        if not user_can_valider_visite(request.user, visite):
            raise PermissionDenied
        motif = request.POST.get('motif', '').strip()
        if not motif:
            messages.error(request, "Un motif de rejet est obligatoire.")
            return redirect('consultations_clinician:visite_detail', pk=visite.pk)
        visite.rejeter(request.user, motif)
        log_evenement(
            request=request,
            action=ACTION_VISITE_REJETE,
            categorie=CATEGORIE_CONSULTATION,
            cible=visite,
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, "Visite rejetée.")
        return redirect('consultations_clinician:visite_detail', pk=visite.pk)


class VisiteClinicianListView(ClinicianRequiredMixin, ListView):
    """
    Liste des visites accessibles à l'utilisateur (via services autorisés).
    """
    model = Visite
    template_name = 'consultations/clinician/visite_list.html'
    context_object_name = 'visites'
    paginate_by = 25

    def get_queryset(self):
        from permissions.services import get_user_services
        services = get_user_services(self.request.user)
        return Visite.objects.filter(
            service__in=services,
            is_deleted=False,
        ).select_related('patient', 'service', 'id_medecin').order_by(
            '-date', '-heure_debut',
        )
        
        

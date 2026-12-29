from django.shortcuts import render

# Create your views here.
# À mettre dans chaque views_patient.py (ou dans core/views.py si tu veux factoriser)

from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth.mixins import LoginRequiredMixin
from patients.models import Patient
from django.contrib.auth.decorators import login_required
from permissions.mixins import AdministratorRequiredMixin, ClinicianRequiredMixin
from django.views.generic import TemplateView

class PatientContextMixin(LoginRequiredMixin):
    """Mixin pour les vues cliniques : récupère le patient depuis l'URL."""
    def dispatch(self, request, *args, **kwargs):
        self.patient = get_object_or_404(Patient, pk=kwargs.get('patient_pk'))
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient'] = self.patient
        ctx['url_retour'] = reverse('patients_web:patient_detail', kwargs={'pk': self.patient.pk}) + '?onglet=' + self.onglet
        # Titre adapté
        ctx['titre'] = f"{self.action_label} — {self.patient.nom_complet}"
        return ctx

    def get_success_url(self):
        messages.success(self.request, self.success_message)
        # On retourne sur la fiche patient, onglet correspondant
        return reverse('patients_web:patient_detail', kwargs={'pk': self.patient.pk}) + f'?onglet={self.onglet}'
    


@login_required
def home_redirect(request):
    user = request.user
    if user.is_superuser or (hasattr(user, 'is_administrator') and user.is_administrator()):
        return redirect('dashboard_admin')
    if hasattr(user, 'is_clinician') and user.is_clinician():
        return redirect('dashboard_clinician')
    # fallback
    return redirect('login')


class AdministratorDashboardView(AdministratorRequiredMixin, TemplateView):
    template_name = 'core/dashboard_administrator.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from patients.models import Patient
        from admission.models import Admission
        ctx.update({
            'total_patients': Patient.objects.count(),
            'total_admissions': Admission.objects.count(),
            'admissions_en_attente': Admission.objects.filter(statut='en_attente').count(),
        })
        return ctx


class ClinicianDashboardView(ClinicianRequiredMixin, TemplateView):
    template_name = 'core/dashboard_clinician.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        from admission.models import Admission
        from permissions.services import get_user_services

        services = get_user_services(user)
        ctx.update({
            'services': services,
            'admissions_actives': Admission.objects.filter(
                service__in=services,
                statut='valide',
            ).select_related('patient', 'service')[:10],
        })
        return ctx
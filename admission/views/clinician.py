from django.urls import reverse
from django.views.generic import CreateView, ListView, DetailView
from permissions.mixins import (
    ClinicianRequiredMixin,
    ClinicianPatientContextMixin,
    ServiceScopedFormMixin,
    ServiceScopeQuerysetMixin,
)
from admission.models import Admission
from admission.forms.clinician import AdmissionClinicianForm

class AdmissionCreateFromPatientView(
    ClinicianRequiredMixin,
    ClinicianPatientContextMixin,
    ServiceScopedFormMixin,
    CreateView,
):
    model = Admission
    form_class = AdmissionClinicianForm
    template_name = 'admission/clinician/form.html'

    def form_valid(self, form):
        form.instance.patient = self.patient
        form.instance.id_utilisateur_enregistreur = self.request.user
        form.instance.statut = 'en_attente'   # or 'brouillon' depending on role
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('patients_clinician:detail', kwargs={'pk': self.patient.pk})

class AdmissionListForServiceView(ClinicianRequiredMixin, ServiceScopeQuerysetMixin, ListView):
    model = Admission
    template_name = 'admission/clinician/liste.html'
    paginate_by = 25


from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from permissions.mixins import AdministratorRequiredMixin, ServiceScopeQuerysetMixin
from admission.models import Admission
from admission.forms.administrator import AdmissionAdminForm

class AdmissionListView(AdministratorRequiredMixin, ServiceScopeQuerysetMixin, ListView):
    model = Admission
    template_name = 'admission/administrator/liste.html'
    paginate_by = 25

class AdmissionDetailView(AdministratorRequiredMixin, DetailView):
    model = Admission
    template_name = 'admission/administrator/detail.html'

class AdmissionCreateView(AdministratorRequiredMixin, CreateView):
    model = Admission
    form_class = AdmissionAdminForm
    template_name = 'admission/administrator/form.html'
    success_url = reverse_lazy('admission_admin:liste')

    def form_valid(self, form):
        form.instance.id_utilisateur_enregistreur = self.request.user
        return super().form_valid(form)


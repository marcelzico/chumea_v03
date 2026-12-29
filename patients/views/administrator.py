"""
Vues administrateur — CRUD complet, champ `patient` visible.
Namespace URL : patients:administrator:*
"""
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)
from django.shortcuts import render, redirect
from permissions.mixins import AdministratorRequiredMixin
from patients.models import Patient
from patients.forms.administrator import PatientAdministratorForm


class PatientAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Patient
    template_name = 'patients/administrator/patient_list.html'
    context_object_name = 'patients'
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.rechercher(numero_patient=q, nom=q, prenom=q)
        return qs


class PatientAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Patient
    form_class = PatientAdministratorForm
    template_name = 'patients/administrator/patient_form.html'
    success_url = reverse_lazy('patients:administrator:list')

    def form_valid(self, form):
        messages.success(self.request, "Patient créé avec succès.")
        return super().form_valid(form)


class PatientAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Patient
    form_class = PatientAdministratorForm
    template_name = 'patients/administrator/patient_form.html'
    success_url = reverse_lazy('patients:administrator:list')

    def form_valid(self, form):
        messages.success(self.request, "Patient mis à jour.")
        return super().form_valid(form)


class PatientAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = Patient
    template_name = 'patients/administrator/patient_detail.html'
    context_object_name = 'patient'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['contacts'] = self.object.contacts.filter(is_deleted=False)
        ctx['documents'] = self.object.documents.filter(is_deleted=False)
        ctx['medecins_referents'] = self.object.medecins_referents.filter(
            actif=True, is_deleted=False,
        )
        return ctx


class PatientAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Patient
    template_name = 'patients/administrator/patient_confirm_delete.html'
    success_url = reverse_lazy('patients:administrator:list')

    def form_valid(self, form):
        # Soft delete (BaseModel)
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Patient supprimé.")
        return super(DeleteView, self).form_valid(form)

    def get(self, request, *args, **kwargs):
        # Confirmation directe sans page dédiée si vous préférez
        return self.post(request, *args, **kwargs)



# =============================================================================
# CRUD admin — PersonneContacter
# =============================================================================
from patients.models import PersonneContacter, DocumentPatient, MedecinReferent
from patients.forms.administrator import (
    PersonneContacterAdministratorForm,
    DocumentPatientAdministratorForm,
    MedecinReferentAdministratorForm,
)


class PersonneContacterAdministratorListView(AdministratorRequiredMixin, ListView):
    model = PersonneContacter
    template_name = 'patients/administrator/contact_list.html'
    context_object_name = 'contacts'
    paginate_by = 25

    def get_queryset(self):
        return super().get_queryset().select_related('patient').order_by(
            'patient__nom', 'patient__prenom', '-principal', 'nom'
        )


class PersonneContacterAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = PersonneContacter
    form_class = PersonneContacterAdministratorForm
    template_name = 'patients/administrator/contact_form.html'
    success_url = reverse_lazy('patients:administrator:contact_list')


class PersonneContacterAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = PersonneContacter
    form_class = PersonneContacterAdministratorForm
    template_name = 'patients/administrator/contact_form.html'
    success_url = reverse_lazy('patients:administrator:contact_list')


class PersonneContacterAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = PersonneContacter
    template_name = 'patients/administrator/contact_confirm_delete.html'
    success_url = reverse_lazy('patients:administrator:contact_list')

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Contact supprimé.")
        return redirect(self.success_url)


# =============================================================================
# CRUD admin — DocumentPatient
# =============================================================================
class DocumentPatientAdministratorListView(AdministratorRequiredMixin, ListView):
    model = DocumentPatient
    template_name = 'patients/administrator/document_list.html'
    context_object_name = 'documents'
    paginate_by = 25

    def get_queryset(self):
        return super().get_queryset().select_related('patient', 'valide_par').order_by(
            '-created_at'
        )


class DocumentPatientAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = DocumentPatient
    form_class = DocumentPatientAdministratorForm
    template_name = 'patients/administrator/document_form.html'
    success_url = reverse_lazy('patients:administrator:document_list')


class DocumentPatientAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = DocumentPatient
    form_class = DocumentPatientAdministratorForm
    template_name = 'patients/administrator/document_form.html'
    success_url = reverse_lazy('patients:administrator:document_list')


class DocumentPatientAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = DocumentPatient
    template_name = 'patients/administrator/document_confirm_delete.html'
    success_url = reverse_lazy('patients:administrator:document_list')

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Document supprimé.")
        return redirect(self.success_url)


# =============================================================================
# CRUD admin — MedecinReferent
# =============================================================================
class MedecinReferentAdministratorListView(AdministratorRequiredMixin, ListView):
    model = MedecinReferent
    template_name = 'patients/administrator/medecin_referent_list.html'
    context_object_name = 'medecins_referents'
    paginate_by = 25

    def get_queryset(self):
        return super().get_queryset().select_related('patient', 'medecin').order_by(
            'patient__nom', 'patient__prenom', '-actif'
        )


class MedecinReferentAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = MedecinReferent
    form_class = MedecinReferentAdministratorForm
    template_name = 'patients/administrator/medecin_referent_form.html'
    success_url = reverse_lazy('patients:administrator:medecin_referent_list')


class MedecinReferentAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = MedecinReferent
    form_class = MedecinReferentAdministratorForm
    template_name = 'patients/administrator/medecin_referent_form.html'
    success_url = reverse_lazy('patients:administrator:medecin_referent_list')


class MedecinReferentAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = MedecinReferent
    template_name = 'patients/administrator/medecin_referent_confirm_delete.html'
    success_url = reverse_lazy('patients:administrator:medecin_referent_list')

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Médecin référent supprimé.")
        return redirect(self.success_url)




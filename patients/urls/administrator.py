# patients/urls/administrator.py

from django.urls import path

from patients.views.administrator import (
    # ... vues existantes ...
    PatientAdministratorListView, PatientAdministratorCreateView,
    PatientAdministratorUpdateView, PatientAdministratorDetailView,
    PatientAdministratorDeleteView,
    PersonneContacterAdministratorListView, PersonneContacterAdministratorCreateView,
    PersonneContacterAdministratorUpdateView, PersonneContacterAdministratorDeleteView,
    DocumentPatientAdministratorListView, DocumentPatientAdministratorCreateView,
    DocumentPatientAdministratorUpdateView, DocumentPatientAdministratorDeleteView,
    MedecinReferentAdministratorListView, MedecinReferentAdministratorCreateView,
    MedecinReferentAdministratorUpdateView, MedecinReferentAdministratorDeleteView,
    # Nouveaux
    PatientExportCSVView,
    PatientImportCSVView,
    PatientBulkActionView, 
)

app_name = 'patients_admin'

urlpatterns = [
    # Patients
    path('', PatientAdministratorListView.as_view(), name='list'),
    path('nouveau/', PatientAdministratorCreateView.as_view(), name='create'),
    path('export/', PatientExportCSVView.as_view(), name='export'),
    path('import/', PatientImportCSVView.as_view(), name='import'),
    path('actions-groupees/', PatientBulkActionView.as_view(), name='bulk_action'),
    
    path('<uuid:pk>/', PatientAdministratorDetailView.as_view(), name='detail'),
    path('<uuid:pk>/modifier/', PatientAdministratorUpdateView.as_view(), name='update'),
    path('<uuid:pk>/supprimer/', PatientAdministratorDeleteView.as_view(), name='delete'),

    # Contacts
    path('contacts/', PersonneContacterAdministratorListView.as_view(), name='contact_list'),
    path('contacts/nouveau/', PersonneContacterAdministratorCreateView.as_view(), name='contact_create'),
    path('contacts/<uuid:pk>/modifier/', PersonneContacterAdministratorUpdateView.as_view(), name='contact_update'),
    path('contacts/<uuid:pk>/supprimer/', PersonneContacterAdministratorDeleteView.as_view(), name='contact_delete'),

    # Documents
    path('documents/', DocumentPatientAdministratorListView.as_view(), name='document_list'),
    path('documents/nouveau/', DocumentPatientAdministratorCreateView.as_view(), name='document_create'),
    path('documents/<uuid:pk>/modifier/', DocumentPatientAdministratorUpdateView.as_view(), name='document_update'),
    path('documents/<uuid:pk>/supprimer/', DocumentPatientAdministratorDeleteView.as_view(), name='document_delete'),

    # Médecins référents
    path('medecins-referents/', MedecinReferentAdministratorListView.as_view(), name='medecin_referent_list'),
    path('medecins-referents/nouveau/', MedecinReferentAdministratorCreateView.as_view(), name='medecin_referent_create'),
    path('medecins-referents/<uuid:pk>/modifier/', MedecinReferentAdministratorUpdateView.as_view(), name='medecin_referent_update'),
    path('medecins-referents/<uuid:pk>/supprimer/', MedecinReferentAdministratorDeleteView.as_view(), name='medecin_referent_delete'),
]


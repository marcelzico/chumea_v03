from django.urls import path

from patients.views.clinician import (
    PatientRechercheView,
    DossierCliniquePatientView,
    PatientClinicianUpdateView,
    PersonneContacterClinicianCreateView,
    DocumentPatientClinicianCreateView,
    MedecinReferentClinicianCreateView,
    DocumentPatientValiderView,
    DocumentPatientRejeterView,
)

app_name = 'patients_clinician'

urlpatterns = [
    path('recherche/', PatientRechercheView.as_view(), name='search'),
    path('<uuid:patient_pk>/', DossierCliniquePatientView.as_view(), name='dossier'),
    path('<uuid:patient_pk>/modifier/', PatientClinicianUpdateView.as_view(), name='update'),
    path('<uuid:patient_pk>/contacts/nouveau/', PersonneContacterClinicianCreateView.as_view(), name='contact_create'),
    path('<uuid:patient_pk>/documents/nouveau/', DocumentPatientClinicianCreateView.as_view(), name='document_create'),
    path('<uuid:patient_pk>/medecins-referents/nouveau/', MedecinReferentClinicianCreateView.as_view(), name='medecin_referent_create'),
]


urlpatterns += [
    path('<uuid:patient_pk>/documents/<uuid:document_pk>/valider/',
        DocumentPatientValiderView.as_view(), name='document_valider'),
    path('<uuid:patient_pk>/documents/<uuid:document_pk>/rejeter/',
        DocumentPatientRejeterView.as_view(), name='document_rejeter'),
]


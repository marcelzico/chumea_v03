# parcours/urls/clinician.py

from django.urls import path
from parcours.views.clinician import (
    EpisodeATUClinicianCreateView, AdmissionClinicianCreateView,
    AdmissionClinicianDetailView, AdmissionClinicianValiderView,
    HospitalisationClinicianCreateView, MouvementClinicianCreateView,
    SortieClinicianCreateView, DecesClinicianCreateView,
)

app_name = 'parcours_clinician'

urlpatterns = [
    # Depuis le dossier patient
    path('patient/<uuid:patient_pk>/atu/nouveau/',
         EpisodeATUClinicianCreateView.as_view(), name='atu_create'),
    path('patient/<uuid:patient_pk>/admission/nouvelle/',
         AdmissionClinicianCreateView.as_view(), name='admission_create'),

    # Depuis une admission
    path('admission/<uuid:pk>/', AdmissionClinicianDetailView.as_view(), name='admission_detail'),
    path('admission/<uuid:pk>/valider/',
         AdmissionClinicianValiderView.as_view(), name='admission_valider'),
    path('admission/<uuid:pk>/hospitalisation/nouvelle/',
         HospitalisationClinicianCreateView.as_view(), name='hospitalisation_create'),
    path('admission/<uuid:pk>/mouvement/nouveau/',
         MouvementClinicianCreateView.as_view(), name='mouvement_create'),
    path('admission/<uuid:pk>/sortie/nouvelle/',
         SortieClinicianCreateView.as_view(), name='sortie_create'),
    path('admission/<uuid:pk>/deces/nouveau/',
         DecesClinicianCreateView.as_view(), name='deces_create'),
]



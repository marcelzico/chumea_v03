# patients/urls/api.py

from django.urls import path

from patients.views.api import (
    PatientRechercheAPIView,
    PatientVerifierDoublonAPIView,
    AgePatientAPIView,
)

app_name = 'patients_api'

urlpatterns = [
    path('recherche/', PatientRechercheAPIView.as_view(), name='recherche'),
    path('verifier-doublon/', PatientVerifierDoublonAPIView.as_view(), name='verifier_doublon'),
    path('age/', AgePatientAPIView.as_view(), name='age'),
]
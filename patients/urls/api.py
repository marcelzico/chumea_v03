from django.urls import path

from patients.views.api import PatientRechercheAPIView

app_name = 'patient_api'

urlpatterns = [
    path('recherche/', PatientRechercheAPIView.as_view(), name='recherche'),
]

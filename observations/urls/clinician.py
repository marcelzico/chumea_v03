# observations/urls/clinician.py — version complète

from django.urls import path

from observations.views.clinician import (
    ObservationInstanceClinicianCreateView,
    ObservationInstanceClinicianDetailView,
    ObservationInstanceClinicianValiderView,
    ObservationInstanceClinicianRejeterView,
    ObservationInstanceClinicianSaisieView,
)

app_name = 'observations_clinician'

urlpatterns = [
    path('patient/<uuid:patient_pk>/observation/nouvelle/',
         ObservationInstanceClinicianCreateView.as_view(), name='instance_create'),
    path('observation/<uuid:pk>/',
         ObservationInstanceClinicianDetailView.as_view(), name='instance_detail'),
    path('observation/<uuid:pk>/saisie/',
         ObservationInstanceClinicianSaisieView.as_view(), name='instance_saisie'),
    path('observation/<uuid:pk>/valider/',
         ObservationInstanceClinicianValiderView.as_view(), name='instance_valider'),
    path('observation/<uuid:pk>/rejeter/',
         ObservationInstanceClinicianRejeterView.as_view(), name='instance_rejeter'),
]



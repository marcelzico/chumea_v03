from django.urls import path
from admission.views import clinician as views

app_name = 'admission_clinician'

urlpatterns = [
    path('', views.AdmissionListForServiceView.as_view(), name='liste'),
    path('patient/<uuid:patient_pk>/nouveau/', views.AdmissionCreateFromPatientView.as_view(), name='create_from_patient'),
]

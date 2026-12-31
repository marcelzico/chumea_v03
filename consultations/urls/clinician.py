# consultations/urls/clinician.py

from django.urls import path

from consultations.views.clinician import (
    VisiteClinicianListView,
    VisiteClinicianCreateView,
    VisiteClinicianDetailView,
    VisiteClinicianUpdateView,
    VisiteClinicianClotureView,
    VisiteClinicianValiderView,
    VisiteClinicianRejeterView,
)

app_name = 'consultations_clinician'

urlpatterns = [
    # Liste des visites accessibles au clinicien
    path('visites/', VisiteClinicianListView.as_view(), name='visite_list'),

    # Création depuis le dossier patient
    path('patient/<uuid:patient_pk>/visite/nouvelle/',
         VisiteClinicianCreateView.as_view(), name='visite_create'),

    # Détail / actions sur une visite
    path('visite/<uuid:pk>/', VisiteClinicianDetailView.as_view(), name='visite_detail'),
    path('visite/<uuid:pk>/modifier/', VisiteClinicianUpdateView.as_view(), name='visite_update'),
    path('visite/<uuid:pk>/cloturer/', VisiteClinicianClotureView.as_view(), name='visite_cloture'),
    path('visite/<uuid:pk>/valider/', VisiteClinicianValiderView.as_view(), name='visite_valider'),
    path('visite/<uuid:pk>/rejeter/', VisiteClinicianRejeterView.as_view(), name='visite_rejeter'),
]



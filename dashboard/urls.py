# dashboard/urls.py

from django.urls import path

from .views.administrator import DashboardAdministratorView
from .views.clinician import DashboardClinicianView

app_name = 'dashboard'

urlpatterns = [
    # Espace administrateur
    path('admin/', DashboardAdministratorView.as_view(), name='administrator'),

    # Espace clinicien
    path('clinician/', DashboardClinicianView.as_view(), name='clinician'),
]

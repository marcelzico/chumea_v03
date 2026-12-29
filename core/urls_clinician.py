from django.urls import path
from .views import ClinicianDashboardView

urlpatterns = [
    path('', ClinicianDashboardView.as_view(), name='dashboard_clinician'),
]


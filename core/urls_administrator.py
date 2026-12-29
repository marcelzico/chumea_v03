from django.urls import path
from .views import AdministratorDashboardView

urlpatterns = [
    path('', AdministratorDashboardView.as_view(), name='dashboard_admin'),
]


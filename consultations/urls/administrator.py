# consultations/urls/administrator.py

from django.urls import path

from consultations.views.administrator import (
    VisiteAdministratorListView, VisiteAdministratorCreateView,
    VisiteAdministratorUpdateView, VisiteAdministratorDetailView,
    VisiteAdministratorClotureView, VisiteAdministratorAnnulerView,
    VisiteAdministratorDeleteView,
)

app_name = 'consultations_admin'

urlpatterns = [
    path('', VisiteAdministratorListView.as_view(), name='visite_list'),
    path('nouvelle/', VisiteAdministratorCreateView.as_view(), name='visite_create'),
    path('<uuid:pk>/', VisiteAdministratorDetailView.as_view(), name='visite_detail'),
    path('<uuid:pk>/modifier/', VisiteAdministratorUpdateView.as_view(), name='visite_update'),
    path('<uuid:pk>/cloturer/', VisiteAdministratorClotureView.as_view(), name='visite_cloture'),
    path('<uuid:pk>/annuler/', VisiteAdministratorAnnulerView.as_view(), name='visite_annule'),
    path('<uuid:pk>/supprimer/', VisiteAdministratorDeleteView.as_view(), name='visite_delete'),
]



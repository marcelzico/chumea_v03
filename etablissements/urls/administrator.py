# etablissements/urls/administrator.py

from django.urls import path

from etablissements.views.administrator import (
    HopitalAdministratorListView, HopitalAdministratorCreateView,
    HopitalAdministratorUpdateView, HopitalAdministratorDeleteView,
    ServiceAdministratorListView, ServiceAdministratorCreateView,
    ServiceAdministratorUpdateView, ServiceAdministratorDeleteView,
    UniteAdministratorListView, UniteAdministratorCreateView,
    UniteAdministratorUpdateView, UniteAdministratorDeleteView,
    ChambreAdministratorListView, ChambreAdministratorCreateView,
    ChambreAdministratorUpdateView, ChambreAdministratorDeleteView,
    LitAdministratorListView, LitAdministratorCreateView,
    LitAdministratorUpdateView, LitAdministratorDeleteView,
)

app_name = 'etablissements_admin'

urlpatterns = [
    # ---- Hopitaux ----
    path('hopitaux/', HopitalAdministratorListView.as_view(), name='hopital_list'),
    path('hopitaux/nouveau/', HopitalAdministratorCreateView.as_view(), name='hopital_create'),
    path('hopitaux/<uuid:pk>/modifier/', HopitalAdministratorUpdateView.as_view(), name='hopital_update'),
    path('hopitaux/<uuid:pk>/supprimer/', HopitalAdministratorDeleteView.as_view(), name='hopital_delete'),

    # ---- Services ----
    path('services/', ServiceAdministratorListView.as_view(), name='service_list'),
    path('services/nouveau/', ServiceAdministratorCreateView.as_view(), name='service_create'),
    path('services/<uuid:pk>/modifier/', ServiceAdministratorUpdateView.as_view(), name='service_update'),
    path('services/<uuid:pk>/supprimer/', ServiceAdministratorDeleteView.as_view(), name='service_delete'),

    # ---- Unites ----
    path('unites/', UniteAdministratorListView.as_view(), name='unite_list'),
    path('unites/nouveau/', UniteAdministratorCreateView.as_view(), name='unite_create'),
    path('unites/<uuid:pk>/modifier/', UniteAdministratorUpdateView.as_view(), name='unite_update'),
    path('unites/<uuid:pk>/supprimer/', UniteAdministratorDeleteView.as_view(), name='unite_delete'),

    # ---- Chambres ----
    path('chambres/', ChambreAdministratorListView.as_view(), name='chambre_list'),
    path('chambres/nouveau/', ChambreAdministratorCreateView.as_view(), name='chambre_create'),
    path('chambres/<uuid:pk>/modifier/', ChambreAdministratorUpdateView.as_view(), name='chambre_update'),
    path('chambres/<uuid:pk>/supprimer/', ChambreAdministratorDeleteView.as_view(), name='chambre_delete'),

    # ---- Lits ----
    path('lits/', LitAdministratorListView.as_view(), name='lit_list'),
    path('lits/nouveau/', LitAdministratorCreateView.as_view(), name='lit_create'),
    path('lits/<uuid:pk>/modifier/', LitAdministratorUpdateView.as_view(), name='lit_update'),
    path('lits/<uuid:pk>/supprimer/', LitAdministratorDeleteView.as_view(), name='lit_delete'),
]



# geographie/urls/administrator.py

from django.urls import path

from geographie.views.administrator import (
    ProvinceAdministratorListView, ProvinceAdministratorCreateView,
    ProvinceAdministratorUpdateView, ProvinceAdministratorDeleteView,
    RegionAdministratorListView, RegionAdministratorCreateView,
    RegionAdministratorUpdateView, RegionAdministratorDeleteView,
    DistrictAdministratorListView, DistrictAdministratorCreateView,
    DistrictAdministratorUpdateView, DistrictAdministratorDeleteView,
    CommuneAdministratorListView, CommuneAdministratorCreateView,
    CommuneAdministratorUpdateView, CommuneAdministratorDeleteView,
    FokontanyAdministratorListView, FokontanyAdministratorCreateView,
    FokontanyAdministratorUpdateView, FokontanyAdministratorDeleteView,
)

app_name = 'geographie_admin'

urlpatterns = [
    # Provinces
    path('provinces/', ProvinceAdministratorListView.as_view(), name='province_list'),
    path('provinces/nouveau/', ProvinceAdministratorCreateView.as_view(), name='province_create'),
    path('provinces/<uuid:pk>/modifier/', ProvinceAdministratorUpdateView.as_view(), name='province_update'),
    path('provinces/<uuid:pk>/supprimer/', ProvinceAdministratorDeleteView.as_view(), name='province_delete'),

    # Régions
    path('regions/', RegionAdministratorListView.as_view(), name='region_list'),
    path('regions/nouveau/', RegionAdministratorCreateView.as_view(), name='region_create'),
    path('regions/<uuid:pk>/modifier/', RegionAdministratorUpdateView.as_view(), name='region_update'),
    path('regions/<uuid:pk>/supprimer/', RegionAdministratorDeleteView.as_view(), name='region_delete'),

    # Districts
    path('districts/', DistrictAdministratorListView.as_view(), name='district_list'),
    path('districts/nouveau/', DistrictAdministratorCreateView.as_view(), name='district_create'),
    path('districts/<uuid:pk>/modifier/', DistrictAdministratorUpdateView.as_view(), name='district_update'),
    path('districts/<uuid:pk>/supprimer/', DistrictAdministratorDeleteView.as_view(), name='district_delete'),

    # Communes
    path('communes/', CommuneAdministratorListView.as_view(), name='commune_list'),
    path('communes/nouveau/', CommuneAdministratorCreateView.as_view(), name='commune_create'),
    path('communes/<uuid:pk>/modifier/', CommuneAdministratorUpdateView.as_view(), name='commune_update'),
    path('communes/<uuid:pk>/supprimer/', CommuneAdministratorDeleteView.as_view(), name='commune_delete'),

    # Fokontany
    path('fokontany/', FokontanyAdministratorListView.as_view(), name='fokontany_list'),
    path('fokontany/nouveau/', FokontanyAdministratorCreateView.as_view(), name='fokontany_create'),
    path('fokontany/<uuid:pk>/modifier/', FokontanyAdministratorUpdateView.as_view(), name='fokontany_update'),
    path('fokontany/<uuid:pk>/supprimer/', FokontanyAdministratorDeleteView.as_view(), name='fokontany_delete'),
]


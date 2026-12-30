# geographie/urls/api_cascade.py

from django.urls import path

from geographie.views.api import (
    ProvincesListView,
    RegionsParProvinceView,
    DistrictsParRegionView,
    CommunesParDistrictView,
    FokontanyParCommuneView,
)

app_name = 'geographie_cascade'

urlpatterns = [
    path('provinces/', ProvincesListView.as_view(), name='provinces'),
    path('regions/', RegionsParProvinceView.as_view(), name='regions'),
    path('districts/', DistrictsParRegionView.as_view(), name='districts'),
    path('communes/', CommunesParDistrictView.as_view(), name='communes'),
    path('fokontany/', FokontanyParCommuneView.as_view(), name='fokontany'),
]


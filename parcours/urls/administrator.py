# parcours/urls/administrator.py

from django.urls import path
from parcours.views.administrator import (
    EpisodeATUAdministratorListView, EpisodeATUAdministratorCreateView,
    EpisodeATUAdministratorUpdateView, EpisodeATUAdministratorDetailView,
    EpisodeATUAdministratorClotureView, EpisodeATUAdministratorDeleteView,
    AdmissionAdministratorListView, AdmissionAdministratorCreateView,
    AdmissionAdministratorUpdateView, AdmissionAdministratorDetailView,
    AdmissionAdministratorValiderView, AdmissionAdministratorAnnulerView,
    AdmissionAdministratorDeleteView,
    HospitalisationAdministratorListView, HospitalisationAdministratorCreateView,
    HospitalisationAdministratorSortieView,
    MouvementAdministratorListView, MouvementAdministratorCreateView,
    SortieAdministratorListView, SortieAdministratorCreateView,
    DecesAdministratorListView, DecesAdministratorCreateView,
    DecesAdministratorUpdateView,
)

app_name = 'parcours_admin'

urlpatterns = [
    # ATU
    path('atu/', EpisodeATUAdministratorListView.as_view(), name='atu_list'),
    path('atu/nouveau/', EpisodeATUAdministratorCreateView.as_view(), name='atu_create'),
    path('atu/<uuid:pk>/', EpisodeATUAdministratorDetailView.as_view(), name='atu_detail'),
    path('atu/<uuid:pk>/modifier/', EpisodeATUAdministratorUpdateView.as_view(), name='atu_update'),
    path('atu/<uuid:pk>/cloturer/', EpisodeATUAdministratorClotureView.as_view(), name='atu_cloture'),
    path('atu/<uuid:pk>/supprimer/', EpisodeATUAdministratorDeleteView.as_view(), name='atu_delete'),

    # Admissions
    path('admissions/', AdmissionAdministratorListView.as_view(), name='admission_list'),
    path('admissions/nouvelle/', AdmissionAdministratorCreateView.as_view(), name='admission_create'),
    path('admissions/<uuid:pk>/', AdmissionAdministratorDetailView.as_view(), name='admission_detail'),
    path('admissions/<uuid:pk>/modifier/', AdmissionAdministratorUpdateView.as_view(), name='admission_update'),
    path('admissions/<uuid:pk>/valider/', AdmissionAdministratorValiderView.as_view(), name='admission_valider'),
    path('admissions/<uuid:pk>/annuler/', AdmissionAdministratorAnnulerView.as_view(), name='admission_annuler'),
    path('admissions/<uuid:pk>/supprimer/', AdmissionAdministratorDeleteView.as_view(), name='admission_delete'),

    # Hospitalisations
    path('hospitalisations/', HospitalisationAdministratorListView.as_view(), name='hospitalisation_list'),
    path('hospitalisations/nouvelle/', HospitalisationAdministratorCreateView.as_view(), name='hospitalisation_create'),
    path('hospitalisations/<uuid:pk>/sortir/', HospitalisationAdministratorSortieView.as_view(), name='hospitalisation_sortie'),

    # Mouvements
    path('mouvements/', MouvementAdministratorListView.as_view(), name='mouvement_list'),
    path('mouvements/nouveau/', MouvementAdministratorCreateView.as_view(), name='mouvement_create'),

    # Sorties
    path('sorties/', SortieAdministratorListView.as_view(), name='sortie_list'),
    path('sorties/nouvelle/', SortieAdministratorCreateView.as_view(), name='sortie_create'),

    # Décès
    path('deces/', DecesAdministratorListView.as_view(), name='deces_list'),
    path('deces/nouveau/', DecesAdministratorCreateView.as_view(), name='deces_create'),
    path('deces/<uuid:pk>/modifier/', DecesAdministratorUpdateView.as_view(), name='deces_update'),
]



# evolutions/urls/clinician.py

from django.urls import path

from evolutions.views.clinician import (
    EvolutionInstanceClinicianListView,
    EvolutionInstanceClinicianCreateView,
    EvolutionInstanceClinicianDetailView,
    EvolutionInstanceClinicianSaisieView,
    EvolutionInstanceClinicianValiderView,
    EvolutionInstanceClinicianRejeterView,
    EvolutionTemplateClinicianListView,
    EvolutionTemplateCreateFromGabaritView,
)

app_name = 'evolutions_clinician'

urlpatterns = [
    # Listes
    path('instances/', EvolutionInstanceClinicianListView.as_view(), name='instance_list'),
    path('templates/', EvolutionTemplateClinicianListView.as_view(), name='template_list'),

    # Création d'instance
    path('patient/<uuid:patient_pk>/evolution/nouvelle/',
         EvolutionInstanceClinicianCreateView.as_view(), name='instance_create'),
    path('hospitalisation/<uuid:hospitalisation_pk>/evolution/nouvelle/',
         EvolutionInstanceClinicianCreateView.as_view(), name='instance_create_hosp'),

    # Création de template depuis gabarit
    path('hospitalisation/<uuid:hospitalisation_pk>/template/creer/',
         EvolutionTemplateCreateFromGabaritView.as_view(), name='template_create'),

    # Détail / saisie / validation d'une instance
    path('evolution/<uuid:pk>/',
         EvolutionInstanceClinicianDetailView.as_view(), name='instance_detail'),
    path('evolution/<uuid:pk>/saisie/',
         EvolutionInstanceClinicianSaisieView.as_view(), name='instance_saisie'),
    path('evolution/<uuid:pk>/valider/',
         EvolutionInstanceClinicianValiderView.as_view(), name='instance_valider'),
    path('evolution/<uuid:pk>/rejeter/',
         EvolutionInstanceClinicianRejeterView.as_view(), name='instance_rejeter'),
]


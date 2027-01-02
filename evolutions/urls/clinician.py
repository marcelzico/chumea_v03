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
    EvolutionTemplateClinicianDetailView,
    EvolutionAppareilClinicianAddView, EvolutionAppareilClinicianDeleteView,
    EvolutionTempsClinicianAddView, EvolutionTempsClinicianDeleteView,
    EvolutionSigneCocherClinicianAddView, EvolutionSigneCompleterClinicianAddView,
    EvolutionSigneClinicianDeleteView,
    EvolutionInstanceClinicianCreateFromTemplateView,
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

    path('template/<uuid:pk>/',
          EvolutionTemplateClinicianDetailView.as_view(), name='template_detail'),
     path('template/<uuid:template_pk>/appareils/ajouter/',
          EvolutionAppareilClinicianAddView.as_view(), name='ev_appareil_add'),
     path('appareils/<uuid:pk>/supprimer/',
          EvolutionAppareilClinicianDeleteView.as_view(), name='ev_appareil_delete'),
     path('appareils/<uuid:appareil_pk>/temps/ajouter/',
          EvolutionTempsClinicianAddView.as_view(), name='ev_temps_add'),
     path('temps/<uuid:pk>/supprimer/',
          EvolutionTempsClinicianDeleteView.as_view(), name='ev_temps_delete'),
     path('temps/<uuid:temps_pk>/signes-cocher/ajouter/',
          EvolutionSigneCocherClinicianAddView.as_view(), name='ev_signe_cocher_add'),
     path('temps/<uuid:temps_pk>/signes-completer/ajouter/',
          EvolutionSigneCompleterClinicianAddView.as_view(), name='ev_signe_completer_add'),
     path('signes/<str:kind>/<uuid:pk>/supprimer/',
          EvolutionSigneClinicianDeleteView.as_view(), name='ev_signe_delete'),
     path('template/<uuid:template_pk>/evolution/nouvelle/',
          EvolutionInstanceClinicianCreateFromTemplateView.as_view(),
          name='instance_create_from_template'),
]


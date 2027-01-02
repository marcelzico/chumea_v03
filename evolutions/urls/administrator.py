# evolutions/urls/administrator.py

from django.urls import path

from evolutions.views.administrator import (
    EvolutionTemplateAdministratorListView,
    EvolutionTemplateAdministratorCreateView,
    EvolutionTemplateAdministratorUpdateView,
    EvolutionTemplateAdministratorDetailView,
    EvolutionTemplateAdministratorDeleteView,
    EvolutionAppareilAddView, EvolutionAppareilDeleteView,
    EvolutionTempsAddView, EvolutionTempsDeleteView,
    EvolutionSigneCocherAddView, EvolutionSigneCompleterAddView,
    EvolutionSigneDeleteView,
    EvolutionInstanceAdministratorListView,
    EvolutionInstanceAdministratorDetailView,
    EvolutionInstanceAdministratorValiderView,
    EvolutionInstanceAdministratorDeleteView,
)

app_name = 'evolutions_admin'

urlpatterns = [
    # ---- Templates ----
    path('templates/', EvolutionTemplateAdministratorListView.as_view(), name='template_list'),
    path('templates/nouveau/', EvolutionTemplateAdministratorCreateView.as_view(), name='template_create'),
    path('templates/<uuid:pk>/', EvolutionTemplateAdministratorDetailView.as_view(), name='template_detail'),
    path('templates/<uuid:pk>/modifier/', EvolutionTemplateAdministratorUpdateView.as_view(), name='template_update'),
    path('templates/<uuid:pk>/supprimer/', EvolutionTemplateAdministratorDeleteView.as_view(), name='template_delete'),

    # Sous-éléments du template
    path('templates/<uuid:template_pk>/appareils/ajouter/',
         EvolutionAppareilAddView.as_view(), name='ev_appareil_add'),
    path('templates/appareils/<uuid:pk>/supprimer/',
         EvolutionAppareilDeleteView.as_view(), name='ev_appareil_delete'),
    path('templates/appareils/<uuid:appareil_pk>/temps/ajouter/',
         EvolutionTempsAddView.as_view(), name='ev_temps_add'),
    path('templates/temps/<uuid:pk>/supprimer/',
         EvolutionTempsDeleteView.as_view(), name='ev_temps_delete'),
    path('templates/temps/<uuid:temps_pk>/signes-cocher/ajouter/',
         EvolutionSigneCocherAddView.as_view(), name='ev_signe_cocher_add'),
    path('templates/temps/<uuid:temps_pk>/signes-completer/ajouter/',
         EvolutionSigneCompleterAddView.as_view(), name='ev_signe_completer_add'),
    path('templates/signes/<str:kind>/<uuid:pk>/supprimer/',
         EvolutionSigneDeleteView.as_view(), name='ev_signe_delete'),

    # ---- Instances ----
    path('instances/', EvolutionInstanceAdministratorListView.as_view(), name='instance_list'),
    path('instances/<uuid:pk>/', EvolutionInstanceAdministratorDetailView.as_view(), name='instance_detail'),
    path('instances/<uuid:pk>/valider/', EvolutionInstanceAdministratorValiderView.as_view(), name='instance_valider'),
    path('instances/<uuid:pk>/supprimer/', EvolutionInstanceAdministratorDeleteView.as_view(), name='instance_delete'),
]


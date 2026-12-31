# observations/urls/administrator.py — version complète

from django.urls import path

from observations.views.administrator import (
    ObservationTemplateAdministratorListView,
    ObservationTemplateAdministratorCreateView,
    ObservationTemplateAdministratorUpdateView,
    ObservationTemplateAdministratorDetailView,
    ObservationTemplateAdministratorDeleteView,
    GabaritAdministratorListView, GabaritAdministratorCreateView,
    GabaritAdministratorDetailView, GabaritAdministratorUpdateView,
    GabaritAdministratorDeleteView,
    ObservationInstanceAdministratorListView,
    ObservationInstanceAdministratorDetailView,
    ObservationInstanceAdministratorValiderView,
    ObservationInstanceAdministratorDeleteView,
    # Sous-éléments ObservationTemplate
    ObservationAppareilAddView, ObservationAppareilDeleteView,
    ObservationTempsAddView, ObservationTempsDeleteView,
    ObservationSigneCocherAddView, ObservationSigneCompleterAddView,
    ObservationSigneDeleteView,
    # Sous-éléments Gabarit
    GabaritAppareilAddView, GabaritAppareilDeleteView,
    GabaritTempsAddView, GabaritTempsDeleteView,
    GabaritSigneCocherAddView, GabaritSigneCompleterAddView,
    GabaritSigneDeleteView,
)

app_name = 'observations_admin'

urlpatterns = [
    # ---- Templates ----
    path('templates/', ObservationTemplateAdministratorListView.as_view(), name='template_list'),
    path('templates/nouveau/', ObservationTemplateAdministratorCreateView.as_view(), name='template_create'),
    path('templates/<uuid:pk>/', ObservationTemplateAdministratorDetailView.as_view(), name='template_detail'),
    path('templates/<uuid:pk>/modifier/', ObservationTemplateAdministratorUpdateView.as_view(), name='template_update'),
    path('templates/<uuid:pk>/supprimer/', ObservationTemplateAdministratorDeleteView.as_view(), name='template_delete'),

    # Sous-éléments ObservationTemplate
    path('templates/<uuid:template_pk>/appareils/ajouter/',
         ObservationAppareilAddView.as_view(), name='obs_appareil_add'),
    path('templates/appareils/<uuid:pk>/supprimer/',
         ObservationAppareilDeleteView.as_view(), name='obs_appareil_delete'),
    path('templates/appareils/<uuid:appareil_pk>/temps/ajouter/',
         ObservationTempsAddView.as_view(), name='obs_temps_add'),
    path('templates/temps/<uuid:pk>/supprimer/',
         ObservationTempsDeleteView.as_view(), name='obs_temps_delete'),
    path('templates/temps/<uuid:temps_pk>/signes-cocher/ajouter/',
         ObservationSigneCocherAddView.as_view(), name='obs_signe_cocher_add'),
    path('templates/temps/<uuid:temps_pk>/signes-completer/ajouter/',
         ObservationSigneCompleterAddView.as_view(), name='obs_signe_completer_add'),
    path('templates/signes/<str:kind>/<uuid:pk>/supprimer/',
         ObservationSigneDeleteView.as_view(), name='obs_signe_delete'),

    # ---- Gabarits ----
    path('gabarits/', GabaritAdministratorListView.as_view(), name='gabarit_list'),
    path('gabarits/nouveau/', GabaritAdministratorCreateView.as_view(), name='gabarit_create'),
    path('gabarits/<uuid:pk>/', GabaritAdministratorDetailView.as_view(), name='gabarit_detail'),
    path('gabarits/<uuid:pk>/modifier/', GabaritAdministratorUpdateView.as_view(), name='gabarit_update'),
    path('gabarits/<uuid:pk>/supprimer/', GabaritAdministratorDeleteView.as_view(), name='gabarit_delete'),

    # Sous-éléments Gabarit
    path('gabarits/<uuid:gabarit_pk>/appareils/ajouter/',
         GabaritAppareilAddView.as_view(), name='gab_appareil_add'),
    path('gabarits/appareils/<uuid:pk>/supprimer/',
         GabaritAppareilDeleteView.as_view(), name='gab_appareil_delete'),
    path('gabarits/appareils/<uuid:appareil_pk>/temps/ajouter/',
         GabaritTempsAddView.as_view(), name='gab_temps_add'),
    path('gabarits/temps/<uuid:pk>/supprimer/',
         GabaritTempsDeleteView.as_view(), name='gab_temps_delete'),
    path('gabarits/temps/<uuid:temps_pk>/signes-cocher/ajouter/',
         GabaritSigneCocherAddView.as_view(), name='gab_signe_cocher_add'),
    path('gabarits/temps/<uuid:temps_pk>/signes-completer/ajouter/',
         GabaritSigneCompleterAddView.as_view(), name='gab_signe_completer_add'),
    path('gabarits/signes/<str:kind>/<uuid:pk>/supprimer/',
         GabaritSigneDeleteView.as_view(), name='gab_signe_delete'),

    # ---- Instances ----
    path('instances/', ObservationInstanceAdministratorListView.as_view(), name='instance_list'),
    path('instances/<uuid:pk>/', ObservationInstanceAdministratorDetailView.as_view(), name='instance_detail'),
    path('instances/<uuid:pk>/valider/', ObservationInstanceAdministratorValiderView.as_view(), name='instance_valider'),
    path('instances/<uuid:pk>/supprimer/', ObservationInstanceAdministratorDeleteView.as_view(), name='instance_delete'),
]

from observations.views.bulk import (
    ExportGabaritJSONView, ImportTemplateView, CreateTemplateFromJSONView,
)

urlpatterns += [
    path('bulk/import/', ImportTemplateView.as_view(), name='import_template'),
    path('bulk/create-json/', CreateTemplateFromJSONView.as_view(), name='create_template_json'),
    path('bulk/gabarits/<uuid:pk>/export.json',
         ExportGabaritJSONView.as_view(), name='gabarit_export_json'),
]
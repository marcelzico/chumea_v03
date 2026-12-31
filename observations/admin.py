# observations/admin.py
from django.contrib import admin
from observations.models import (
    ObservationTemplate, ObservationAppareilTemplate,
    ObservationTempsTemplate, ObservationSigneCocherTemplate,
    ObservationSigneCompleterTemplate,
    ObservationInstance, ObservationAppareilInstance,
    ObservationTempsInstance, ObservationSigneCocherInstance,
    ObservationSigneCompleterInstance,
    GabaritTemplate, GabaritAppareil, GabaritTemps,
    GabaritSigneCocher, GabaritSigneCompleter,
)


@admin.register(ObservationTemplate)
class ObservationTemplateAdmin(admin.ModelAdmin):
    list_display = ('nom', 'service', 'version', 'categorie', 'est_actif', 'est_par_defaut')
    list_filter = ('service', 'categorie', 'est_actif')
    search_fields = ('nom',)


@admin.register(ObservationInstance)
class ObservationInstanceAdmin(admin.ModelAdmin):
    list_display = ('patient', 'template', 'date_heure', 'statut', 'statut_validation')
    list_filter = ('statut', 'statut_validation')
    search_fields = ('patient__nom', 'patient__prenom')


@admin.register(GabaritTemplate)
class GabaritTemplateAdmin(admin.ModelAdmin):
    list_display = ('nom', 'categorie', 'est_actif', 'est_par_defaut')
    list_filter = ('categorie', 'est_actif', 'est_par_defaut')


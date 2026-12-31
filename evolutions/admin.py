# evolutions/admin.py
from django.contrib import admin
from evolutions.models import (
    EvolutionTemplate, EvolutionInstance,
    EvolutionAppareilTemplate, EvolutionTempsTemplate,
    EvolutionSigneCocherTemplate, EvolutionSigneCompleterTemplate,
    EvolutionAppareilInstance, EvolutionTempsInstance,
    EvolutionSigneCocherInstance, EvolutionSigneCompleterInstance,
)


@admin.register(EvolutionTemplate)
class EvolutionTemplateAdmin(admin.ModelAdmin):
    list_display = ('nom', 'patient', 'hospitalisation', 'version', 'est_actif', 'est_par_defaut')
    list_filter = ('est_actif', 'est_par_defaut')
    search_fields = ('nom', 'patient__nom', 'patient__prenom', 'patient__numero_patient')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(EvolutionInstance)
class EvolutionInstanceAdmin(admin.ModelAdmin):
    list_display = ('patient', 'template', 'date_heure', 'statut', 'statut_validation')
    list_filter = ('statut', 'statut_validation')
    search_fields = ('patient__nom', 'patient__prenom', 'patient__numero_patient')


@admin.register(EvolutionAppareilTemplate)
class EvolutionAppareilTemplateAdmin(admin.ModelAdmin):
    list_display = ('appareil', 'template', 'ordre')


@admin.register(EvolutionTempsTemplate)
class EvolutionTempsTemplateAdmin(admin.ModelAdmin):
    list_display = ('nom', 'appareil_template', 'ordre')


@admin.register(EvolutionSigneCocherTemplate)
class EvolutionSigneCocherTemplateAdmin(admin.ModelAdmin):
    list_display = ('nom', 'temps_template', 'ordre')


@admin.register(EvolutionSigneCompleterTemplate)
class EvolutionSigneCompleterTemplateAdmin(admin.ModelAdmin):
    list_display = ('nom', 'type_valeur', 'temps_template', 'ordre')




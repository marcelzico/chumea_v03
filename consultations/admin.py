# consultations/admin.py
from django.contrib import admin

from consultations.models import Visite


@admin.register(Visite)
class VisiteAdmin(admin.ModelAdmin):
    list_display = (
        'date', 'heure_debut', 'patient', 'service',
        'id_medecin', 'type_visite', 'statut', 'statut_validation',
    )
    list_filter = ('statut', 'type_visite', 'statut_validation', 'service')
    search_fields = (
        'patient__nom', 'patient__prenom', 'patient__numero_patient',
        'motif',
    )
    readonly_fields = ('id', 'created_at', 'updated_at', 'valide_par', 'date_validation')
    date_hierarchy = 'date'
    ordering = ('-date', '-heure_debut')



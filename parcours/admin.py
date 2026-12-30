# parcours/admin.py
from django.contrib import admin

from parcours.models import (
    EpisodeATU, Admission, Hospitalisation, MouvementPatient, Sortie, Deces,
)


@admin.register(EpisodeATU)
class EpisodeATUAdmin(admin.ModelAdmin):
    list_display = ('date_heure_arrivee', 'triage', 'statut_episode', 'visite', 'patient_anonyme')
    list_filter = ('statut_episode', 'triage', 'mode_arrivee')
    search_fields = ('visite__patient__nom', 'visite__patient__prenom')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(Admission)
class AdmissionAdmin(admin.ModelAdmin):
    list_display = ('numero_admission', 'patient', 'service', 'statut', 'date_heure_admission')
    list_filter = ('statut', 'service')
    search_fields = ('numero_admission', 'patient__nom', 'patient__prenom')
    readonly_fields = ('numero_admission', 'id', 'created_at', 'updated_at')


@admin.register(Hospitalisation)
class HospitalisationAdmin(admin.ModelAdmin):
    list_display = ('admission', 'date_heure_entree', 'date_heure_sortie')
    list_filter = ('date_heure_sortie',)
    search_fields = ('admission__numero_admission', 'admission__patient__nom')


@admin.register(MouvementPatient)
class MouvementPatientAdmin(admin.ModelAdmin):
    list_display = ('date_heure', 'type_mouvement', 'admission')
    list_filter = ('type_mouvement',)


@admin.register(Sortie)
class SortieAdmin(admin.ModelAdmin):
    list_display = ('date_heure', 'patient', 'type_sortie')
    list_filter = ('type_sortie',)


@admin.register(Deces)
class DecesAdmin(admin.ModelAdmin):
    list_display = ('date_heure_deces', 'patient', 'type_cause')
    list_filter = ('type_cause',)



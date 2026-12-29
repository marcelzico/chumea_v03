from django.contrib import admin

from .models import Patient, PersonneContacter, DocumentPatient, MedecinReferent


class PersonneContacterInline(admin.TabularInline):
    model = PersonneContacter
    extra = 0
    fields = ('nom', 'prenom', 'relation', 'qualite', 'telephone', 'principal')


class DocumentPatientInline(admin.TabularInline):
    model = DocumentPatient
    extra = 0
    fields = ('titre', 'contexte', 'statut', 'statut_validation', 'fichier')


class MedecinReferentInline(admin.TabularInline):
    model = MedecinReferent
    extra = 0
    fields = ('medecin', 'date_debut', 'date_fin', 'actif')


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('numero_patient', 'nom', 'prenom', 'date_naissance', 'genre', 'telephone')
    search_fields = ('numero_patient', 'nom', 'prenom', 'telephone')
    list_filter = ('genre', 'groupe_sanguin')
    inlines = [PersonneContacterInline, DocumentPatientInline, MedecinReferentInline]
    readonly_fields = ('numero_patient',)


@admin.register(MedecinReferent)
class MedecinReferentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'medecin', 'date_debut', 'date_fin', 'actif')
    list_filter = ('actif',)
    search_fields = ('patient__numero_patient', 'patient__nom', 'medecin__email')


@admin.register(PersonneContacter)
class PersonneContacterAdmin(admin.ModelAdmin):
    list_display = ('nom', 'prenom', 'relation', 'patient', 'principal')
    list_filter = ('relation', 'principal')
    search_fields = ('nom', 'prenom', 'patient__numero_patient')


@admin.register(DocumentPatient)
class DocumentPatientAdmin(admin.ModelAdmin):
    list_display = ('titre', 'patient', 'contexte', 'statut', 'statut_validation', 'date_validation')
    list_filter = ('contexte', 'statut', 'statut_validation')
    search_fields = ('titre', 'patient__numero_patient')
    readonly_fields = ('valide_par', 'date_validation')



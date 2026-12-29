"""
Formulaires côté clinicien — champ `patient` ABSENT (injecté depuis l'URL),
conformément à la spec §5.3 et §13 règle 2.
"""
from django import forms

from patients.models import (
    Patient, PersonneContacter, DocumentPatient, MedecinReferent,
)


class PatientClinicianForm(forms.ModelForm):
    """Édition d'un patient depuis le dossier clinique (patient déjà ciblé)."""
    forcer_incoherence = forms.BooleanField(
        required=False,
        label="Forcer l'incohérence commune/fokontany",
    )

    class Meta:
        model = Patient
        fields = [
            'nom', 'prenom', 'genre', 'date_naissance', 'lieu_naissance',
            'adresse_exacte', 'commune', 'fokontany', 'fokontany_libre',
            'telephone', 'groupe_sanguin',
        ]
        widgets = {
            'date_naissance': forms.DateInput(attrs={'type': 'date'}),
            'adresse_exacte': forms.Textarea(attrs={'rows': 2}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance._forcer_incoherence = bool(self.cleaned_data.get('forcer_incoherence'))
        if commit:
            instance.save()
        return instance


class PersonneContacterClinicianForm(forms.ModelForm):
    """Formulaire de contact — `patient` injecté par la vue."""
    class Meta:
        model = PersonneContacter
        fields = ['nom', 'prenom', 'relation', 'qualite',
                  'telephone', 'adresse', 'principal']
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 2}),
        }


class DocumentPatientClinicianForm(forms.ModelForm):
    """Document — `patient` injecté, `statut_validation` forcé à 'en_attente'
    pour les profils sous supervision (logique appliquée dans la vue)."""
    class Meta:
        model = DocumentPatient
        fields = ['titre', 'fichier', 'contexte', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class MedecinReferentClinicianForm(forms.ModelForm):
    """Ajout d'un médecin référent — `patient` injecté."""
    class Meta:
        model = MedecinReferent
        fields = ['medecin', 'date_debut', 'date_fin', 'actif', 'notes']
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date'}),
            'date_fin': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }



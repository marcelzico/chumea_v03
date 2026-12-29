"""
Formulaires côté administrateur — champ `patient` VISIBLE (spec §5.3).
"""
from django import forms

from patients.models import (
    Patient, PersonneContacter, DocumentPatient, MedecinReferent,
)


class PatientAdministratorForm(forms.ModelForm):
    forcer_incoherence = forms.BooleanField(
        required=False,
        label="Forcer l'incohérence commune/fokontany",
        help_text="Cochez si le fokontany sélectionné n'appartient pas à la commune.",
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

    def clean(self):
        cleaned = super().clean()
        # Permettre la validation d'incohérence si la case est cochée
        if cleaned.get('forcer_incoherence'):
            self.instance._forcer_incoherence = True
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance._forcer_incoherence = bool(self.cleaned_data.get('forcer_incoherence'))
        if commit:
            instance.save()
        return instance


class PersonneContacterAdministratorForm(forms.ModelForm):
    class Meta:
        model = PersonneContacter
        fields = ['patient', 'nom', 'prenom', 'relation', 'qualite',
                  'telephone', 'adresse', 'principal']
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 2}),
        }


class DocumentPatientAdministratorForm(forms.ModelForm):
    class Meta:
        model = DocumentPatient
        fields = ['patient', 'titre', 'fichier', 'contexte', 'statut',
                  'description', 'statut_validation']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class MedecinReferentAdministratorForm(forms.ModelForm):
    class Meta:
        model = MedecinReferent
        fields = ['patient', 'medecin', 'date_debut', 'date_fin', 'actif', 'notes']
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date'}),
            'date_fin': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }



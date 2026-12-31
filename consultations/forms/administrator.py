# consultations/forms/administrator.py
"""
Formulaires administrateur pour les visites.
Le champ `patient` est VISIBLE ici (spec §5.3).
"""

from django import forms

from patients.models import Patient
from etablissements.models import Service
from utilisateur.models import Utilisateur
from consultations.models import Visite
from consultations import constants


class VisiteAdministratorForm(forms.ModelForm):
    class Meta:
        model = Visite
        fields = [
            'patient', 'id_medecin', 'service',
            'temporalite', 'type_visite', 'date', 'heure_debut', 'heure_fin',
            'statut', 'motif', 'deroulement', 'conclusion', 'decision',
            'fichier', 'statut_validation',
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'id_medecin': forms.Select(attrs={'class': 'form-select'}),
            'service': forms.Select(attrs={'class': 'form-select'}),
            'temporalite': forms.Select(attrs={'class': 'form-select'}),
            'type_visite': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'heure_debut': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'heure_fin': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'motif': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'deroulement': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'conclusion': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'decision': forms.Select(attrs={'class': 'form-select'}),
            'statut_validation': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        self.fields['service'].queryset = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        self.fields['id_medecin'].queryset = Utilisateur.objects.filter(
            is_deleted=False,
            is_active=True,
            profils__profil='medecin',
            profils__actif=True,
            profils__is_deleted=False,
        ).distinct().order_by('nom', 'prenom')
        self.fields['id_medecin'].required = False
        self.fields['decision'].required = False
        self.fields['heure_debut'].required = False
        self.fields['heure_fin'].required = False
        self.fields['statut_validation'].required = False

    def clean(self):
        cleaned = super().clean()
        # Cohérence heure_debut < heure_fin
        hd = cleaned.get('heure_debut')
        hf = cleaned.get('heure_fin')
        if hd and hf:
            debut = hd.hour * 60 + hd.minute
            fin = hf.hour * 60 + hf.minute
            if fin < debut:
                self.add_error('heure_fin', "L'heure de fin doit être après l'heure de début.")
        return cleaned




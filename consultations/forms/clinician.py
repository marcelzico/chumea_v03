# consultations/forms/clinician.py
"""
Formulaires clinicien — PAS de champ `patient` (injecté depuis l'URL).
"""

from django import forms

from etablissements.models import Service
from consultations.models import Visite


class VisiteClinicianForm(forms.ModelForm):
    class Meta:
        model = Visite
        fields = [
            'temporalite', 'type_visite', 'date', 'heure_debut', 'heure_fin',
            'motif', 'deroulement', 'conclusion', 'decision', 'fichier',
        ]
        widgets = {
            'temporalite': forms.Select(attrs={'class': 'form-select'}),
            'type_visite': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'heure_debut': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'heure_fin': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'motif': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'deroulement': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'conclusion': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'decision': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['decision'].required = False
        self.fields['heure_debut'].required = False
        self.fields['heure_fin'].required = False

    def clean(self):
        cleaned = super().clean()
        hd = cleaned.get('heure_debut')
        hf = cleaned.get('heure_fin')
        if hd and hf:
            debut = hd.hour * 60 + hd.minute
            fin = hf.hour * 60 + hf.minute
            if fin < debut:
                self.add_error('heure_fin', "L'heure de fin doit être après l'heure de début.")
        return cleaned



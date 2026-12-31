# evolutions/forms/administrator.py
"""
Formulaires administrateur pour evolutions.
"""

from django import forms

from patients.models import Patient
from parcours.models import Hospitalisation
from evolutions.models import (
    EvolutionTemplate, EvolutionInstance,
    EvolutionAppareilTemplate, EvolutionTempsTemplate,
    EvolutionSigneCocherTemplate, EvolutionSigneCompleterTemplate,
)


class EvolutionTemplateAdministratorForm(forms.ModelForm):
    class Meta:
        model = EvolutionTemplate
        fields = [
            'patient', 'hospitalisation', 'nom', 'description',
            'version', 'est_actif', 'est_par_defaut',
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'hospitalisation': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'version': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        self.fields['hospitalisation'].queryset = Hospitalisation.objects.filter(
            is_deleted=False,
        ).select_related('admission__patient').order_by('-date_heure_entree')
        self.fields['hospitalisation'].required = False


class EvolutionAppareilTemplateForm(forms.ModelForm):
    class Meta:
        model = EvolutionAppareilTemplate
        fields = ['appareil', 'ordre', 'description']
        widgets = {
            'appareil': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class EvolutionTempsTemplateForm(forms.ModelForm):
    class Meta:
        model = EvolutionTempsTemplate
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class EvolutionSigneCocherTemplateForm(forms.ModelForm):
    class Meta:
        model = EvolutionSigneCocherTemplate
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class EvolutionSigneCompleterTemplateForm(forms.ModelForm):
    class Meta:
        model = EvolutionSigneCompleterTemplate
        fields = ['nom', 'type_valeur', 'options', 'unite',
                  'valeur_min', 'valeur_max', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'type_valeur': forms.Select(attrs={'class': 'form-select'}),
            'options': forms.Textarea(attrs={
                'rows': 2, 'class': 'form-control',
                'placeholder': '["option1", "option2"]',
            }),
            'unite': forms.TextInput(attrs={'class': 'form-control'}),
            'valeur_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'valeur_max': forms.NumberInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class EvolutionInstanceAdministratorForm(forms.ModelForm):
    class Meta:
        model = EvolutionInstance
        fields = [
            'patient', 'template', 'hospitalisation', 'visite',
            'date_heure', 'statut', 'conclusion',
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'template': forms.Select(attrs={'class': 'form-select'}),
            'hospitalisation': forms.Select(attrs={'class': 'form-select'}),
            'visite': forms.Select(attrs={'class': 'form-select'}),
            'date_heure': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'conclusion': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        self.fields['template'].queryset = EvolutionTemplate.objects.filter(
            is_deleted=False,
        ).order_by('patient__nom', 'nom')
        self.fields['hospitalisation'].queryset = Hospitalisation.objects.filter(
            is_deleted=False,
        ).order_by('-date_heure_entree')
        from consultations.models import Visite
        self.fields['visite'].queryset = Visite.objects.filter(
            is_deleted=False,
        ).order_by('-date')
        self.fields['hospitalisation'].required = False
        self.fields['visite'].required = False




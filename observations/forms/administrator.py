# observations/forms/administrator.py
"""
Formulaires administrateur pour observations.
- Création d'un ObservationTemplate (par service)
- Création d'un GabaritTemplate (bibliothèque)
- Gestion des ObservationInstance
"""
from django import forms

from etablissements.models import Service
from patients.models import Patient
from observations.models import (
    ObservationTemplate,
    ObservationInstance,
    GabaritTemplate,
    GabaritAppareil,
    GabaritTemps,
    GabaritSigneCocher,
    GabaritSigneCompleter,
    ObservationAppareilTemplate,
    ObservationTempsTemplate,
    ObservationSigneCocherTemplate,
    ObservationSigneCompleterTemplate,
)
from observations.constants import (
    APPAREIL_CHOICES,
    CATEGORIE_CHOICES,
    TEMPS_CHOICES,
    TYPE_OBSERVATION_CHOICES,
    TYPE_VALEUR_CHOICES,
)


# =============================================================================
# ObservationTemplate
# =============================================================================
class ObservationTemplateForm(forms.ModelForm):
    class Meta:
        model = ObservationTemplate
        fields = ['service', 'nom', 'description', 'categorie', 'version',
                  'est_actif', 'est_par_defaut']
        widgets = {
            'service': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'version': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service'].queryset = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')


class ObservationAppareilTemplateForm(forms.ModelForm):
    class Meta:
        model = ObservationAppareilTemplate
        fields = ['appareil', 'ordre', 'description']
        widgets = {
            'appareil': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class ObservationTempsTemplateForm(forms.ModelForm):
    class Meta:
        model = ObservationTempsTemplate
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class ObservationSigneCocherTemplateForm(forms.ModelForm):
    class Meta:
        model = ObservationSigneCocherTemplate
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class ObservationSigneCompleterTemplateForm(forms.ModelForm):
    class Meta:
        model = ObservationSigneCompleterTemplate
        fields = ['nom', 'type_valeur', 'options', 'unite',
                  'valeur_min', 'valeur_max', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'type_valeur': forms.Select(attrs={'class': 'form-select'}),
            'options': forms.Textarea(attrs={'rows': 2, 'class': 'form-control',
                                              'placeholder': '["option1", "option2"]'}),
            'unite': forms.TextInput(attrs={'class': 'form-control'}),
            'valeur_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'valeur_max': forms.NumberInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


# =============================================================================
# GabaritTemplate
# =============================================================================
class GabaritTemplateForm(forms.ModelForm):
    class Meta:
        model = GabaritTemplate
        fields = ['nom', 'description', 'categorie', 'est_actif', 'est_par_defaut']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
        }


class GabaritAppareilForm(forms.ModelForm):
    class Meta:
        model = GabaritAppareil
        fields = ['appareil', 'ordre', 'description']
        widgets = {
            'appareil': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class GabaritTempsForm(forms.ModelForm):
    class Meta:
        model = GabaritTemps
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class GabaritSigneCocherForm(forms.ModelForm):
    class Meta:
        model = GabaritSigneCocher
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class GabaritSigneCompleterForm(forms.ModelForm):
    class Meta:
        model = GabaritSigneCompleter
        fields = ['nom', 'type_valeur', 'options', 'unite',
                  'valeur_min', 'valeur_max', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'type_valeur': forms.Select(attrs={'class': 'form-select'}),
            'options': forms.Textarea(attrs={'rows': 2, 'class': 'form-control',
                                              'placeholder': '["option1", "option2"]'}),
            'unite': forms.TextInput(attrs={'class': 'form-control'}),
            'valeur_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'valeur_max': forms.NumberInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


# =============================================================================
# ObservationInstance (côté admin)
# =============================================================================
class ObservationInstanceAdministratorForm(forms.ModelForm):
    class Meta:
        model = ObservationInstance
        fields = ['patient', 'template', 'date_heure', 'statut',
                  'conclusion', 'type_observation', 'visite', 'admission']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'template': forms.Select(attrs={'class': 'form-select'}),
            'date_heure': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'conclusion': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'type_observation': forms.Select(attrs={'class': 'form-select'}),
            'visite': forms.Select(attrs={'class': 'form-select'}),
            'admission': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(is_deleted=False).order_by('nom', 'prenom')
        self.fields['template'].queryset = ObservationTemplate.objects.filter(is_deleted=False, est_actif=True).order_by('service__nom', 'nom')
        self.fields['visite'].queryset = self.fields['visite'].queryset.filter(is_deleted=False) if self.fields['visite'].queryset is not None else None
        from consultations.models import Visite
        self.fields['visite'].queryset = Visite.objects.filter(is_deleted=False).order_by('-date')
        from parcours.models import Admission
        self.fields['admission'].queryset = Admission.objects.filter(is_deleted=False).order_by('-date_heure_admission')
        self.fields['visite'].required = False
        self.fields['admission'].required = False



# observations/forms/administrator.py — ajout à la fin

from observations.models import (
    ObservationAppareilTemplate,
    ObservationTempsTemplate,
    ObservationSigneCocherTemplate,
    ObservationSigneCompleterTemplate,
    GabaritAppareil,
    GabaritTemps,
    GabaritSigneCocher,
    GabaritSigneCompleter,
)


# =============================================================================
# Ajout d'appareils / temps / signes à un ObservationTemplate
# =============================================================================
class AddAppareilToObservationTemplateForm(forms.ModelForm):
    """Formulaire d'ajout d'un appareil à un ObservationTemplate existant."""
    class Meta:
        model = ObservationAppareilTemplate
        fields = ['appareil', 'ordre', 'description']
        widgets = {
            'appareil': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class AddTempsToObservationAppareilForm(forms.ModelForm):
    class Meta:
        model = ObservationTempsTemplate
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class AddSigneCocherToObservationTempsForm(forms.ModelForm):
    class Meta:
        model = ObservationSigneCocherTemplate
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class AddSigneCompleterToObservationTempsForm(forms.ModelForm):
    class Meta:
        model = ObservationSigneCompleterTemplate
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


# =============================================================================
# Ajout d'appareils / temps / signes à un GabaritTemplate
# =============================================================================
class AddAppareilToGabaritForm(forms.ModelForm):
    class Meta:
        model = GabaritAppareil
        fields = ['appareil', 'ordre', 'description']
        widgets = {
            'appareil': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class AddTempsToGabaritAppareilForm(forms.ModelForm):
    class Meta:
        model = GabaritTemps
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.Select(attrs={'class': 'form-select'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class AddSigneCocherToGabaritTempsForm(forms.ModelForm):
    class Meta:
        model = GabaritSigneCocher
        fields = ['nom', 'ordre', 'description']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'ordre': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class AddSigneCompleterToGabaritTempsForm(forms.ModelForm):
    class Meta:
        model = GabaritSigneCompleter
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




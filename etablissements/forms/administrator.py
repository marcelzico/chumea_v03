# etablissements/forms/administrator.py
"""
Formulaires administrateur pour Hopital, Service, Unite, Chambre, Lit.
"""

from django import forms
from django.core.exceptions import ValidationError

from etablissements.models import (
    Hopital, Service, Unite, Chambre, Lit, StatutLit,
)


# =============================================================================
# Hopital
# =============================================================================
class HopitalForm(forms.ModelForm):
    class Meta:
        model = Hopital
        fields = ['nom', 'code', 'adresse', 'telephone', 'email']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'adresse': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def clean_code(self):
        code = (self.cleaned_data.get('code') or '').strip().upper()
        qs = Hopital.objects.filter(code__iexact=code, is_deleted=False)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Ce code est déjà utilisé par un autre hôpital.")
        return code


# =============================================================================
# Service
# =============================================================================
class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['hopital', 'nom', 'code', 'description']
        widgets = {
            'hopital': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['hopital'].queryset = Hopital.objects.filter(
            is_deleted=False,
        ).order_by('nom')

    def clean(self):
        cleaned = super().clean()
        hopital = cleaned.get('hopital')
        code = (cleaned.get('code') or '').strip().upper()

        if hopital and code:
            qs = Service.objects.filter(
                hopital=hopital, code__iexact=code, is_deleted=False,
            )
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error(
                    'code',
                    "Ce code existe déjà dans cet hôpital.",
                )

        # Garde-fou : empêcher de changer l'hôpital si le service a des dépendances
        if self.instance and self.instance.pk and hopital:
            if self.instance.hopital_id != hopital.pk:
                if self.instance.unites.filter(is_deleted=False).exists():
                    self.add_error(
                        'hopital',
                        "Impossible de changer l'hôpital : ce service contient "
                        "déjà des unités.",
                    )
                if self.instance.chambres.filter(is_deleted=False).exists():
                    self.add_error(
                        'hopital',
                        "Impossible de changer l'hôpital : ce service contient "
                        "déjà des chambres.",
                    )

        return cleaned


# =============================================================================
# Unite
# =============================================================================
class UniteForm(forms.ModelForm):
    class Meta:
        model = Unite
        fields = ['service', 'nom', 'code','operationel', 'description']
        widgets = {
            'service': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service'].queryset = Service.objects.filter(
            is_deleted=False,
        ).select_related('hopital').order_by('hopital__nom', 'nom')


# =============================================================================
# Chambre
# =============================================================================
class ChambreForm(forms.ModelForm):
    class Meta:
        model = Chambre
        fields = ['service', 'unite', 'numero', 'etage', 'operationel', 'capacite']
        widgets = {
            'service': forms.Select(attrs={'class': 'form-select'}),
            'unite': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'capacite': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service'].queryset = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        self.fields['unite'].queryset = Unite.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        # L'unité est optionnelle (une chambre peut être rattachée
        # directement au service)
        self.fields['unite'].required = False

    def clean(self):
        cleaned = super().clean()
        service = cleaned.get('service')
        unite = cleaned.get('unite')
        if unite and service and unite.service_id != service.pk:
            self.add_error(
                'unite',
                "L'unité sélectionnée n'appartient pas au service choisi.",
            )
        return cleaned


# =============================================================================
# Lit
# =============================================================================
class LitForm(forms.ModelForm):
    class Meta:
        model = Lit
        fields = ['service','chambre', 'numero', 'statut', 'notes']
        widgets = {
            'chambre': forms.Select(attrs={'class': 'form-select'}),
            'numero': forms.TextInput(attrs={'class': 'form-control'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['chambre'].queryset = Chambre.objects.filter(
            is_deleted=False,
        ).select_related('service').order_by('service__nom', 'numero')
        self.fields['statut'].queryset = StatutLit.objects.filter(
            is_deleted=False,
        ).order_by('libelle')




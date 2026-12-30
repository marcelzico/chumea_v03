# geographie/forms/administrator.py
"""
Formulaires administrateur pour la géographie.

Hiérarchie : Province → Region → District → Commune → Fokontany.
"""

from django import forms
from django.core.exceptions import ValidationError

from geographie.models import Province, Region, District, Commune, Fokontany


class ProvinceForm(forms.ModelForm):
    class Meta:
        model = Province
        fields = ['nom', 'code']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_code(self):
        code = (self.cleaned_data.get('code') or '').strip().upper()
        qs = Province.objects.filter(code__iexact=code, is_deleted=False)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Ce code est déjà utilisé.")
        return code


class RegionForm(forms.ModelForm):
    class Meta:
        model = Region
        fields = ['province', 'nom', 'code']
        widgets = {
            'province': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['province'].queryset = Province.objects.filter(
            is_deleted=False,
        ).order_by('nom')


class DistrictForm(forms.ModelForm):
    class Meta:
        model = District
        fields = ['region', 'nom', 'code']
        widgets = {
            'region': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['region'].queryset = Region.objects.filter(
            is_deleted=False,
        ).select_related('province').order_by('province__nom', 'nom')


class CommuneForm(forms.ModelForm):
    class Meta:
        model = Commune
        fields = ['district', 'nom', 'code']
        widgets = {
            'district': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['district'].queryset = District.objects.filter(
            is_deleted=False,
        ).select_related('region').order_by('region__nom', 'nom')


class FokontanyForm(forms.ModelForm):
    class Meta:
        model = Fokontany
        fields = ['commune', 'nom', 'code']
        widgets = {
            'commune': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['commune'].queryset = Commune.objects.filter(
            is_deleted=False,
        ).select_related('district').order_by('district__nom', 'nom')




# parcours/forms/clinician.py
"""
Formulaires clinicien — PAS de champ `patient` (injecté depuis l'URL).

RÈGLE spec §5.3 / §13 règle 2.
"""

from django import forms

from etablissements.models import Service, Unite, Chambre, Lit
from parcours.models import (
    EpisodeATU, Admission, Hospitalisation, MouvementPatient, Sortie, Deces,
)


class EpisodeATUClinicianForm(forms.ModelForm):
    class Meta:
        model = EpisodeATU
        fields = [
            'patient_anonyme', 'date_heure_arrivee', 'mode_arrivee',
            'triage', 'duree', 'raison', 'action', 'decision', 'enregistrement',
        ]
        widgets = {
            'date_heure_arrivee': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'mode_arrivee': forms.Select(attrs={'class': 'form-select'}),
            'triage': forms.Select(attrs={'class': 'form-select'}),
            'duree': forms.TextInput(attrs={'class': 'form-control'}),
            'raison': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'action': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'decision': forms.Select(attrs={'class': 'form-select'}),
            'patient_anonyme': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class AdmissionClinicianForm(forms.ModelForm):
    class Meta:
        model = Admission
        fields = [
            'date_heure_admission', 'service', 'unite', 'chambre', 'lit',
            'motif_admission',
        ]
        widgets = {
            'date_heure_admission': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'service': forms.Select(attrs={'class': 'form-select'}),
            'unite': forms.Select(attrs={'class': 'form-select'}),
            'chambre': forms.Select(attrs={'class': 'form-select'}),
            'lit': forms.Select(attrs={'class': 'form-select'}),
            'motif_admission': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Limiter les services aux services autorisés pour l'utilisateur
        if user is not None:
            from permissions.services import get_user_services
            self.fields['service'].queryset = get_user_services(user).order_by('nom')
            self.fields['unite'].queryset = Unite.objects.filter(
                is_deleted=False, service__in=get_user_services(user),
            ).order_by('nom')
            self.fields['chambre'].queryset = Chambre.objects.filter(
                is_deleted=False, service__in=get_user_services(user),
            ).order_by('numero')
            self.fields['lit'].queryset = Lit.objects.filter(
                is_deleted=False,
                chambre__service__in=get_user_services(user),
            ).order_by('numero')
        self.fields['unite'].required = False
        self.fields['chambre'].required = False
        self.fields['lit'].required = False


class HospitalisationClinicianForm(forms.ModelForm):
    class Meta:
        model = Hospitalisation
        fields = ['date_heure_entree']
        widgets = {
            'date_heure_entree': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
        }


class MouvementClinicianForm(forms.ModelForm):
    class Meta:
        model = MouvementPatient
        fields = [
            'type_mouvement',
            'nouveau_service', 'nouvelle_unite', 'nouvelle_chambre', 'nouveau_lit',
            'motif',
        ]
        widgets = {
            'type_mouvement': forms.Select(attrs={'class': 'form-select'}),
            'nouveau_service': forms.Select(attrs={'class': 'form-select'}),
            'nouvelle_unite': forms.Select(attrs={'class': 'form-select'}),
            'nouvelle_chambre': forms.Select(attrs={'class': 'form-select'}),
            'nouveau_lit': forms.Select(attrs={'class': 'form-select'}),
            'motif': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            from permissions.services import get_user_services
            services = get_user_services(user)
            self.fields['nouveau_service'].queryset = services.order_by('nom')
            self.fields['nouvelle_unite'].queryset = Unite.objects.filter(
                is_deleted=False, service__in=services,
            ).order_by('nom')
            self.fields['nouvelle_chambre'].queryset = Chambre.objects.filter(
                is_deleted=False, service__in=services,
            ).order_by('nom')
            self.fields['nouveau_lit'].queryset = Lit.objects.filter(
                is_deleted=False, chambre__service__in=services,
            ).order_by('numero')
        for f in ('nouveau_service', 'nouvelle_unite', 'nouvelle_chambre', 'nouveau_lit'):
            self.fields[f].required = False


class SortieClinicianForm(forms.ModelForm):
    class Meta:
        model = Sortie
        fields = [
            'type_sortie', 'note', 'diagnostic', 'date_heure',
            'service_destinataire', 'service_destinataire_saisir', 'document',
        ]
        widgets = {
            'type_sortie': forms.Select(attrs={'class': 'form-select'}),
            'note': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'diagnostic': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'date_heure': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'service_destinataire': forms.Select(attrs={'class': 'form-select'}),
            'service_destinataire_saisir': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service_destinataire'].queryset = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        self.fields['service_destinataire'].required = False
        self.fields['service_destinataire_saisir'].required = False


class DecesClinicianForm(forms.ModelForm):
    class Meta:
        model = Deces
        fields = [
            'date_heure_deces', 'cause_directe', 'cause_initiale', 'cause_associee',
            'type_cause', 'manoeuvres_reanimation', 'duree_reanimation',
            'autopsie_demandee', 'certificat_etabli', 'notes', 'enregistrement',
        ]
        widgets = {
            'date_heure_deces': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'cause_directe': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'cause_initiale': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'cause_associee': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'type_cause': forms.Select(attrs={'class': 'form-select'}),
            'manoeuvres_reanimation': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'duree_reanimation': forms.TextInput(attrs={'class': 'form-control'}),
            'autopsie_demandee': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'certificat_etabli': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }




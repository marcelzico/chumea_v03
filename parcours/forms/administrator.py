# parcours/forms/administrator.py
"""
Formulaires administrateur pour le parcours.

RÈGLE : le champ `patient` est VISIBLE dans ces formulaires (spec §5.3).
Les formulaires clinicien n'ont PAS ce champ (voir forms/clinician.py).
"""

from django import forms

from patients.models import Patient
from etablissements.models import Service, Unite, Chambre, Lit, StatutLit
from parcours.models import (
    EpisodeATU, Admission, Hospitalisation, MouvementPatient, Sortie, Deces,
)
from parcours import constants
from consultations.models import Visite

# =============================================================================
# Épisode ATU
# =============================================================================
class EpisodeATUAdministratorForm(forms.ModelForm):
    class Meta:
        model = EpisodeATU
        fields = [
            'visite', 'patient_anonyme', 'date_heure_arrivee',
            'mode_arrivee', 'triage', 'statut_episode',
            'date_heure_cloture', 'duree', 'raison', 'action',
            'decision', 'enregistrement',
        ]
        widgets = {
            'date_heure_arrivee': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'date_heure_cloture': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'raison': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'action': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'mode_arrivee': forms.Select(attrs={'class': 'form-select'}),
            'triage': forms.Select(attrs={'class': 'form-select'}),
            'statut_episode': forms.Select(attrs={'class': 'form-select'}),
            'decision': forms.Select(attrs={'class': 'form-select'}),
            'duree': forms.TextInput(attrs={'class': 'form-control'}),
            'patient_anonyme': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'visite': forms.Select(attrs={'class': 'form-select'}),
        }


# =============================================================================
# Admission
# =============================================================================
class AdmissionAdministratorForm(forms.ModelForm):
    class Meta:
        model = Admission
        fields = [
            'patient', 'visite', 'episode_atu', 'date_heure_admission',
            'service', 'unite', 'chambre', 'lit',
            'motif_admission', 'id_medecin_demandeur',
        ]
        widgets = {
            # ... inchangé ...
            'visite': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        self.fields['visite'].queryset = Visite.objects.filter(
            is_deleted=False,
        ).order_by('-date') if 'is_deleted' in [f.name for f in Visite._meta.get_fields()] \
            else Visite.objects.all().order_by('-id')[:50]
        self.fields['episode_atu'].queryset = EpisodeATU.objects.filter(
            is_deleted=False, statut_episode='en_cours',
        ).order_by('-date_heure_arrivee')
        # ... reste inchangé ...
        self.fields['visite'].required = False
        self.fields['episode_atu'].required = False


# =============================================================================
# Hospitalisation
# =============================================================================
class HospitalisationAdministratorForm(forms.ModelForm):
    class Meta:
        model = Hospitalisation
        fields = ['admission', 'date_heure_entree', 'date_heure_sortie']
        widgets = {
            'admission': forms.Select(attrs={'class': 'form-select'}),
            'date_heure_entree': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'date_heure_sortie': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # On ne propose que les admissions validées sans hospitalisation active
        self.fields['admission'].queryset = Admission.objects.filter(
            is_deleted=False, statut='valide',
        ).exclude(
            hospitalisations__date_heure_sortie__isnull=True,
        ).order_by('-date_heure_admission')


# =============================================================================
# Mouvement
# =============================================================================
class MouvementAdministratorForm(forms.ModelForm):
    class Meta:
        model = MouvementPatient
        fields = [
            'admission', 'hospitalisation', 'type_mouvement',
            'ancien_service', 'ancienne_unite', 'ancienne_chambre', 'ancien_lit',
            'nouveau_service', 'nouvelle_unite', 'nouvelle_chambre', 'nouveau_lit',
            'motif', 'date_heure',
        ]
        widgets = {
            'admission': forms.Select(attrs={'class': 'form-select'}),
            'hospitalisation': forms.Select(attrs={'class': 'form-select'}),
            'type_mouvement': forms.Select(attrs={'class': 'form-select'}),
            'ancien_service': forms.Select(attrs={'class': 'form-select'}),
            'ancienne_unite': forms.Select(attrs={'class': 'form-select'}),
            'ancienne_chambre': forms.Select(attrs={'class': 'form-select'}),
            'ancien_lit': forms.Select(attrs={'class': 'form-select'}),
            'nouveau_service': forms.Select(attrs={'class': 'form-select'}),
            'nouvelle_unite': forms.Select(attrs={'class': 'form-select'}),
            'nouvelle_chambre': forms.Select(attrs={'class': 'form-select'}),
            'nouveau_lit': forms.Select(attrs={'class': 'form-select'}),
            'motif': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'date_heure': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['admission'].queryset = Admission.objects.filter(
            is_deleted=False,
        ).order_by('-date_heure_admission')
        self.fields['hospitalisation'].queryset = Hospitalisation.objects.filter(
            is_deleted=False, date_heure_sortie__isnull=True,
        ).order_by('-date_heure_entree')
        for f in ('ancienne_unite', 'ancienne_chambre', 'ancien_lit',
                  'nouvelle_unite', 'nouvelle_chambre', 'nouveau_lit',
                  'hospitalisation'):
            self.fields[f].required = False


# =============================================================================
# Sortie
# =============================================================================
class SortieAdministratorForm(forms.ModelForm):
    class Meta:
        model = Sortie
        fields = [
            'patient', 'admission', 'hospitalisation',
            'type_sortie', 'note', 'diagnostic', 'date_heure',
            'id_medecin', 'service_destinataire', 'service_destinataire_saisir',
            'document',
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'admission': forms.Select(attrs={'class': 'form-select'}),
            'hospitalisation': forms.Select(attrs={'class': 'form-select'}),
            'type_sortie': forms.Select(attrs={'class': 'form-select'}),
            'note': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'diagnostic': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'date_heure': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'id_medecin': forms.Select(attrs={'class': 'form-select'}),
            'service_destinataire': forms.Select(attrs={'class': 'form-select'}),
            'service_destinataire_saisir': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        self.fields['admission'].queryset = Admission.objects.filter(
            is_deleted=False, statut='valide',
        ).order_by('-date_heure_admission')
        self.fields['hospitalisation'].queryset = Hospitalisation.objects.filter(
            is_deleted=False, date_heure_sortie__isnull=True,
        ).order_by('-date_heure_entree')
        self.fields['service_destinataire'].queryset = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')
        self.fields['admission'].required = False
        self.fields['hospitalisation'].required = False
        self.fields['service_destinataire'].required = False
        self.fields['service_destinataire_saisir'].required = False


# =============================================================================
# Décès
# =============================================================================
class DecesAdministratorForm(forms.ModelForm):
    class Meta:
        model = Deces
        fields = [
            'patient', 'episode_atu', 'admission',
            'date_heure_deces',
            'cause_directe', 'cause_initiale', 'cause_associee',
            'type_cause',
            'manoeuvres_reanimation', 'duree_reanimation',
            'autopsie_demandee', 'certificat_etabli',
            'id_medecin_constat', 'id_medecin_certificateur',
            'notes', 'enregistrement',
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'episode_atu': forms.Select(attrs={'class': 'form-select'}),
            'admission': forms.Select(attrs={'class': 'form-select'}),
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
            'id_medecin_constat': forms.Select(attrs={'class': 'form-select'}),
            'id_medecin_certificateur': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = Patient.objects.filter(
            is_deleted=False,
        ).order_by('nom', 'prenom')
        self.fields['episode_atu'].queryset = EpisodeATU.objects.filter(
            is_deleted=False,
        ).order_by('-date_heure_arrivee')
        self.fields['admission'].queryset = Admission.objects.filter(
            is_deleted=False,
        ).order_by('-date_heure_admission')
        self.fields['episode_atu'].required = False
        self.fields['admission'].required = False
        
    
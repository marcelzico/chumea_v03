# patients/forms/administrator.py
"""
Formulaires côté administrateur — champ `patient` VISIBLE (spec §5.3).

Le champ `patient` peut être verrouillé quand on crée depuis la page détail
d'un patient (?patient=<pk> dans l'URL). Dans ce cas :
- le champ est remplacé par un HiddenInput (valeur non modifiable),
- le template affiche le nom du patient en lecture seule.
"""

# patients/forms/administrator.py

from django import forms

from geographie.models import Province, Region, District, Commune, Fokontany
from patients.models import (
    Patient, PersonneContacter, DocumentPatient, MedecinReferent,
)
from patients.constants import GROUPE_SANGUIN_CHOICES


class PatientAdministratorForm(forms.ModelForm):
    # ================================================================
    # Champs filtre (hors modèle) pour la cascade géographique.
    # Ils sont utilisés uniquement par le JS pour filtrer les choix
    # de Commune / Fokontany. La valeur soumise est ignorée côté serveur.
    # ================================================================
    filtre_province = forms.ModelChoiceField(
        queryset=Province.objects.filter(is_deleted=False).order_by('nom'),
        required=False,
        label="Province",
        empty_label="— Sélectionner une province —",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    filtre_region = forms.ModelChoiceField(
        queryset=Region.objects.none(),   # rempli dynamiquement par JS
        required=False,
        label="Région",
        empty_label="— Sélectionner une région —",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    filtre_district = forms.ModelChoiceField(
        queryset=District.objects.none(),
        required=False,
        label="District",
        empty_label="— Sélectionner un district —",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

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
            'date_naissance': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'},
            ),
            'adresse_exacte': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
            'genre': forms.Select(attrs={'class': 'form-select'}),
            'lieu_naissance': forms.TextInput(attrs={'class': 'form-control'}),
            'commune': forms.Select(attrs={'class': 'form-select'}),
            'fokontany': forms.Select(attrs={'class': 'form-select'}),
            'fokontany_libre': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'groupe_sanguin': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # ---- Récupération de la source de vérité : data (POST) ou instance (édition) ----
        # En mode POST : `self.data` contient les valeurs soumises (y compris
        # `filtre_district` et `commune`). On s'en sert pour peupler les querysets
        # AVANT que Django ne valide les champs.
        # En mode GET / édition : `self.instance` contient les valeurs existantes.

        district_id_pour_commune = None
        commune_id_pour_fokontany = None

        # Priorité 1 : POST (les champs filtre_* et commune sont dans self.data)
        if self.data:
            district_id_pour_commune = self.data.get('filtre_district') or None
            commune_id_pour_fokontany = self.data.get('commune') or None

            # Fallback : en édition, si le POST ne contient pas filtre_district
            # (cas rare), on déduit depuis self.instance.commune.district
            if not district_id_pour_commune and self.instance and self.instance.pk:
                if self.instance.commune_id:
                    district_id_pour_commune = str(self.instance.commune.district_id)

        # Priorité 2 : édition (GET)
        elif self.instance and self.instance.pk:
            if self.instance.commune_id:
                district_id_pour_commune = str(self.instance.commune.district_id)
                commune_id_pour_fokontany = str(self.instance.commune_id)

        # ---- Peuplement des querysets ----
        # Commune : si on connaît le district, on charge ses communes.
        if district_id_pour_commune:
            try:
                self.fields['commune'].queryset = Commune.objects.filter(
                    is_deleted=False,
                    district_id=district_id_pour_commune,
                ).order_by('nom')
            except (ValueError, TypeError):
                self.fields['commune'].queryset = Commune.objects.none()
        else:
            self.fields['commune'].queryset = Commune.objects.none()

        # Fokontany : si on connaît la commune, on charge ses fokontany.
        if commune_id_pour_fokontany:
            try:
                self.fields['fokontany'].queryset = Fokontany.objects.filter(
                    is_deleted=False,
                    commune_id=commune_id_pour_fokontany,
                ).order_by('nom')
            except (ValueError, TypeError):
                self.fields['fokontany'].queryset = Fokontany.objects.none()
        else:
            self.fields['fokontany'].queryset = Fokontany.objects.none()

        # ---- Peuplement des champs filtre (pour le rendu initial) ----
        # Region : si filtre_province est connu, on charge ses régions.
        province_id = None
        region_id = None

        if self.data:
            province_id = self.data.get('filtre_province') or None
            region_id = self.data.get('filtre_region') or None
        elif self.instance and self.instance.pk and self.instance.commune_id:
            # Mode édition : déduire depuis l'instance
            province_id = str(self.instance.commune.district.region.province_id)
            region_id = str(self.instance.commune.district.region_id)
            district_id_pour_commune = str(self.instance.commune.district_id)

        if province_id:
            try:
                self.fields['filtre_region'].queryset = Region.objects.filter(
                    is_deleted=False,
                    province_id=province_id,
                ).order_by('nom')
            except (ValueError, TypeError):
                self.fields['filtre_region'].queryset = Region.objects.none()

        if region_id:
            try:
                self.fields['filtre_district'].queryset = District.objects.filter(
                    is_deleted=False,
                    region_id=region_id,
                ).order_by('nom')
            except (ValueError, TypeError):
                self.fields['filtre_district'].queryset = District.objects.none()

        # ---- Valeurs initiales en édition (pour que les selects affichent la valeur) ----
        if self.instance and self.instance.pk and self.instance.commune_id:
            commune = self.instance.commune
            self.fields['filtre_province'].initial = commune.district.region.province_id
            self.fields['filtre_region'].initial = commune.district.region_id
            self.fields['filtre_district'].initial = commune.district_id

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('forcer_incoherence'):
            self.instance._forcer_incoherence = True
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance._forcer_incoherence = bool(self.cleaned_data.get('forcer_incoherence'))
        if commit:
            instance.save()
        return instance


# =============================================================================
# Mixin pour les formulaires qui ont un champ `patient` verrouillable
# =============================================================================
class _PatientLockableMixin:
    """
    À passer au constructeur :
        _patient_lockable=True      # active le verrouillage
        _patient_initial=<Patient>  # définit la valeur initiale (instance)
    Si `_patient_initial` est fourni, le champ `patient` est remplacé
    par un HiddenInput avec la valeur du patient.
    """

    def __init__(self, *args, **kwargs):
        self._patient_lockable = kwargs.pop('_patient_lockable', False)
        self._patient_initial = kwargs.pop('_patient_initial', None)
        super().__init__(*args, **kwargs)

        if self._patient_lockable and self._patient_initial is not None:
            # Remplacer le widget par un HiddenInput avec la valeur du patient
            self.fields['patient'].widget = forms.HiddenInput()
            self.fields['patient'].initial = self._patient_initial.pk
            # Le champ patient ne doit pas être validé par queryset (il est caché)
            self.fields['patient'].required = False


# =============================================================================
# Personne à contacter
# =============================================================================
class PersonneContacterAdministratorForm(_PatientLockableMixin, forms.ModelForm):
    class Meta:
        model = PersonneContacter
        fields = ['patient', 'nom', 'prenom', 'relation', 'qualite',
                  'telephone', 'adresse', 'principal']
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 2}),
        }

    def clean(self):
        cleaned = super().clean()
        # Si patient est caché (lockable), on récupère la valeur depuis l'instance
        if self._patient_lockable and self._patient_initial is not None:
            cleaned['patient'] = self._patient_initial
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self._patient_lockable and self._patient_initial is not None:
            instance.patient = self._patient_initial
        if commit:
            instance.save()
        return instance


# =============================================================================
# Document patient
# =============================================================================
class DocumentPatientAdministratorForm(_PatientLockableMixin, forms.ModelForm):
    class Meta:
        model = DocumentPatient
        fields = ['patient', 'titre', 'fichier', 'contexte', 'statut',
                  'description', 'statut_validation']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def clean(self):
        cleaned = super().clean()
        if self._patient_lockable and self._patient_initial is not None:
            cleaned['patient'] = self._patient_initial
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self._patient_lockable and self._patient_initial is not None:
            instance.patient = self._patient_initial
        if commit:
            instance.save()
        return instance


# =============================================================================
# Médecin référent
# =============================================================================
class MedecinReferentAdministratorForm(_PatientLockableMixin, forms.ModelForm):
    class Meta:
        model = MedecinReferent
        fields = ['patient', 'medecin', 'date_debut', 'date_fin', 'actif', 'notes']
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date'}),
            'date_fin': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def clean(self):
        cleaned = super().clean()
        if self._patient_lockable and self._patient_initial is not None:
            cleaned['patient'] = self._patient_initial
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self._patient_lockable and self._patient_initial is not None:
            instance.patient = self._patient_initial
        if commit:
            instance.save()
        return instance


# =============================================================================
# Import CSV patients
# =============================================================================
class ImportPatientsCSVForm(forms.Form):
    fichier = forms.FileField(
        label="Fichier CSV",
        help_text=(
            "Colonnes obligatoires : nom, prenom, genre (M/F/I), "
            "date_naissance (AAAA-MM-JJ ou JJ/MM/AAAA). "
            "Colonnes optionnelles : lieu_naissance, telephone, "
            "groupe_sanguin, commune_nom, district_nom, region_nom, "
            "province_nom, fokontany_nom, fokontany_libre, adresse_exacte."
        ),
        widget=forms.ClearableFileInput(attrs={
            'accept': '.csv,text/csv',
            'class': 'form-control',
        }),
    )

    def clean_fichier(self):
        fichier = self.cleaned_data['fichier']
        if not fichier.name.lower().endswith('.csv'):
            raise forms.ValidationError(
                "Le fichier doit être au format .csv."
            )
        if fichier.size > 5 * 1024 * 1024:   # 5 Mo
            raise forms.ValidationError(
                "Le fichier dépasse la taille maximale autorisée (5 Mo)."
            )
        return fichier



# =============================================================================
# Actions groupées sur les patients
# =============================================================================
class BulkActionForm(forms.Form):
    """
    Formulaire des actions groupées sur les patients.

    Le champ `action` détermine quelle action exécuter.
    Les champs `medecin_referent` et `groupe_sanguin` ne sont requis
    que pour leur action respective — validé dans `clean()`.
    """

    ACTION_CHOICES = [
        ('', '— Choisir une action —'),
        ('export', 'Exporter en CSV'),
        ('delete', 'Supprimer (soft delete)'),
        ('assign_medecin', 'Assigner un médecin référent'),
        ('change_groupe', 'Changer le groupe sanguin'),
    ]

    action = forms.ChoiceField(
        choices=ACTION_CHOICES,
        required=True,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'bulkActionSelect',
        }),
    )

    medecin_referent = forms.ModelChoiceField(
        queryset=MedecinReferent._meta.get_field('medecin').related_model.objects.none(),
        required=False,
        label='Médecin référent',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'bulkMedecinSelect',
        }),
    )

    groupe_sanguin = forms.ChoiceField(
        choices=GROUPE_SANGUIN_CHOICES,
        required=False,
        label='Groupe sanguin',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'bulkGroupeSelect',
        }),
    )

    selection = forms.CharField(
        required=True,
        widget=forms.HiddenInput(attrs={'id': 'bulkSelectionInput'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Peupler le queryset des médecins : utilisateurs avec profil 'medecin'
        from utilisateur.models import Utilisateur
        from utilisateur.constants import PROFILS_CLINICIEN
        self.fields['medecin_referent'].queryset = Utilisateur.objects.filter(
            is_deleted=False,
            is_active=True,
            profils__profil='medecin',
            profils__actif=True,
            profils__is_deleted=False,
        ).distinct().order_by('nom', 'prenom')

    def clean(self):
        cleaned = super().clean()
        action = cleaned.get('action')

        if action == 'assign_medecin' and not cleaned.get('medecin_referent'):
            self.add_error(
                'medecin_referent',
                "Sélectionnez un médecin référent pour cette action.",
            )

        if action == 'change_groupe' and not cleaned.get('groupe_sanguin'):
            self.add_error(
                'groupe_sanguin',
                "Sélectionnez un groupe sanguin pour cette action.",
            )

        # Parsing de la sélection : "uuid1,uuid2,uuid3"
        selection_str = cleaned.get('selection', '')
        pks = [p.strip() for p in selection_str.split(',') if p.strip()]
        if not pks:
            self.add_error(
                'selection',
                "Aucun patient sélectionné.",
            )
        cleaned['selection_pks'] = pks

        return cleaned



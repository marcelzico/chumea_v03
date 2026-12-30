# utilisateur/forms/administrator.py
"""
Formulaires administrateur pour Utilisateur et Profil.

RÈGLE : aucun formulaire clinicien ici (spec §13 règle 1).
"""

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from utilisateur.constants import (
    PROFIL_CHOICES,
    SPECIALITE_CHOICES,
)
from utilisateur.models import Utilisateur, Profil


# =============================================================================
# Utilisateur — création
# =============================================================================
class UtilisateurCreateForm(forms.ModelForm):
    """
    Création d'un utilisateur avec mot de passe.

    Le mot de passe est validé par `validate_password()` (règles Django
    standards : longueur, complexité, non commun, etc.).
    """

    password1 = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'autocomplete': 'new-password',
        }),
        help_text="Minimum 8 caractères, pas entièrement numérique.",
    )
    password2 = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'autocomplete': 'new-password',
        }),
    )

    class Meta:
        model = Utilisateur
        fields = ['email', 'nom', 'prenom', 'telephone', 'is_active']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if Utilisateur.all_objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "Un utilisateur avec cet email existe déjà."
            )
        return email

    def clean_password1(self):
        password1 = self.cleaned_data.get('password1')
        if password1:
            # Validation Django standard
            validate_password(password1)
        return password1

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', "Les deux mots de passe ne correspondent pas.")
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.set_password(self.cleaned_data['password1'])
        if commit:
            instance.save()
        return instance


# =============================================================================
# Utilisateur — modification
# =============================================================================
class UtilisateurUpdateForm(forms.ModelForm):
    """
    Modification d'un utilisateur. Le mot de passe n'est PAS modifiable ici
    (page dédiée : `UtilisateurPasswordResetView`).
    """

    class Meta:
        model = Utilisateur
        fields = ['email', 'nom', 'prenom', 'telephone', 'is_active']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = Utilisateur.all_objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError(
                "Un autre utilisateur utilise déjà cet email."
            )
        return email


# =============================================================================
# Profil
# =============================================================================
class ProfilForm(forms.ModelForm):
    """
    Création / modification d'un profil.

    Le queryset des services est peuplé côté vue (via `ServiceScope...` non
    applicable ici car c'est un admin qui gère TOUS les services).
    """

    class Meta:
        model = Profil
        fields = [
            'utilisateur', 'profil', 'service', 'specialite',
            'identifiant_service', 'identifiant_national',
            'date_debut', 'date_fin', 'actif', 'biographie',
        ]
        widgets = {
            'utilisateur': forms.Select(attrs={'class': 'form-select'}),
            'profil': forms.Select(attrs={'class': 'form-select'}),
            'titre': forms.Select(attrs={'class': 'form-select'}),
            'service': forms.Select(attrs={'class': 'form-select'}),
            'specialite': forms.Select(attrs={'class': 'form-select'}),
            'identifiant_service': forms.TextInput(attrs={'class': 'form-control'}),
            'identifiant_national': forms.TextInput(attrs={'class': 'form-control'}),
            'date_debut': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'date_fin': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'biographie': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['utilisateur'].queryset = Utilisateur.objects.filter(
            is_deleted=False,
            visible_pour_admin=True,
        ).order_by('nom', 'prenom')
        from etablissements.models import Service
        self.fields['service'].queryset = Service.objects.filter(
            is_deleted=False,
        ).order_by('nom')

    def clean(self):
        cleaned = super().clean()
        utilisateur = cleaned.get('utilisateur')
        profil = cleaned.get('profil')
        service = cleaned.get('service')

        if utilisateur and profil and service:
            qs = Profil.objects.filter(
                utilisateur=utilisateur,
                profil=profil,
                service=service,
                is_deleted=False,
            )
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError(
                    "Cet utilisateur a déjà un profil identique "
                    f"({profil} sur {service})."
                )

        # Dates cohérentes
        debut = cleaned.get('date_debut')
        fin = cleaned.get('date_fin')
        if debut and fin and fin < debut:
            self.add_error(
                'date_fin',
                "La date de fin ne peut pas précéder la date de début.",
            )

        return cleaned


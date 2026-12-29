# utilisateur/models.py

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from core.models import BaseModel
from etablissements.models import Service
from .constants import (
    PROFIL_CHOICES,
    SPECIALITE_CHOICES,
    PROFILS_ADMINISTRATEUR,
    PROFILS_CLINICIEN,
    PROFILS_SOUS_SUPERVISION,
)
from .managers import UtilisateurManager


class Utilisateur(AbstractBaseUser, PermissionsMixin, BaseModel):
    """
    Utilisateur custom CHUMEA.
    Email = identifiant de connexion.
    Un utilisateur peut avoir plusieurs Profils (multi-service / multi-rôle).
    """

    email = models.EmailField(unique=True, verbose_name='Email')
    nom = models.CharField(max_length=128, verbose_name='Nom')
    prenom = models.CharField(max_length=128, verbose_name='Prénom')
    telephone = models.CharField(max_length=32, blank=True, verbose_name='Téléphone')

    is_active = models.BooleanField(default=True, verbose_name='Actif')
    is_staff = models.BooleanField(default=False, verbose_name='Accès admin technique')
    date_joined = models.DateTimeField(default=timezone.now, verbose_name="Date d'inscription")

    objects = UtilisateurManager()
    all_objects = models.Manager()  # inclut les soft-deleted

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nom', 'prenom']

    class Meta(BaseModel.Meta):
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"{self.prenom} {self.nom} <{self.email}>"

    # ------------------------------------------------------------------
    # Propriétés de base
    # ------------------------------------------------------------------
    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}".strip()

    def get_full_name(self):
        return self.nom_complet

    def get_short_name(self):
        return self.prenom

    # ------------------------------------------------------------------
    # Helpers Profils & Services (cœur de la sécurité)
    # ------------------------------------------------------------------
    def profils_actifs(self):
        """Retourne les profils actuellement actifs de l'utilisateur."""
        return self.profils.filter(actif=True, is_deleted=False)

    def services_autorises(self):
        """
        Liste des services auxquels l'utilisateur a accès
        via ses profils actifs.
        C'est la source de vérité pour le service scope.
        """
        return Service.objects.filter(
            profils__utilisateur=self,
            profils__actif=True,
            profils__is_deleted=False,
            is_deleted=False,
        ).distinct()

    def has_profil(self, code_profil: str) -> bool:
        return self.profils_actifs().filter(profil=code_profil).exists()

    def is_administrator(self) -> bool:
        """True si l'utilisateur a au moins un profil du côté administration."""
        return self.profils_actifs().filter(profil__in=PROFILS_ADMINISTRATEUR).exists()

    def is_clinician(self) -> bool:
        """True si l'utilisateur a au moins un profil clinique."""
        return self.profils_actifs().filter(profil__in=PROFILS_CLINICIEN).exists()

    def is_under_supervision(self) -> bool:
        """
        True si l'utilisateur a uniquement des profils qui peuvent
        nécessiter une validation médicale (interne, étudiant…).
        La règle exacte reste model-by-model.
        """
        actifs = self.profils_actifs()
        if not actifs.exists():
            return False
        return not actifs.exclude(profil__in=PROFILS_SOUS_SUPERVISION).exists()

    def can_access_service(self, service) -> bool:
        """Vérifie si l'utilisateur peut accéder à un service donné."""
        if self.is_superuser:
            return True
        return self.services_autorises().filter(pk=service.pk).exists()


class Profil(BaseModel):
    """
    Un profil lie un Utilisateur à un rôle + un Service.
    Un même utilisateur peut avoir plusieurs profils
    (ex. Médecin en Pédiatrie + Responsable de service).
    """

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name='profils',
        verbose_name='Utilisateur',
    )
    profil = models.CharField(
        max_length=40,
        choices=PROFIL_CHOICES,
        verbose_name='Profil',
    )
    specialite = models.CharField(
        max_length=40,
        choices=SPECIALITE_CHOICES,
        blank=True,
        null=True,
        verbose_name='Spécialité',
    )
    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name='profils',
        verbose_name='Service',
    )

    identifiant_service = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Identifiant dans le service',
    )
    identifiant_national = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Identifiant national',
        help_text='ONM pour les médecins, etc.',
    )

    photo = models.ImageField(
        upload_to='profils/photos/',
        blank=True,
        null=True,
        verbose_name='Photo de profil',
    )
    piece_identite_face = models.ImageField(
        upload_to='profils/identite/',
        blank=True,
        null=True,
        verbose_name="Pièce d'identité (face)",
    )
    piece_identite_dos = models.ImageField(
        upload_to='profils/identite/',
        blank=True,
        null=True,
        verbose_name="Pièce d'identité (dos)",
    )
    biographie = models.TextField(blank=True, verbose_name='Biographie')

    date_debut = models.DateField(null=True, blank=True, verbose_name='Date de début')
    date_fin = models.DateField(null=True, blank=True, verbose_name='Date de fin')
    actif = models.BooleanField(default=True, verbose_name='Actif')

    class Meta(BaseModel.Meta):
        verbose_name = 'Profil'
        verbose_name_plural = 'Profils'
        ordering = ['utilisateur__nom', 'profil']
        constraints = [
            models.UniqueConstraint(
                fields=['utilisateur', 'profil', 'service'],
                name='unique_profil_par_user_service',
            )
        ]

    def __str__(self):
        return f"{self.utilisateur.nom_complet} — {self.get_profil_display()} ({self.service})"

    def est_expire(self) -> bool:
        """Retourne True si la date_fin est dépassée."""
        if self.date_fin is None:
            return False
        return self.date_fin < timezone.now().date()

    def desactiver_si_expire(self):
        """Désactive automatiquement le profil s'il est expiré."""
        if self.actif and self.est_expire():
            self.actif = False
            self.save(update_fields=['actif', 'updated_at'])


# utilisateur/models.py

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from core.models import BaseModel
from etablissements.models import Service
from .constants import (
    PROFIL_CHOICES,
    SPECIALITE_CHOICES,
    TITRE_CHOICES,
    PROFILS_ADMINISTRATEUR,
    PROFILS_CLINICIEN,
    PROFILS_SOUS_SUPERVISION,
)
from .managers import UtilisateurManager


class Utilisateur(AbstractBaseUser, PermissionsMixin, BaseModel):
    """
    Utilisateur custom CHUMEA. Email = identifiant de connexion.

    Un utilisateur peut avoir PLUSIEURS Profils actifs (multi-service / multi-rôle).

    ⚠️ IMPORTANT :
    - `is_superuser` et `is_staff` sont RÉSERVÉS à l'admin Django (/admin/).
      Ils n'interviennent JAMAIS dans la logique métier CHUMEA.
    - Les permissions métier CHUMEA sont portées par les Profils.
    - Un superuser qui doit accéder à l'interface CHUMEA doit avoir un Profil
      (administrateur, medecin, etc.) comme tout le monde.
    """

    email = models.EmailField(unique=True, verbose_name='Email')
    nom = models.CharField(max_length=128, verbose_name='Nom')
    prenom = models.CharField(max_length=128, verbose_name='Prénom')
    telephone = models.CharField(max_length=32, blank=True, verbose_name='Téléphone')

    visible_pour_admin = models.BooleanField(
        default=True,
        verbose_name="Visible pour l'administrateur CHUMEA",
        help_text=(
            "Si décoché, cet utilisateur n'apparaît pas dans l'interface "
            "d'administration CHUMEA (/administration/utilisateurs/). "
            "Recommandé : décocher pour les superusers afin d'éviter "
            "une suppression accidentelle. Ce champ n'affecte PAS "
            "l'accès à /admin/ (Django)."
        ),
    )
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    is_staff = models.BooleanField(default=False, verbose_name='Accès admin Django')
    date_joined = models.DateTimeField(default=timezone.now, verbose_name="Date d'inscription")

    objects = UtilisateurManager()
    all_objects = models.Manager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nom', 'prenom']

    class Meta(BaseModel.Meta):
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"{self.prenom} {self.nom} <{self.email}>"

    # ------------------------------------------------------------------ #
    # Identité
    # ------------------------------------------------------------------ #
    @property
    def nom_complet(self):
        return f"{self.nom.upper()} {self.prenom}".strip()

    def get_full_name(self):
        return self.nom_complet

    def get_short_name(self):
        return self.prenom

    # ------------------------------------------------------------------ #
    # Profils & services — cœur de la sécurité métier
    # ------------------------------------------------------------------ #
    def profils_actifs(self):
        """Profils actifs (non soft-deleted, marqués actif, non expirés)."""
        today = timezone.now().date()
        return self.profils.filter(
            actif=True,
            is_deleted=False,
        ).filter(
            models.Q(date_fin__isnull=True) | models.Q(date_fin__gte=today)
        )

    def services_autorises(self):
        """
        Queryset des Services accessibles via les profils actifs.
        Source de vérité UNIQUE pour la portée par service.
        """
        service_ids = (
            self.profils_actifs()
            .values_list('service_id', flat=True)
            .distinct()
        )
        return Service.objects.filter(
            id__in=service_ids,
            is_deleted=False,
        )

    def has_profil(self, code_profil: str) -> bool:
        """Vrai si l'utilisateur a un profil actif correspondant au code."""
        return self.profils_actifs().filter(profil=code_profil).exists()

    def roles(self) -> set:
        """Set des codes de profils actifs (utile pour tests/debug)."""
        return set(self.profils_actifs().values_list('profil', flat=True))

    # ------------------------------------------------------------------ #
    # Familles de profils — basées UNIQUEMENT sur les profils actifs.
    # Aucune référence à is_superuser ni is_staff.
    # ------------------------------------------------------------------ #
    def is_administrator(self) -> bool:
        """Vrai si l'utilisateur a AU MOINS UN profil actif administrateur."""
        return self.profils_actifs().filter(profil__in=PROFILS_ADMINISTRATEUR).exists()

    def is_clinician(self) -> bool:
        """Vrai si l'utilisateur a AU MOINS UN profil actif clinicien."""
        return self.profils_actifs().filter(profil__in=PROFILS_CLINICIEN).exists()

    def is_under_supervision(self) -> bool:
        """
        Vrai si l'utilisateur a AU MOINS UN profil actif sous supervision
        (interne, étudiant, stagiaire). La règle exacte reste model-by-model :
        c'est à la vue/modèle concerné de décider si l'action nécessite
        une validation.
        """
        return self.profils_actifs().filter(
            profil__in=PROFILS_SOUS_SUPERVISION,
        ).exists()

    # ------------------------------------------------------------------ #
    # Accès service
    # ------------------------------------------------------------------ #
    def can_access_service(self, service) -> bool:
        """Vrai si l'utilisateur a un profil actif sur ce service."""
        if not service:
            return False
        return self.profils_actifs().filter(service=service).exists()


class Profil(BaseModel):
    """
    Profil métier d'un utilisateur sur UN service.

    - Un utilisateur peut avoir plusieurs profils (multi-profils).
    - Chaque profil est lié à EXACTEMENT UN service (spec §3.2).
    - Le champ `profil` porte le rôle métier (voir PROFIL_CHOICES).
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
    titre = models.CharField(
        max_length=16,
        choices=TITRE_CHOICES,
        blank=True,
        default='',
        verbose_name='Titre',
        help_text="Titre honorifique (Professeur, Docteur, etc.).",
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
                condition=models.Q(is_deleted=False),
                name='unique_profil_par_user_service',
            )
        ]

    def __str__(self):
        return (
            f"{self.utilisateur.nom_complet} — "
            f"{self.get_profil_display()} ({self.service})"
        )

    def est_expire(self) -> bool:
        """Vrai si la date_fin est dépassée."""
        if self.date_fin is None:
            return False
        return self.date_fin < timezone.now().date()

    def desactiver_si_expire(self):
        """Désactive le profil s'il est expiré."""
        if self.actif and self.est_expire():
            self.actif = False
            self.save(update_fields=['actif', 'updated_at'])
            
            
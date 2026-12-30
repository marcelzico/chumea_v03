from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db.models import Q
from django.db import models, transaction
from django.utils import timezone

from core.models import BaseModel
from geographie.models import Commune, Fokontany
from .constants import (
    GENRE_CHOICES, CONTACT_CHOIX, QUALITE_CHOICES,
    GROUPE_SANGUIN_CHOICES, CONTEXTE_DOCUMENT_CHOICES,
    STATUT_DOCUMENT_CHOICES, STATUT_VALIDATION_CHOICES,
    TAILLE_MAX_DOCUMENT_MO,
)


# =============================================================================
# Queryset Patient — Couche 1 (identité) + accès scopé (Couches 2/3/4)
# =============================================================================
class PatientQuerySet(models.QuerySet):
    """QuerySet avec recherche anti-doublon + accès par couches."""

    # ---- Couche 1 : identité hospitalière (tout clinicien authentifié) ----
    def rechercher(self, nom=None, prenom=None, date_naissance=None,
            genre=None, telephone=None, numero_patient=None):
        qs = self.filter(is_deleted=False)
        if numero_patient:
            qs = qs.filter(numero_patient__icontains=numero_patient.strip())
        if nom:
            qs = qs.filter(nom__icontains=nom.strip())
        if prenom:
            qs = qs.filter(prenom__icontains=prenom.strip())
        if date_naissance:
            qs = qs.filter(date_naissance=date_naissance)
        if genre:
            qs = qs.filter(genre=genre)
        if telephone:
            qs = qs.filter(telephone=telephone)
        return qs.order_by('nom', 'prenom', 'date_naissance')

    # ---- Couches 2/3/4 : patients accessibles en accès clinique complet ----
    def accessibles_par(self, user):
        """
        Retourne les patients pour lesquels `user` a un accès complet :
        - administrateur / superuser : tous
        - médecin référent : ses patients
        - clinicien : patients ayant une admission dans un de ses services
          (implémenté via relation reverse une fois `admission` créée)
        - résumé de sortie : patients sortis avec résumé publié
          (implémenté via relation reverse une fois `admission` créée)
        """
        if not user or not user.is_authenticated:
            return self.none()
        if user.is_superuser or user.is_administrator():
            return self.filter(is_deleted=False)

        # Médecin référent
        q_referent = Q(
            medecins_referents__medecin=user,
            medecins_referents__actif=True,
        )

        # TODO(admission) : ajouter
        # q_service = Q(admissions__service__in=user.services_autorises())
        # q_resume = Q(admissions__statut='sorti', admissions__resume_publie=True)
        q = q_referent
        return self.filter(q, is_deleted=False).distinct()

    def identite_pour(self, user):
        """Couche 1 : tout clinicien authentifié voit l'identité de base."""
        if not user or not user.is_authenticated:
            return self.none()
        if user.is_clinician() or user.is_administrator() or user.is_superuser:
            return self.filter(is_deleted=False)
        return self.none()

    def rechercher_global(self, q):
        """
        Recherche multi-champs avec OR.

        Un patient est retourné si `q` apparaît dans AU MOINS un des champs :
        numero_patient, nom, prenom, telephone.

        Utilisé par :
        - la liste admin (/administration/patients/?q=...)
        - la recherche clinicien (/clinician/patients/recherche/?q=...)
        - l'API de recherche (/api/patients/recherche/?q=...)
        """
        q = (q or '').strip()
        if not q:
            return self.filter(is_deleted=False)
        return self.filter(
            Q(numero_patient__icontains=q)
            | Q(nom__icontains=q)
            | Q(prenom__icontains=q)
            | Q(telephone__icontains=q),
            is_deleted=False,
        ).order_by('nom', 'prenom', 'date_naissance')


# =============================================================================
# Patient
# =============================================================================
class Patient(BaseModel):
    numero_patient = models.CharField(
        max_length=32, unique=True, db_index=True,
        verbose_name='Numéro patient',
    )
    nom = models.CharField(max_length=128, verbose_name='Nom')
    prenom = models.CharField(max_length=128, verbose_name='Prénom')
    genre = models.CharField(max_length=1, choices=GENRE_CHOICES, verbose_name='Genre')
    date_naissance = models.DateField(verbose_name='Date de naissance')
    lieu_naissance = models.CharField(max_length=255, blank=True, verbose_name='Lieu de naissance')
    adresse_exacte = models.TextField(blank=True, verbose_name='Adresse exacte')
    commune = models.ForeignKey(
        Commune, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='patients', verbose_name='Commune',
    )
    fokontany = models.ForeignKey(
        Fokontany, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='patients', verbose_name='Fokontany (référentiel)',
    )
    fokontany_libre = models.CharField(
        max_length=255, blank=True,
        verbose_name='Fokontany (saisie libre)',
        help_text="Utiliser si le fokontany n'est pas dans le référentiel.",
    )
    telephone = models.CharField(max_length=32, blank=True, verbose_name='Téléphone')
    groupe_sanguin = models.CharField(
        max_length=8, choices=GROUPE_SANGUIN_CHOICES,
        default='inconnu', verbose_name='Groupe sanguin',
    )

    objects = PatientQuerySet.as_manager()
    all_objects = models.Manager()

    class Meta(BaseModel.Meta):
        verbose_name = 'Patient'
        verbose_name_plural = 'Patients'
        constraints = [
            models.UniqueConstraint(
                fields=['nom', 'prenom', 'date_naissance', 'genre'],
                name='unique_patient_identite',
            )
        ]
        indexes = [
            models.Index(fields=['nom', 'prenom']),
            models.Index(fields=['numero_patient']),
        ]

    def __str__(self):
        return f"{self.numero_patient} — {self.nom_complet}"

    @property
    def nom_complet(self):
        return f"{self.nom.upper()} {self.prenom}".strip()

    @property
    def age(self):
        today = date.today()
        return (
            today.year - self.date_naissance.year
            - ((today.month, today.day) < (self.date_naissance.month, self.date_naissance.day))
        )

    @property
    def age_detaille(self):
        """
        Retourne l'âge détaillé : années, mois, jours, texte_court, texte_long,
        categorie. Voir patients.services.age.
        """
        from patients.services.age import age_detaille
        return age_detaille(self.date_naissance)
    
    @property
    def age_affiche(self):
        """
        Version courte pour tableaux / badges : "5 jours", "3 mois 2 jours",
        "12 ans 5 mois".

        Pour le format complet (années + mois + jours), utiliser :
            patient.age_detaille['texte_long']
        """
        return self.age_detaille['texte_court']

    @property
    def age_affiche_long(self):
        """Version longue pour fiches patient : "2 ans, 5 mois et 20 jours"."""
        return self.age_detaille['texte_long']

    @property
    def age_mois(self):
        today = date.today()
        return (today.year - self.date_naissance.year) * 12 + (today.month - self.date_naissance.month) \
            - (1 if today.day < self.date_naissance.day else 0)

    @property
    def fokontany_affiche(self):
        """Affiche le fokontany référentiel si présent, sinon la saisie libre."""
        if self.fokontany:
            return self.fokontany.nom
        return self.fokontany_libre or '—'

    def clean(self):
        super().clean()
        # 1) Incohérence fokontany référentiel vs commune
        if self.commune and self.fokontany and self.fokontany.commune_id != self.commune_id:
            if not getattr(self, '_forcer_incoherence', False):
                raise ValidationError(
                    "Le fokontany sélectionné n'appartient pas à la commune choisie. "
                    "Corrigez la sélection ou cochez « Forcer l'incohérence »."
                )
        # 2) Double saisie fokontany (référentiel + libre)
        if self.fokontany and self.fokontany_libre:
            raise ValidationError(
                "Renseignez soit le fokontany du référentiel, soit la saisie libre, "
                "pas les deux à la fois."
            )

    def save(self, *args, **kwargs):
        if not self.numero_patient:
            self.numero_patient = self._generer_numero_patient()
        super().save(*args, **kwargs)

    @classmethod
    def _generer_numero_patient(cls):
        """Génération séquentielle PAT-ANNÉE-NNNNNN.
        NOTE : en développement on accepte cette version ; en production,
        préférer une séquence PostgreSQL ou une table de compteurs.
        """
        year = timezone.now().year
        prefix = f'PAT-{year}-'
        with transaction.atomic():
            last = (
                cls.all_objects
                .select_for_update()
                .filter(numero_patient__startswith=prefix)
                .order_by('-numero_patient')
                .values_list('numero_patient', flat=True)
                .first()
            )
            if last:
                try:
                    seq = int(last.split('-')[-1]) + 1
                except ValueError:
                    seq = 1
            else:
                seq = 1
        return f'{prefix}{seq:06d}'
    

# =============================================================================
# Médecin référent (Couche 4 — spec §4 et §15.5)
# =============================================================================
class MedecinReferent(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='medecins_referents',
        verbose_name='Patient',
    )
    medecin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='patients_referes',
        verbose_name='Médecin référent',
    )
    date_debut = models.DateField(default=date.today, verbose_name='Date de début')
    date_fin = models.DateField(null=True, blank=True, verbose_name='Date de fin')
    actif = models.BooleanField(default=True, verbose_name='Actif')
    notes = models.TextField(blank=True, verbose_name='Notes')

    class Meta(BaseModel.Meta):
        verbose_name = 'Médecin référent'
        verbose_name_plural = 'Médecins référents'
        constraints = [
            models.UniqueConstraint(
                fields=['patient', 'medecin'],
                condition=Q(actif=True, is_deleted=False),
                name='unique_medecin_referent_actif',
            )
        ]

    def __str__(self):
        return f"Dr {self.medecin} → {self.patient.numero_patient}"

    def clean(self):
        super().clean()
        if self.date_fin and self.date_debut and self.date_fin < self.date_debut:
            raise ValidationError("La date de fin ne peut pas précéder la date de début.")


# =============================================================================
# Personne à contacter
# =============================================================================
class PersonneContacter(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='contacts',
        verbose_name='Patient',
    )
    nom = models.CharField(max_length=128, verbose_name='Nom')
    prenom = models.CharField(max_length=128, blank=True, verbose_name='Prénom')
    relation = models.CharField(
        max_length=32, choices=CONTACT_CHOIX, verbose_name='Relation',
    )
    qualite = models.CharField(
        max_length=32, choices=QUALITE_CHOICES, blank=True,
        verbose_name='Qualité',
    )
    telephone = models.CharField(max_length=32, blank=True, verbose_name='Téléphone')
    adresse = models.TextField(blank=True, verbose_name='Adresse')
    principal = models.BooleanField(default=False, verbose_name='Contact principal')

    class Meta(BaseModel.Meta):
        verbose_name = 'Personne à contacter'
        verbose_name_plural = 'Personnes à contacter'
        constraints = [
            models.UniqueConstraint(
                fields=['patient'],
                condition=Q(principal=True, is_deleted=False),
                name='unique_contact_principal_par_patient',
            )
        ]

    def __str__(self):
        return f"{self.nom} ({self.get_relation_display()}) — {self.patient.numero_patient}"


# =============================================================================
# Document patient (+ workflow de validation, spec §3.3)
# =============================================================================
class DocumentPatient(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='documents',
        verbose_name='Patient',
    )
    titre = models.CharField(max_length=255, verbose_name='Titre')
    fichier = models.FileField(
        upload_to='patients/documents/%Y/%m/', blank=True, null=True,
        verbose_name='Fichier',
        validators=[
            FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'webp']),
        ],
    )
    contexte = models.CharField(
        max_length=32, choices=CONTEXTE_DOCUMENT_CHOICES,
        default='admission', verbose_name='Contexte',
    )
    statut = models.CharField(
        max_length=16, choices=STATUT_DOCUMENT_CHOICES,
        default='brouillon', verbose_name='Statut',
    )
    description = models.TextField(blank=True, verbose_name='Description')

    # --- Workflow de validation (spec §3.3) ---
    statut_validation = models.CharField(
        max_length=16, choices=STATUT_VALIDATION_CHOICES,
        default='brouillon', verbose_name='Statut de validation',
    )
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='documents_valides',
        verbose_name='Validé par',
    )
    date_validation = models.DateTimeField(
        null=True, blank=True, verbose_name='Date de validation',
    )
    motif_rejet = models.TextField(blank=True, verbose_name='Motif de rejet')

    class Meta(BaseModel.Meta):
        verbose_name = 'Document patient'
        verbose_name_plural = 'Documents patient'

    def __str__(self):
        return f"{self.titre} ({self.patient.numero_patient})"

    def clean(self):
        super().clean()
        # Taille max du fichier
        if self.fichier and self.fichier.size > TAILLE_MAX_DOCUMENT_MO * 1024 * 1024:
            raise ValidationError(
                f"Le fichier dépasse la taille maximale autorisée "
                f"({TAILLE_MAX_DOCUMENT_MO} Mo)."
            )

    # Helpers de workflow
    def valider(self, user):
        self.statut_validation = 'valide'
        self.valide_par = user
        self.date_validation = timezone.now()
        self.motif_rejet = ''
        self.save(update_fields=['statut_validation', 'valide_par', 'date_validation', 'motif_rejet', 'updated_at'])

    def rejeter(self, user, motif):
        self.statut_validation = 'rejete'
        self.valide_par = user
        self.date_validation = timezone.now()
        self.motif_rejet = motif or ''
        self.save(update_fields=['statut_validation', 'valide_par', 'date_validation', 'motif_rejet', 'updated_at'])
        
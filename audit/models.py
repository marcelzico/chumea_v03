# audit/models.py
"""
Modèle AuditLog — journal append-only.

Règles :
- Une ligne n'est JAMAIS modifiée après création (append-only).
- Une ligne n'est JAMAIS supprimée (pas de soft delete — c'est un journal).
- Les références vers les objets métier (Patient, Utilisateur…) sont
  des UUIDs stockés en CharField, PAS des ForeignKey. Raison : si l'objet
  est supprimé (soft ou hard), le journal doit rester lisible et
  conserver la trace de ce qui existait au moment de l'action.
"""

import uuid

from django.db import models
from django.utils import timezone

from audit.constants import CATEGORIE_CHOICES, NIVEAU_CHOICES, NIVEAU_INFO


class AuditLog(models.Model):
    """
    Entrée du journal d'audit.

    Chaque entrée est un FAIT MÉTIER :
    - qui (acteur)
    - quoi (action sémantique)
    - sur quoi (type + id + libellé de la cible)
    - quand (timestamp)
    - d'où (IP, user-agent)
    - avec quel contexte (métadonnées JSON)
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ---- Qui ----
    acteur = models.ForeignKey(
        'utilisateur.Utilisateur',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        verbose_name='Acteur',
        help_text="Utilisateur ayant effectué l'action. NULL si système ou anonyme.",
    )
    acteur_email = models.CharField(
        max_length=254,
        blank=True,
        verbose_name='Email acteur (snapshot)',
        help_text="Email au moment de l'action — conservé même si le compte est supprimé.",
    )
    acteur_nom_complet = models.CharField(
        max_length=256,
        blank=True,
        verbose_name='Nom complet acteur (snapshot)',
    )

    # ---- Quoi ----
    action = models.CharField(
        max_length=64,
        db_index=True,
        verbose_name='Action',
        help_text="Identifiant sémantique (ex. patient.supprime).",
    )
    categorie = models.CharField(
        max_length=32,
        choices=CATEGORIE_CHOICES,
        db_index=True,
        verbose_name='Catégorie',
    )
    niveau = models.CharField(
        max_length=16,
        choices=NIVEAU_CHOICES,
        default=NIVEAU_INFO,
        db_index=True,
        verbose_name='Niveau',
    )

    # ---- Sur quoi ----
    cible_type = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        verbose_name='Type de cible',
        help_text="Ex. 'Patient', 'Utilisateur', 'Profil'.",
    )
    cible_id = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        verbose_name='ID de la cible',
        help_text="UUID de l'objet concerné (stocké en texte).",
    )
    cible_libelle = models.CharField(
        max_length=256,
        blank=True,
        verbose_name='Libellé de la cible',
        help_text="Représentation lisible au moment de l'action (snapshot).",
    )

    # ---- Contexte ----
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Métadonnées',
        help_text="Contexte additionnel : motif, valeurs modifiées, filtres, etc.",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name='Adresse IP',
    )
    user_agent = models.TextField(
        blank=True,
        verbose_name='User-Agent',
    )

    # ---- Quand ----
    timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name='Horodatage',
    )

    class Meta:
        verbose_name = "Entrée d'audit"
        verbose_name_plural = "Journal d'audit"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['categorie', '-timestamp']),
            models.Index(fields=['acteur', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
            models.Index(fields=['cible_type', 'cible_id']),
        ]

    def __str__(self):
        acteur = self.acteur_email or 'système'
        return f"[{self.timestamp:%d/%m/%Y %H:%M}] {acteur} → {self.action}"

    # ------------------------------------------------------------------ #
    # Helpers d'affichage
    # ------------------------------------------------------------------ #
    @property
    def acteur_affiche(self):
        if self.acteur_nom_complet:
            return self.acteur_nom_complet
        if self.acteur_email:
            return self.acteur_email
        return 'Système'

    @property
    def cible_affiche(self):
        if self.cible_type and self.cible_libelle:
            return f"{self.cible_type} — {self.cible_libelle}"
        if self.cible_type:
            return f"{self.cible_type} {self.cible_id}"
        return '—'

    def est_critique(self):
        return self.niveau == 'CRITICAL'




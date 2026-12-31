"""
Modèles M12 — consultations.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.models import BaseModel

from . import constants
from etablissements.models import Service


# ╔════════════════════════════════════════════════════════════╗
# ║  VISITE                                                    ║
# ╚════════════════════════════════════════════════════════════╝

class Visite(BaseModel):
    patient = models.ForeignKey(
        'patients.Patient', on_delete=models.CASCADE,
        related_name='visites', verbose_name='Patient',
    )
    id_medecin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='+', verbose_name='Médecin',
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    temporalite = models.CharField(
        max_length=50,
        choices=constants.TEMPORALITE_VISITE_CHOICES,
        default='non_rendez_vous',   # ← NOUVEAU : valeur par défaut
        verbose_name='Temporalité de la visite',
    )
    type_visite = models.CharField(
        max_length=32, choices=constants.TYPE_VISITE_CHOICES,
        default='consultation_externe', verbose_name='Type de visite',
    )
    date = models.DateField(default=timezone.localdate, verbose_name='Date')
    heure_debut = models.TimeField(null=True, blank=True, verbose_name='Heure de début')
    heure_fin = models.TimeField(null=True, blank=True, verbose_name='Heure de fin')
    statut = models.CharField(
        max_length=32, choices=constants.STATUT_VISITE_CHOICES,
        default='en_cours', verbose_name='Statut',
    )
    motif = models.TextField(blank=True, verbose_name='Motif de consultation')
    deroulement = models.TextField(blank=True, verbose_name='Déroulement')
    conclusion = models.TextField(blank=True, verbose_name='Conclusion')
    decision = models.CharField(
        max_length=32, choices=constants.DECISION_VISITE_CHOICES,
        blank=True, verbose_name='Décision',
    )
    fichier = models.FileField(
        upload_to='consultations/visites/audio/%Y/%m/',
        blank=True, null=True,
        verbose_name='Enregistrement audio',
        help_text="Enregistrement audio de la consultation (optionnel).",
    )

    statut_validation = models.CharField(
        max_length=16,
        choices=[
            ('brouillon', 'Brouillon'),
            ('en_attente', 'En attente de validation'),
            ('valide', 'Validée'),
            ('rejetee', 'Rejetée'),
        ],
        default='brouillon',
        verbose_name='Statut de validation',
    )
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='visites_validees',
        verbose_name='Validée par',
    )
    date_validation = models.DateTimeField(
        null=True, blank=True, verbose_name='Date de validation',
    )
    motif_rejet = models.TextField(blank=True, verbose_name='Motif de rejet')

    # ---- Métadonnées ----
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='visites_creees',
        verbose_name='Créée par',
    )

    class Meta(BaseModel.Meta):
        # ... Meta existant + index supplémentaires ...
        indexes = [
            models.Index(fields=['patient', '-date']),
            models.Index(fields=['statut']),
            models.Index(fields=['type_visite']),
            models.Index(fields=['statut_validation']),   # NOUVEAU
            models.Index(fields=['service', '-date']),    # NOUVEAU
        ]

    # ---- Méthodes de workflow ----
    def valider(self, utilisateur):
        self.statut_validation = 'valide'
        self.valide_par = utilisateur
        self.date_validation = timezone.now()
        self.motif_rejet = ''
        self.save(update_fields=[
            'statut_validation', 'valide_par',
            'date_validation', 'motif_rejet', 'updated_at',
        ])

    def rejeter(self, utilisateur, motif):
        self.statut_validation = 'rejetee'
        self.valide_par = utilisateur
        self.date_validation = timezone.now()
        self.motif_rejet = motif or ''
        self.save(update_fields=[
            'statut_validation', 'valide_par',
            'date_validation', 'motif_rejet', 'updated_at',
        ])

    # ---- Propriétés utiles ----
    @property
    def est_validee(self):
        return self.statut_validation == 'valide'

    @property
    def duree_minutes(self):
        """Durée en minutes entre heure_debut et heure_fin."""
        if self.heure_debut and self.heure_fin:
            debut = (
                self.heure_debut.hour * 60 + self.heure_debut.minute
            )
            fin = (
                self.heure_fin.hour * 60 + self.heure_fin.minute
            )
            return max(fin - debut, 0)
        return None

    def __str__(self):
        return f"Visite {self.date:%Y-%m-%d} — {self.patient.numero_patient}"

    def clore(self, conclusion='', decision=''):
        """Clôture la visite : statut=terminee, heure_fin, conclusion, decision."""
        if self.statut == 'terminee':
            return
        self.statut = 'terminee'
        self.heure_fin = timezone.localtime().time()
        if conclusion:
            self.conclusion = conclusion
        if decision:
            self.decision = decision
        self.save(update_fields=[
            'statut', 'heure_fin', 'conclusion', 'decision', 'updated_at',
        ])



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
    temporalite = models.CharField(("Temparalité de la visite"), max_length=50, choices=constants.TEMPORALITE_VISITE_CHOICES)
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

    class Meta(BaseModel.Meta):
        verbose_name = 'Visite'
        verbose_name_plural = 'Visites'
        ordering = ['-date', '-heure_debut']
        indexes = [
            models.Index(fields=['patient', '-date']),
            models.Index(fields=['statut']),
            models.Index(fields=['type_visite']),
        ]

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



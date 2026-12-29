from django.db import models
from core.models import BaseModel
from admission.models import Admission
from . import constants as C
from django.utils import timezone

# ============================================================
# FICHE DE RÉHYDRATATION
# ============================================================

class FicheRehydratation(BaseModel):
    """
    Fiche principale de réhydratation.

    Elle contient les paramètres initiaux et finaux :
    - heure de début
    - poids initial
    - quantité de liquide
    - durée
    - signes cliniques initiaux
    - poids final
    - gain de poids calculé automatiquement
    """
    patient = models.OneToOneField(
        "patients.Patient", on_delete=models.CASCADE, related_name='fiche_rehydratation',
        verbose_name='Patient',
    )
    admission = models.ForeignKey(
        Admission,
        on_delete=models.CASCADE,
        related_name="fiches_rehydratation",
        verbose_name="Admission",
    )

    statut = models.CharField(
        max_length=20,
        choices=C.REHYDRATATION_STATUT_CHOICES,
        default="en_cours",
        verbose_name="Statut",
    )

    heure_debut = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name="Heure de début",
    )

    heure_fin = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Heure de fin",
    )

    poids_initial_kg = models.DecimalField(
        max_digits=5,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name="Poids initial (kg)",
    )

    poids_final_kg = models.DecimalField(
        max_digits=5,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name="Poids final (kg)",
    )

    quantite_liquide_ml = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Quantité de liquide (mL)",
    )

    duree_heure = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Durée (heure)",
        help_text="Si vide, la durée peut être calculée entre heure de début et heure de fin.",
    )

    notes = models.TextField(
        null=True,
        blank=True,
        verbose_name="Notes",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Fiche de réhydratation"
        verbose_name_plural = "Fiches de réhydratation"
        ordering = ["-heure_debut"]
        indexes = [
            models.Index(fields=["observation", "-heure_debut"]),
        ]

    def __str__(self):
        if self.heure_debut:
            return f"Réhydratation du {self.heure_debut.strftime('%d/%m/%Y %H:%M')} - {self.hospitalisation}"

        return f"Réhydratation - {self.hospitalisation}"

    @property
    def gain_poids_kg(self):
        if self.poids_initial_kg is None or self.poids_final_kg is None:
            return None

        return self.poids_final_kg - self.poids_initial_kg

    @property
    def gain_poids_display(self):
        gain = self.gain_poids_kg

        if gain is None:
            return ""

        text = format(gain, "f")

        if "." in text:
            text = text.rstrip("0").rstrip(".")

        return f"{text} kg"


    @property
    def duree_display(self):
        total_heure = self.duree_heure

        if total_heure is None:
            return "Durée non spécifiée"
        
        return f"{total_heure} h"


# ============================================================
# ÉVALUATION HORAIRE - RÉHYDRATATION
# ============================================================

class EvaluationHoraireRehydratation(BaseModel):
    """
    Évaluation horaire liée à une fiche de réhydratation.

    Les paramètres horaires incluent maintenant :
    - signes généraux
    - signes fonctionnels
    - état des yeux
    - état des muqueuses
    - pli cutané
    - urine
    - selles
    - vomissements
    - température
    - fréquence respiratoire
    - fréquence cardiaque

    Les poids, quantité de liquide et poids final restent
    dans la fiche principale de réhydratation.
    """

    fiche_rehydratation = models.ForeignKey(
        FicheRehydratation,
        on_delete=models.CASCADE,
        related_name="evaluations_horaires",
        verbose_name="Fiche de réhydratation",
    )

    heure_evaluation = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name="Heure d'évaluation",
    )

    # --------------------------------------------------------
    # SIGNES CLINIQUES HORAIRES
    # --------------------------------------------------------

    signes_generaux = models.TextField(
        blank=True, null=True,
        verbose_name="Signes généraux",
        help_text="Les signes de 3A 2S",
    ) # 

    signes_fonctionnels = models.TextField(
        blank=True, null=True,
        verbose_name="Signes fonctionnels",
        help_text="Signes : dyspnee, douleur, vomissements, diarrhee, oligurie, anurie, etc.",
    )

    etat_yeux = models.CharField(
        max_length=30,
        choices=C.ETAT_YEUX_CHOICES,
        null=True,
        blank=True,
        verbose_name="État des yeux",
    )

    etat_muqueuses = models.CharField(
        max_length=30,
        choices=C.ETAT_MUQUEUSES_CHOICES,
        null=True,
        blank=True,
        verbose_name="État des muqueuses",
    )

    pli_cutane = models.CharField(
        max_length=30,
        choices=C.PLI_CUTANE_REHYDRATATION_CHOICES,
        null=True,
        blank=True,
        verbose_name="Pli cutané",
    )

    # --------------------------------------------------------
    # ÉLIMINATION / PERTES
    # --------------------------------------------------------

    urine = models.CharField(
        max_length=10,
        choices=C.URINE_CHOICES,
        null=True,
        blank=True,
        verbose_name="Urine",
    )

    selles = models.CharField(
        max_length=30,
        choices=C.SELLES_REHYDRATATION_CHOICES,
        null=True,
        blank=True,
        verbose_name="Selles",
    )

    vomissements = models.CharField(
        max_length=30,
        choices=C.VOMISSEMENTS_REHYDRATATION_CHOICES,
        null=True,
        blank=True,
        verbose_name="Vomissements",
    )

    # --------------------------------------------------------
    # CONSTANTES
    # --------------------------------------------------------

    temperature_c = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        verbose_name="Température (°C)",
    )

    frequence_respiratoire = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Fréquence respiratoire (cpm)",
    )

    frequence_cardiaque = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Fréquence cardiaque (bpm)",
    )

    # --------------------------------------------------------
    # REMARQUE
    # --------------------------------------------------------

    remarque = models.TextField(
        null=True,
        blank=True,
        verbose_name="Remarque",
    )

    date_heure = models.DateTimeField(verbose_name="Date et heure", default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Évaluation horaire de réhydratation"
        verbose_name_plural = "Évaluations horaires de réhydratation"
        ordering = ["heure_evaluation"]
        indexes = [
            models.Index(fields=["fiche_rehydratation", "heure_evaluation"]),
        ]

    def __str__(self):
        return f"Évaluation horaire du {self.heure_evaluation.strftime('%d/%m/%Y %H:%M')}"



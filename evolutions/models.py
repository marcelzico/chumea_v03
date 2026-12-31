# evolutions/models.py
"""
Modèles M08 evolutions — miroir du bloc 2 « Évolution ».

Un EvolutionTemplate est créé PAR PATIENT (typiquement à l'admission en
hospitalisation). Il est copié depuis un GabaritTemplate ou créé vide.

Chaque jour, une EvolutionInstance est créée à partir de ce template
pour tracer le suivi quotidien.
"""

from django.conf import settings
from django.db import models

from core.models import BaseModel
from patients.models import Patient
from observations.abstracts import (
    AbstractAppareilInstance,
    AbstractAppareilTemplate,
    AbstractInstance,
    AbstractSigneCocherInstance,
    AbstractSigneCocherTemplate,
    AbstractSigneCompleterInstance,
    AbstractSigneCompleterTemplate,
    AbstractTemplate,
    AbstractTempsInstance,
    AbstractTempsTemplate,
)
from .constants import STATUT_VALIDATION_CHOICES


# ╔════════════════════════════════════════════════════════════╗
# ║  BLOC 2 — ÉVOLUTION (personnalisée patient)                ║
# ╚════════════════════════════════════════════════════════════╝

class EvolutionTemplate(AbstractTemplate):
    """Template d'évolution propre à un patient."""

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="evolution_templates",
        verbose_name="Patient",
    )
    hospitalisation = models.ForeignKey(
        "parcours.Hospitalisation",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="evolution_templates",
        verbose_name="Hospitalisation",
    )

    class Meta(AbstractTemplate.Meta):
        verbose_name = "Template d'évolution"
        verbose_name_plural = "Templates d'évolution"
        constraints = [
            models.UniqueConstraint(
                fields=["patient", "nom", "version"],
                name="unique_evolution_template_version",
            ),
        ]


class EvolutionAppareilTemplate(AbstractAppareilTemplate):
    template = models.ForeignKey(
        EvolutionTemplate,
        on_delete=models.CASCADE,
        related_name="appareils",
        verbose_name="Template",
    )

    class Meta(AbstractAppareilTemplate.Meta):
        verbose_name = "Appareil (template évolution)"
        verbose_name_plural = "Appareils (template évolution)"
        unique_together = [("template", "appareil")]


class EvolutionTempsTemplate(AbstractTempsTemplate):
    appareil_template = models.ForeignKey(
        EvolutionAppareilTemplate,
        on_delete=models.CASCADE,
        related_name="temps",
        verbose_name="Appareil",
    )

    class Meta(AbstractTempsTemplate.Meta):
        verbose_name = "Temps (template évolution)"
        verbose_name_plural = "Temps (template évolution)"
        unique_together = [("appareil_template", "nom")]


class EvolutionSigneCocherTemplate(AbstractSigneCocherTemplate):
    temps_template = models.ForeignKey(
        EvolutionTempsTemplate,
        on_delete=models.CASCADE,
        related_name="signes_cocher",
        verbose_name="Temps",
    )

    class Meta(AbstractSigneCocherTemplate.Meta):
        verbose_name = "Signe à cocher (template évolution)"
        verbose_name_plural = "Signes à cocher (template évolution)"


class EvolutionSigneCompleterTemplate(AbstractSigneCompleterTemplate):
    temps_template = models.ForeignKey(
        EvolutionTempsTemplate,
        on_delete=models.CASCADE,
        related_name="signes_completer",
        verbose_name="Temps",
    )

    class Meta(AbstractSigneCompleterTemplate.Meta):
        verbose_name = "Signe à compléter (template évolution)"
        verbose_name_plural = "Signes à compléter (template évolution)"


# ---------- Instances ----------

class EvolutionInstance(AbstractInstance):
    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="evolution_instances",
        verbose_name="Patient",
    )
    template = models.ForeignKey(
        EvolutionTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Template",
    )
    hospitalisation = models.ForeignKey(
        "parcours.Hospitalisation",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="evolution_instances",
        verbose_name="Hospitalisation",
    )
    visite = models.ForeignKey(
        "consultations.Visite",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="evolution_instances",
        verbose_name="Visite",
    )

    # ---- Workflow de validation ----
    statut_validation = models.CharField(
        max_length=16, choices=STATUT_VALIDATION_CHOICES,
        default='brouillon', verbose_name='Statut de validation',
    )
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='evolutions_validees',
        verbose_name='Validée par',
    )
    date_validation = models.DateTimeField(
        null=True, blank=True, verbose_name='Date de validation',
    )
    motif_rejet = models.TextField(blank=True, verbose_name='Motif de rejet')

    class Meta(AbstractInstance.Meta):
        verbose_name = "Évolution"
        verbose_name_plural = "Évolutions"
        indexes = AbstractInstance.Meta.indexes + [
            models.Index(fields=["hospitalisation"]),
            models.Index(fields=["statut_validation"]),
        ]

    @property
    def service(self):
        """Service effectif (via hospitalisation.admission.service)."""
        if self.hospitalisation_id and self.hospitalisation.admission_id:
            return self.hospitalisation.admission.service
        return None

    def valider(self, utilisateur):
        from django.utils import timezone
        self.statut_validation = 'valide'
        self.valide_par = utilisateur
        self.date_validation = timezone.now()
        self.motif_rejet = ''
        self.save(update_fields=[
            'statut_validation', 'valide_par',
            'date_validation', 'motif_rejet', 'updated_at',
        ])

    def rejeter(self, utilisateur, motif):
        from django.utils import timezone
        self.statut_validation = 'rejetee'
        self.valide_par = utilisateur
        self.date_validation = timezone.now()
        self.motif_rejet = motif or ''
        self.save(update_fields=[
            'statut_validation', 'valide_par',
            'date_validation', 'motif_rejet', 'updated_at',
        ])


class EvolutionAppareilInstance(AbstractAppareilInstance):
    instance = models.ForeignKey(
        EvolutionInstance,
        on_delete=models.CASCADE,
        related_name="appareils",
        verbose_name="Instance",
    )
    appareil_template = models.ForeignKey(
        EvolutionAppareilTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Appareil (template)",
    )

    class Meta(AbstractAppareilInstance.Meta):
        verbose_name = "Appareil (instance évolution)"
        verbose_name_plural = "Appareils (instance évolution)"


class EvolutionTempsInstance(AbstractTempsInstance):
    appareil_instance = models.ForeignKey(
        EvolutionAppareilInstance,
        on_delete=models.CASCADE,
        related_name="temps",
        verbose_name="Appareil (instance)",
    )
    temps_template = models.ForeignKey(
        EvolutionTempsTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Temps (template)",
    )

    class Meta(AbstractTempsInstance.Meta):
        verbose_name = "Temps (instance évolution)"
        verbose_name_plural = "Temps (instance évolution)"


class EvolutionSigneCocherInstance(AbstractSigneCocherInstance):
    temps_instance = models.ForeignKey(
        EvolutionTempsInstance,
        on_delete=models.CASCADE,
        related_name="signes_cocher",
        verbose_name="Temps (instance)",
    )
    signe_template = models.ForeignKey(
        EvolutionSigneCocherTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Signe (template)",
    )

    class Meta(AbstractSigneCocherInstance.Meta):
        verbose_name = "Signe à cocher (instance évolution)"
        verbose_name_plural = "Signes à cocher (instance évolution)"


class EvolutionSigneCompleterInstance(AbstractSigneCompleterInstance):
    temps_instance = models.ForeignKey(
        EvolutionTempsInstance,
        on_delete=models.CASCADE,
        related_name="signes_completer",
        verbose_name="Temps (instance)",
    )
    signe_template = models.ForeignKey(
        EvolutionSigneCompleterTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Signe (template)",
    )

    class Meta(AbstractSigneCompleterInstance.Meta):
        verbose_name = "Signe à compléter (instance évolution)"
        verbose_name_plural = "Signes à compléter (instance évolution)"




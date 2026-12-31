# observations/models.py
"""
Modèles M08 observations — version fusionnée.

Trois blocs :
1. Observation initiale (par service) — ObservationTemplate/Instance
2. Évolution (par patient, hospitalisation) — EvolutionTemplate/Instance
   ⚠️ Déplacés dans l'app `evolutions/` (voir §4)
3. Gabarits (bibliothèque) — Gabarit*

⚠️ CORRECTIONS par rapport à la version d'origine :
- `admission` référence `parcours.Admission` (pas `admission.Admission`)
- `TYPE_OBSERVATION_CHOICES` importé
- Workflow de validation ajouté sur ObservationInstance
- Propriété `service` sur ObservationInstance (via template)
"""

from django.conf import settings
from django.db import models

from core.models import BaseModel
from patients.models import Patient
from etablissements.models import Service
from .abstracts import (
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
from .constants import (
    APPAREIL_CHOICES,
    CATEGORIE_CHOICES,
    TEMPS_CHOICES,
    TYPE_OBSERVATION_CHOICES,
    TYPE_VALEUR_CHOICES,
)


# ╔════════════════════════════════════════════════════════════╗
# ║  BLOC 1 — OBSERVATION INITIALE (standard du service)       ║
# ╚════════════════════════════════════════════════════════════╝

class ObservationTemplate(AbstractTemplate):
    """Template standard d'un service — partagé par tous ses patients."""

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        related_name="observation_templates",
        verbose_name="Service",
    )
    categorie = models.CharField(
        max_length=50, choices=CATEGORIE_CHOICES, default="general",
        verbose_name="Catégorie",
    )

    class Meta(AbstractTemplate.Meta):
        verbose_name = "Template d'observation"
        verbose_name_plural = "Templates d'observation"
        constraints = [
            models.UniqueConstraint(
                fields=["service", "nom", "version"],
                name="unique_observation_template_version",
            ),
        ]


class ObservationAppareilTemplate(AbstractAppareilTemplate):
    template = models.ForeignKey(
        ObservationTemplate,
        on_delete=models.CASCADE,
        related_name="appareils",
        verbose_name="Template",
    )

    class Meta(AbstractAppareilTemplate.Meta):
        verbose_name = "Appareil (template observation)"
        verbose_name_plural = "Appareils (template observation)"
        unique_together = [("template", "appareil")]


class ObservationTempsTemplate(AbstractTempsTemplate):
    appareil_template = models.ForeignKey(
        ObservationAppareilTemplate,
        on_delete=models.CASCADE,
        related_name="temps",
        verbose_name="Appareil",
    )

    class Meta(AbstractTempsTemplate.Meta):
        verbose_name = "Temps (template observation)"
        verbose_name_plural = "Temps (template observation)"
        unique_together = [("appareil_template", "nom")]


class ObservationSigneCocherTemplate(AbstractSigneCocherTemplate):
    temps_template = models.ForeignKey(
        ObservationTempsTemplate,
        on_delete=models.CASCADE,
        related_name="signes_cocher",
        verbose_name="Temps",
    )

    class Meta(AbstractSigneCocherTemplate.Meta):
        verbose_name = "Signe à cocher (template observation)"
        verbose_name_plural = "Signes à cocher (template observation)"


class ObservationSigneCompleterTemplate(AbstractSigneCompleterTemplate):
    temps_template = models.ForeignKey(
        ObservationTempsTemplate,
        on_delete=models.CASCADE,
        related_name="signes_completer",
        verbose_name="Temps",
    )

    class Meta(AbstractSigneCompleterTemplate.Meta):
        verbose_name = "Signe à compléter (template observation)"
        verbose_name_plural = "Signes à compléter (template observation)"


# ---------- Instances ----------

class ObservationInstance(AbstractInstance):
    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="observation_instances",
        verbose_name="Patient",
    )
    template = models.ForeignKey(
        ObservationTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Template",
    )
    visite = models.ForeignKey(
        "consultations.Visite",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="observation_initiale",
        verbose_name="Visite",
    )
    admission = models.ForeignKey(
        "parcours.Admission",     # ⚠️ CORRIGÉ
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="observations",
        verbose_name="Admission",
    )
    type_observation = models.CharField(
        max_length=50, choices=TYPE_OBSERVATION_CHOICES,
        default="consultation",
        verbose_name="Type d'observation",
    )

    # ---- Workflow de validation ----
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
        null=True, blank=True, related_name='observations_validees',
        verbose_name='Validée par',
    )
    date_validation = models.DateTimeField(
        null=True, blank=True, verbose_name='Date de validation',
    )
    motif_rejet = models.TextField(blank=True, verbose_name='Motif de rejet')

    class Meta(AbstractInstance.Meta):
        verbose_name = "Observation initiale"
        verbose_name_plural = "Observations initiales"
        indexes = AbstractInstance.Meta.indexes + [
            models.Index(fields=["admission"]),
            models.Index(fields=["statut_validation"]),
        ]

    @property
    def service(self):
        """Service effectif (via le template)."""
        return self.template.service if self.template_id else None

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


class ObservationAppareilInstance(AbstractAppareilInstance):
    instance = models.ForeignKey(
        ObservationInstance,
        on_delete=models.CASCADE,
        related_name="appareils",
        verbose_name="Instance",
    )
    appareil_template = models.ForeignKey(
        ObservationAppareilTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Appareil (template)",
    )

    class Meta(AbstractAppareilInstance.Meta):
        verbose_name = "Appareil (instance observation)"
        verbose_name_plural = "Appareils (instance observation)"

    def __str__(self):
        return f"{self.appareil_template.get_appareil_display()} — {self.instance}"


class ObservationTempsInstance(AbstractTempsInstance):
    appareil_instance = models.ForeignKey(
        ObservationAppareilInstance,
        on_delete=models.CASCADE,
        related_name="temps",
        verbose_name="Appareil (instance)",
    )
    temps_template = models.ForeignKey(
        ObservationTempsTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Temps (template)",
    )

    class Meta(AbstractTempsInstance.Meta):
        verbose_name = "Temps (instance observation)"
        verbose_name_plural = "Temps (instance observation)"

    def __str__(self):
        return f"{self.temps_template.get_nom_display()} — {self.appareil_instance}"


class ObservationSigneCocherInstance(AbstractSigneCocherInstance):
    temps_instance = models.ForeignKey(
        ObservationTempsInstance,
        on_delete=models.CASCADE,
        related_name="signes_cocher",
        verbose_name="Temps (instance)",
    )
    signe_template = models.ForeignKey(
        ObservationSigneCocherTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Signe (template)",
    )

    class Meta(AbstractSigneCocherInstance.Meta):
        verbose_name = "Signe à cocher (instance observation)"
        verbose_name_plural = "Signes à cocher (instance observation)"

    def __str__(self):
        return f"{self.signe_template.nom} : {self.get_present_display()}"


class ObservationSigneCompleterInstance(AbstractSigneCompleterInstance):
    temps_instance = models.ForeignKey(
        ObservationTempsInstance,
        on_delete=models.CASCADE,
        related_name="signes_completer",
        verbose_name="Temps (instance)",
    )
    signe_template = models.ForeignKey(
        ObservationSigneCompleterTemplate,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="Signe (template)",
    )

    class Meta(AbstractSigneCompleterInstance.Meta):
        verbose_name = "Signe à compléter (instance observation)"
        verbose_name_plural = "Signes à compléter (instance observation)"

    def __str__(self):
        return f"{self.signe_template.nom} : {self.valeur_affichee}"


# ╔════════════════════════════════════════════════════════════╗
# ║  BLOC 3 — GABARITS (bibliothèque réutilisable)             ║
# ╚════════════════════════════════════════════════════════════╝

class GabaritTemplate(BaseModel):
    """Template 'gabarit' sans service ni patient — modèle réutilisable."""

    nom = models.CharField(max_length=200, verbose_name="Nom")
    description = models.TextField(blank=True, verbose_name="Description")
    categorie = models.CharField(
        max_length=50, choices=CATEGORIE_CHOICES, default="general",
        verbose_name="Catégorie",
    )
    est_actif = models.BooleanField(default=True, verbose_name="Actif")
    est_par_defaut = models.BooleanField(default=False, verbose_name="Par défaut")

    class Meta(BaseModel.Meta):
        ordering = ["categorie", "nom"]
        verbose_name = "Gabarit"
        verbose_name_plural = "Gabarits"

    def __str__(self):
        return f"[{self.get_categorie_display()}] {self.nom}"


class GabaritAppareil(BaseModel):
    gabarit = models.ForeignKey(
        GabaritTemplate,
        on_delete=models.CASCADE,
        related_name="appareils",
        verbose_name="Gabarit",
    )
    appareil = models.CharField(
        max_length=50, choices=APPAREIL_CHOICES, verbose_name="Appareil",
    )
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")
    description = models.TextField(blank=True, verbose_name="Description")

    class Meta:
        ordering = ["ordre"]
        verbose_name = "Appareil (gabarit)"
        verbose_name_plural = "Appareils (gabarit)"
        unique_together = [("gabarit", "appareil")]

    def __str__(self):
        return f"{self.get_appareil_display()} — {self.gabarit}"


class GabaritTemps(BaseModel):
    appareil = models.ForeignKey(
        GabaritAppareil,
        on_delete=models.CASCADE,
        related_name="temps",
        verbose_name="Appareil",
    )
    nom = models.CharField(
        max_length=50, choices=TEMPS_CHOICES, verbose_name="Temps",
    )
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")
    description = models.TextField(blank=True, verbose_name="Description")

    class Meta:
        ordering = ["ordre"]
        verbose_name = "Temps (gabarit)"
        verbose_name_plural = "Temps (gabarit)"
        unique_together = [("appareil", "nom")]

    def __str__(self):
        return f"{self.get_nom_display()} — {self.appareil}"


class GabaritSigneCocher(BaseModel):
    temps = models.ForeignKey(
        GabaritTemps,
        on_delete=models.CASCADE,
        related_name="signes_cocher",
        verbose_name="Temps",
    )
    nom = models.CharField(max_length=200, verbose_name="Nom")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")
    description = models.TextField(blank=True, verbose_name="Description")

    class Meta:
        ordering = ["ordre"]
        verbose_name = "Signe à cocher (gabarit)"
        verbose_name_plural = "Signes à cocher (gabarit)"

    def __str__(self):
        return f"{self.nom} — {self.temps}"


class GabaritSigneCompleter(BaseModel):
    temps = models.ForeignKey(
        GabaritTemps,
        on_delete=models.CASCADE,
        related_name="signes_completer",
        verbose_name="Temps",
    )
    nom = models.CharField(max_length=200, verbose_name="Nom")
    type_valeur = models.CharField(
        max_length=20, choices=TYPE_VALEUR_CHOICES, default="texte",
        verbose_name="Type de valeur",
    )
    options = models.JSONField(default=list, blank=True, verbose_name="Options")
    unite = models.CharField(max_length=30, blank=True, verbose_name="Unité")
    valeur_min = models.FloatField(null=True, blank=True, verbose_name="Valeur min")
    valeur_max = models.FloatField(null=True, blank=True, verbose_name="Valeur max")
    ordre = models.PositiveIntegerField(default=0, verbose_name="Ordre")
    description = models.TextField(blank=True, verbose_name="Description")

    class Meta:
        ordering = ["ordre"]
        verbose_name = "Signe à compléter (gabarit)"
        verbose_name_plural = "Signes à compléter (gabarit)"

    def __str__(self):
        return f"{self.nom} ({self.get_type_valeur_display()}) — {self.temps}"




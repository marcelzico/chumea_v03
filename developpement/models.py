"""
Modèles de l'app developpement.

Structure :
- DeveloppementPsychomoteur (parent, FK Patient, historique)
    ├── DeveloppementLangage      (OneToOne)
    ├── DeveloppementMotricite    (OneToOne)
    ├── DeveloppementPrehension   (OneToOne)
    └── DeveloppementRelationnel  (OneToOne)
- DeveloppementStaturoPonderal  (FK Patient, historique + Z-scores LMS OMS)
- TannerGarcon (parent, FK Patient, historique)
    ├── TannerGarconPoilsPubiens  (OneToOne)
    └── TannerGarconGenital       (OneToOne)
- TannerFille (parent, FK Patient, historique)
    ├── TannerFillePoilsPubiens   (OneToOne)
    ├── TannerFilleSeins          (OneToOne)
    └── TannerFilleMenarche       (OneToOne)
"""
import csv
import math
from django.db import models
from django.utils import timezone

from core.models import BaseModel
from patients.models import Patient
from .constants import CONCLUSION_DPM_CHOICES, MENARCHE_CHOICES


# ===========================================================================
# DPM — parent
# ===========================================================================
class DeveloppementPsychomoteur(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='developpements',
        verbose_name='Patient',
    )
    date_evaluation = models.DateField(verbose_name="Date d'évaluation")
    conclusion = models.CharField(
        max_length=32, choices=CONCLUSION_DPM_CHOICES, blank=True,
        verbose_name='Conclusion',
    )
    observations = models.TextField(blank=True, verbose_name='Observations')
    cree_par = models.ForeignKey(
        'utilisateur.Utilisateur', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name='Créé par'
    )
    cree_le = models.DateTimeField(("Créé le"), default=timezone.now())
    
    class Meta(BaseModel.Meta):
        verbose_name = 'Développement psychomoteur'
        verbose_name_plural = 'Développements psychomoteurs'
        ordering = ['-date_evaluation', '-created_at']
        indexes = [models.Index(fields=['patient', '-date_evaluation'])]

    def __str__(self):
        return f"DPM — {self.patient.numero_patient} ({self.date_evaluation})"


# ===========================================================================
# DPM — 4 sous-domaines (OneToOne vers DPM parent, JSONField reponses)
# ===========================================================================
class _SousDomaineDPM(BaseModel):
    """Base abstraite pour les 4 sous-domaines DPM."""
    reponses = models.JSONField(
        default=dict, blank=True,
        verbose_name='Réponses',
        help_text="Dict {tranche_age: [codes des items cochés]}.",
    )

    class Meta(BaseModel.Meta):
        abstract = True
        ordering = ['-created_at']


class DeveloppementLangage(_SousDomaineDPM):
    dpm = models.OneToOneField(
        DeveloppementPsychomoteur, on_delete=models.CASCADE,
        related_name='langage', verbose_name='DPM',
    )

    class Meta(_SousDomaineDPM.Meta):
        verbose_name = 'Développement — Langage'
        verbose_name_plural = 'Développements — Langage'

    def __str__(self):
        return f"Langage — {self.dpm}"


class DeveloppementMotricite(_SousDomaineDPM):
    dpm = models.OneToOneField(
        DeveloppementPsychomoteur, on_delete=models.CASCADE,
        related_name='motricite', verbose_name='DPM',
    )

    class Meta(_SousDomaineDPM.Meta):
        verbose_name = 'Développement — Motricité'
        verbose_name_plural = 'Développements — Motricité'

    def __str__(self):
        return f"Motricité — {self.dpm}"


class DeveloppementPrehension(_SousDomaineDPM):
    dpm = models.OneToOneField(
        DeveloppementPsychomoteur, on_delete=models.CASCADE,
        related_name='prehension', verbose_name='DPM',
    )

    class Meta(_SousDomaineDPM.Meta):
        verbose_name = 'Développement — Préhension'
        verbose_name_plural = 'Développements — Préhension'

    def __str__(self):
        return f"Préhension — {self.dpm}"


class DeveloppementRelationnel(_SousDomaineDPM):
    dpm = models.OneToOneField(
        DeveloppementPsychomoteur, on_delete=models.CASCADE,
        related_name='relationnel', verbose_name='DPM',
    )

    class Meta(_SousDomaineDPM.Meta):
        verbose_name = 'Développement — Relationnel'
        verbose_name_plural = 'Développements — Relationnel'

    def __str__(self):
        return f"Relationnel — {self.dpm}"


# ===========================================================================
# Tanner Garçon — parent + 2 sous-domaines
# ===========================================================================
class TannerGarcon(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='tanner_garcon',
        verbose_name='Patient',
    )
    date_evaluation = models.DateField(verbose_name="Date d'évaluation")
    observations = models.TextField(blank=True, verbose_name='Observations')
    cree_par = models.ForeignKey(
        'utilisateur.Utilisateur', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name='Créé par'
    )
    
    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner — Garçon'
        verbose_name_plural = 'Tanner — Garçons'
        ordering = ['-date_evaluation', '-created_at']
        indexes = [models.Index(fields=['patient', '-date_evaluation'])]

    def __str__(self):
        return f"Tanner garçon — {self.patient.numero_patient} ({self.date_evaluation})"


class TannerGarconPoilsPubiens(BaseModel):
    tanner = models.OneToOneField(
        TannerGarcon, on_delete=models.CASCADE,
        related_name='poils_pubiens', verbose_name='Tanner garçon',
    )
    reponses = models.JSONField(
        default=dict, blank=True,
        help_text="Dict {stade: [codes des critères cochés]}.",
    )

    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner garçon — Poils pubiens'
        verbose_name_plural = 'Tanner garçon — Poils pubiens'

    def __str__(self):
        return f"Poils pubiens — {self.tanner}"


class TannerGarconGenital(BaseModel):
    tanner = models.OneToOneField(
        TannerGarcon, on_delete=models.CASCADE,
        related_name='genital', verbose_name='Tanner garçon',
    )
    reponses = models.JSONField(default=dict, blank=True)

    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner garçon — Génital'
        verbose_name_plural = 'Tanner garçon — Génital'

    def __str__(self):
        return f"Génital — {self.tanner}"


# ===========================================================================
# Tanner Fille — parent + 3 sous-domaines
# ===========================================================================
class TannerFille(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='tanner_fille',
        verbose_name='Patient',
    )
    date_evaluation = models.DateField(verbose_name="Date d'évaluation")
    observations = models.TextField(blank=True, verbose_name='Observations')
    cree_par = models.ForeignKey(
        'utilisateur.Utilisateur', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name='Créé par'
    )
    
    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner — Fille'
        verbose_name_plural = 'Tanner — Filles'
        ordering = ['-date_evaluation', '-created_at']
        indexes = [models.Index(fields=['patient', '-date_evaluation'])]

    def __str__(self):
        return f"Tanner fille — {self.patient.numero_patient} ({self.date_evaluation})"


class TannerFillePoilsPubiens(BaseModel):
    tanner = models.OneToOneField(
        TannerFille, on_delete=models.CASCADE,
        related_name='poils_pubiens', verbose_name='Tanner fille',
    )
    reponses = models.JSONField(default=dict, blank=True)

    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner fille — Poils pubiens'
        verbose_name_plural = 'Tanner fille — Poils pubiens'

    def __str__(self):
        return f"Poils pubiens — {self.tanner}"


class TannerFilleSeins(BaseModel):
    tanner = models.OneToOneField(
        TannerFille, on_delete=models.CASCADE,
        related_name='seins', verbose_name='Tanner fille',
    )
    reponses = models.JSONField(default=dict, blank=True)

    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner fille — Seins'
        verbose_name_plural = 'Tanner fille — Seins'

    def __str__(self):
        return f"Seins — {self.tanner}"


class TannerFilleMenarche(BaseModel):
    tanner = models.OneToOneField(
        TannerFille, on_delete=models.CASCADE,
        related_name='menarche', verbose_name='Tanner fille',
    )
    menarche = models.CharField(
        max_length=8, choices=MENARCHE_CHOICES, default='non',
        verbose_name='Ménarche',
    )
    date_menarche = models.DateField(null=True, blank=True, verbose_name='Date de la ménarche')
    observations = models.TextField(blank=True, verbose_name='Observations')

    class Meta(BaseModel.Meta):
        verbose_name = 'Tanner fille — Ménarche'
        verbose_name_plural = 'Tanner fille — Ménarche'

    def __str__(self):
        return f"Ménarche — {self.tanner}"



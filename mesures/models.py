from django.db import models
from core.models import BaseModel
from patients.models import Patient
from pathlib import Path
import csv
import math
import constants 
from django.utils import timezone


class ParametreVital(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='parametres_vitaux',
        verbose_name='Patient',
    )
    visite = models.ForeignKey(
        'consultations.Visite', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescriptions_traitement',
        verbose_name='Visite (optionnelle)',
    )
    episode_atu = models.ForeignKey(
        'admission.EpisodeATU', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescriptions_traitement',
        verbose_name='Épisode ATU (optionnel)',
    )
    admission = models.ForeignKey(
        'admission.Admission', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescriptions_traitement',
        verbose_name='Admission (optionnelle)',
    )
    tye_mesure = models.CharField(("Type de mesure"), max_length=50, choices=constants.TYPE_MESURE_PARAMETRE_VITAL_CHOICES)
    fr = models.IntegerField(("Fréquence respiratoire (cpm)"), blank=True, null=True)
    fc = models.IntegerField(("Fréquence cardiaque (bpm)"), blank=True, null=True)
    pas = models.IntegerField(("Pression artérielle systolique (mmHg)"), blank=True, null=True)
    pad = models.IntegerField(("Pression artérielle diastolique (mmHg)"), blank=True, null=True)
    temp = models.IntegerField(("Température (°C)"), blank=True, null=True)
    glycemie = models.IntegerField(("Glycémie capillaire (g/dL)"), blank=True, null=True, help_text="Il faut convertir l'unité si vous utiliser un glycomètre dont l'unité est en mmol/L")
    note = models.TextField(blank=True, null=True)
    date_heure = models.DateTimeField(("Date et heure de prise"), default=timezone.now())
    cree_par = models.ForeignKey(
        'utilisateur.Utilisateur', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name='Créé par'
    )
        
    def __str__(self):
        return f"{self.patient} - {self.type_mesure} - {self.date_heure}"
    
    class Meta:
        verbose_name = "Paramètre vital"
        verbose_name_plural = "Paramètres vitaux"


class Anthropometrique(BaseModel):
    patient = models.ForeignKey(
        Patient, on_delete=models.CASCADE, related_name='mesures_croissance',
        verbose_name='Patient',
    )
    visite = models.ForeignKey(
        'consultations.Visite', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescriptions_traitement',
        verbose_name='Visite (optionnelle)',
    )
    episode_atu = models.ForeignKey(
        'admission.EpisodeATU', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescriptions_traitement',
        verbose_name='Épisode ATU (optionnel)',
    )
    admission = models.ForeignKey(
        'admission.Admission', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescriptions_traitement',
        verbose_name='Admission (optionnelle)',
    )
    tye_mesure = models.CharField(("Type de mesure"), max_length=50, choices=constants.TYPE_MESURE_ANTHROPOMETRIQUE_CHOICES)
    
    date_heure = models.DateTimeField(verbose_name='Date de mesure', default=timezone.now())

    perimetre_cranien = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name='Périmètre crânien (cm)',
    )
    perimetre_thoracique = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name='Périmètre thoracique (cm)',
    )
    perimetre_brachial = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name='Périmètre brachial (mm)',
    )
    taille = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name='Taille (cm)',
    )
    poids = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name='Poids (kg)',
    )

    # Z-scores (calculés via calculer_z_scores(), null si CSV LMS absents)
    z_poids_age = models.FloatField(null=True, blank=True, verbose_name='Z-score poids/âge')
    z_taille_age = models.FloatField(null=True, blank=True, verbose_name='Z-score taille/âge')
    z_bmi_age = models.FloatField(null=True, blank=True, verbose_name='Z-score BMI/âge')
    z_poids_taille = models.FloatField(null=True, blank=True, verbose_name='Z-score poids/taille')
    imc = models.FloatField(null=True, blank=True, verbose_name='IMC')

    note = models.TextField(blank=True, verbose_name='Notes')
    cree_par = models.ForeignKey(
        'utilisateur.Utilisateur', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name='Créé par'
    )
    
    class Meta(BaseModel.Meta):
        verbose_name = 'Anthropométrique'
        verbose_name_plural = 'Anthropométriques'
        ordering = ['-date_mesure', '-created_at']
        indexes = [models.Index(fields=['patient', '-date_mesure'])]

    def __str__(self):
        return f"Anthropométrie — {self.patient.numero_patient} ({self.date_mesure})"

    def _age_mois(self):
        """Âge en mois à la date de mesure."""
        d = self.date_mesure
        naiss = self.patient.date_naissance
        return (d.year - naiss.year) * 12 + (d.month - naiss.month) - (1 if d.day < naiss.day else 0)

    def _calculer_imc(self):
        if self.taille and self.poids and float(self.taille) > 0:
            t_m = float(self.taille) / 100
            return round(float(self.poids) / (t_m ** 2), 2)
        return None

    def calculer_z_scores(self):
        """
        Calcule les Z-scores via la méthode LMS OMS.
        Lit les CSV dans developpement/data/oms/ si présents.
        Ne lève pas d'erreur si les fichiers sont absents (Z-scores restent None).
        """
        self.imc = self._calculer_imc()
        age_mois = self._age_mois()
        sexe = 'boys' if self.patient.genre == 'M' else 'girls'

        base = Path(__file__).resolve().parent / 'data' / 'oms'

        def lire_lms(fichier, age_mois):
            path = base / fichier
            if not path.exists():
                return None
            try:
                with open(path, newline='', encoding='utf-8') as f:
                    for row in csv.DictReader(f):
                        # tolérance sur le nom de la colonne d'âge
                        for key in ('Age', 'Month', 'AgeMonths', 'age', 'month'):
                            if key in row and row[key] and int(float(row[key])) == age_mois:
                                return (float(row['L']), float(row['M']), float(row['S']))
            except (ValueError, KeyError):
                return None
            return None

        def z_score(valeur, lms):
            if valeur is None or lms is None:
                return None
            L, M, S = lms
            try:
                v = float(valeur)
                if L == 0:
                    return round(math.log(v / M) / S, 2)
                return round(((v / M) ** L - 1) / (L * S), 2)
            except (ValueError, ZeroDivisionError):
                return None

        # Poids / âge
        lms = lire_lms(f'wfa_{sexe}_0_5.csv', age_mois)
        self.z_poids_age = z_score(self.poids, lms)

        # Taille / âge
        lms = lire_lms(f'hfa_{sexe}_0_5.csv', age_mois)
        self.z_taille_age = z_score(self.taille, lms)

        # BMI / âge
        lms = lire_lms(f'bfa_{sexe}_0_5.csv', age_mois)
        self.z_bmi_age = z_score(self.imc, lms)

        # Poids / taille (basé sur la taille, pas l'âge)
        path = base / f'wfh_{sexe}_0_5.csv'
        if path.exists() and self.taille and self.poids:
            try:
                with open(path, newline='', encoding='utf-8') as f:
                    for row in csv.DictReader(f):
                        for key in ('Length', 'Height', 'length', 'height'):
                            if key in row and row[key] and abs(float(row[key]) - float(self.taille)) < 0.5:
                                self.z_poids_taille = z_score(self.poids, (float(row['L']), float(row['M']), float(row['S'])))
                                break
            except (ValueError, KeyError):
                pass

    def save(self, *args, **kwargs):
        self.calculer_z_scores()
        super().save(*args, **kwargs)


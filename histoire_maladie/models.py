from django.db import models
from core.models import BaseModel
from . import constants as C
from patients.models import Patient
from django.utils import timezone


class HistoireMaladie(BaseModel):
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
    notes = models.TextField(
        blank=True, null=True, 
        verbose_name="Notes", 
        help_text="Ajouter ici tous les remarques que vous voyer lors de l'interrogatoire."
    )
    date_heure = models.DateTimeField(("Date et heure"), default=timezone.now())
    fichier_audio = models.FileField(blank=True, null=True)
    cree_par = models.ForeignKey(
        'utilisateur.Utilisateur', 
        on_delete=models.SET_NULL, 
        null=True, blank=True
    )
    
    def __str__(self):
        return f"{self.patient} - {self.date_heure}"
    

class EpisodeHistoireMaladie(models.Model):
    hdm = models.ForeignKey(
        HistoireMaladie,
        on_delete=models.CASCADE,
        related_name="episode",
        verbose_name="Histoire de la maladie",
    )

    ordre = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Ordre",
    )
    date_debut = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de début",
        help_text="Si la date est précise, utilise ce champ."
    )
    date_debut_approximative = models.CharField(
        max_length=200,
        null=True, blank=True,
        verbose_name="Date de début approximative",
        help_text="Si la date de début n'est pas précice, utilise ce champ pour écrire librement."
    )
    signes = models.TextField(
        null=True,
        blank=True,
        verbose_name="Signes",
    )
    contexte = models.TextField(
        null=True,
        blank=True,
        verbose_name="Contexte",
    )
    signes_associes = models.TextField(
        null=True,
        blank=True,
        verbose_name="Signes associés",
    )
    traitement_recu = models.TextField(
        null=True,
        blank=True,
        verbose_name="Traitement reçu",
    )
    evolution = models.CharField(
        max_length=20,
        choices=C.EVOLUTION_EPISODE_CHOICES,
        null=True,
        blank=True,
        verbose_name="Évolution",
    )
    
    class Meta:
        verbose_name = "Épisode de l'histoire de la maladie"
        verbose_name_plural = "Épisodes de l'histoire de la maladie"
        ordering = ["ordre", "date_debut"]

    def __str__(self):
        return f"Épisode {self.ordre} de {self.hdm}"


from django.db import models
from admission.models import Admission
from core.models import BaseModel
from patients.models import Patient
from django.utils import timezone
import constants 


class VisiteQuotidienne(BaseModel):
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
    date_heure = models.DateTimeField(("Date et heure"), default=timezone.now())
    type_visite = models.CharField(("Type de visite"), max_length=50, choices=constants.TYPE_VISITE_CHOICES)
    temps_visite = models.CharField(("Temps de visite"), max_length=50, choices=constants.TEMPS_VISITE_CHOICES)
    lieu_visite = models.CharField(("Lieu de visite"), max_length=50, choices=constants.LIEU_VISITE_CHOICES)
    observations = models.TextField(blank=True, null=True, verbose_name="Observations")
    decisions = models.TextField(blank=True, null=True, verbose_name="Décisions")
    fichier = models.FileField(blank=True, null=True,) # pour le fichier l'enregistrement audio si necessaire
    
    
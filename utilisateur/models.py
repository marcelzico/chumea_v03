from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from core.models import BaseModel
from .constants import PROFIL_CHOICES, SPECIALITE_CHOICES
from .managers import UtilisateurManager
from etablissements.models import Service


class Utilisateur(AbstractBaseUser, PermissionsMixin, BaseModel):
    """Utilisateur custom du socle CHUMEA. Email = identifiant."""

    email = models.EmailField(unique=True, verbose_name='Email')
    nom = models.CharField(max_length=128, verbose_name='Nom')
    prenom = models.CharField(max_length=128, verbose_name='Prénom')
    telephone = models.CharField(max_length=32, blank=True, verbose_name='Téléphone')
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    is_staff = models.BooleanField(default=False, verbose_name='Accès admin')
    date_joined = models.DateTimeField(default=timezone.now, verbose_name="Date d'inscription")

    objects = UtilisateurManager()
    all_objects = models.Manager()  # inclut les soft-deleted

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nom', 'prenom']

    class Meta(BaseModel.Meta):
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'

    def __str__(self):
        return f"{self.prenom} {self.nom} <{self.email}>"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}".strip()

    def get_full_name(self):
        return self.nom_complet

    def get_short_name(self):
        return self.prenom



class Profil(BaseModel):
    utilisateur = models.ForeignKey(Utilisateur, on_delete=models.CASCADE)
    profil = models.CharField(("Profil"), max_length=100, choices=PROFIL_CHOICES)
    specialite = models.CharField(("Spécialité"), max_length=100, choices=SPECIALITE_CHOICES, null=True, blank=True)
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    identifiant_service = models.CharField(("Identifiant dans le service/hôpital"), max_length=50)
    identifiant_national = models.CharField(("Identifiant unique national"), max_length=50, help_text="ONM pour le médecin")
    photo = models.ImageField(("Photo de profil"),blank=True, null=True)
    piece_identite_face = models.ImageField(blank=True, null=True, help_text="Photo de piece d'identité valide : CIN, passeport, carte d'étudiant, ... Partie face")
    piece_identite_dos = models.ImageField(blank=True, null=True, help_text="Photo de piece d'identité valide : CIN, passeport, carte d'étudiant, ... Partie dos")
    biographie = models.TextField(blank=True, null=True)
    date_debut = models.DateField(blank=True, null=True)
    date_fin = models.DateField(blank=True, null=True)
    actif = models.BooleanField(default=True)

    class Meta(BaseModel.Meta):
        verbose_name = 'Profil'
        verbose_name_plural = 'Profils'

    def __str__(self):
        return f"{self.utilisateur} - {self.profil} - {self.identifiant_service}"
    
    # ajouter une méthode pour mettre le champ actif en False si on depasse la date_fin 
    # pour retire tout accès de l'utilisateur à connecter avec l'autorisation plus tard


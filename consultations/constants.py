"""
Constantes du module M12 consultations.

Convention socle : partagées par modèles, formulaires, vues, serializers.
Ne pas dupliquer.
"""

# ---------------------------------------------------------------------------
# Visite
# ---------------------------------------------------------------------------
STATUT_VISITE_CHOICES = [
    ('en_cours', 'En cours'),
    ('terminee', 'Terminée'),
    ('annulee', 'Annulée'),
]

TEMPORALITE_VISITE_CHOICES = [
    ("urgente", "Urgente"),
    ("rendez_vous", "Sur rendez-vous"),
    ("non_rendez_vous", "Pas de rendez-vous"),
]

TYPE_VISITE_CHOICES = [
    ('consultation_externe', 'Consultation externe'),
    ('urgence', 'Urgence'),
    ('controle', 'Contrôle / Suivi'),
    ('autre', 'Autre'),
]

DECISION_VISITE_CHOICES = [
    ('retour_domicile', 'Retour à domicile'),
    ('admission', 'Admission'),
    ('transfert', 'Transfert'),
    ('consultation_specialisee', 'Consultation spécialisée'),
    ('sortie_contre_avis', 'Sortie contre avis médical'),
]


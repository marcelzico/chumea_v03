# evolutions/constants.py
"""
Constantes de l'app evolutions.
Réutilise les constantes de `observations.constants` (source unique).
"""

from observations.constants import (
    APPAREIL_CHOICES,
    CATEGORIE_CHOICES,
    PRESENT_CHOICES,
    STATUT_CHOICES,
    TEMPS_CHOICES,
    TYPE_VALEUR_CHOICES,
)

# Statuts de validation d'instance évolution (mêmes valeurs que les observations)
STATUT_VALIDATION_CHOICES = [
    ('brouillon', 'Brouillon'),
    ('en_attente', 'En attente de validation'),
    ('valide', 'Validée'),
    ('rejetee', 'Rejetée'),
]


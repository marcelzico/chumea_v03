# patients/services/age.py
"""
Calcul d'âge détaillé (années, mois, jours) — spec §6 (néonatologie/pédiatrie).

Utilisé par :
- Patient.age_detaille (propriété)
- Patient.age_affiche  (propriété — format adapté au contexte)
- les templates de détail, liste, dossier clinique
- les futurs modules cliniques (admission, consultation, néonatologie…)

Dépendance : python-dateutil (déjà utilisé au Lot 9 pour les tranches d'âge).
"""

from datetime import date

from dateutil.relativedelta import relativedelta


# =============================================================================
# Catégories d'âge (utiles pour filtrage, statistiques, affichage)
# =============================================================================
CATEGORIE_NOUVEAU_NE = 'nouveau_ne'
CATEGORIE_NOURRISSON = 'nourrisson'
CATEGORIE_ENFANT = 'enfant'
CATEGORIE_ADOLESCENT = 'adolescent'
CATEGORIE_ADULTE = 'adulte'


# =============================================================================
# Calcul principal
# =============================================================================
def age_detaille(date_naissance, reference=None):
    """
    Calcule l'âge détaillé entre `date_naissance` et `reference`.

    Args:
        date_naissance: date (obligatoire)
        reference: date de référence (défaut : aujourd'hui)

    Returns:
        dict avec :
            - jours   : nombre total de jours depuis la naissance
            - annees  : nombre d'années complètes
            - mois    : nombre de mois complémentaires (0-11)
            - jours_restants : nombre de jours complémentaires (0-30)
            - texte_court : format court pour tableaux/badges
            - texte_long  : format complet pour fiches
            - categorie   : 'nouveau_ne' | 'nourrisson' | 'enfant' | 'adolescent' | 'adulte'

    Exemples :
        >>> age_detaille(date(2025, 3, 20))   # 5 jours (aujourd'hui = 2025-03-25)
        {'jours': 5, 'annees': 0, 'mois': 0, 'jours_restants': 5,
         'texte_court': '5 jours', 'texte_long': '5 jours',
         'categorie': 'nouveau_ne'}

        >>> age_detaille(date(2024, 10, 20))
        {'jours': 156, 'annees': 0, 'mois': 5, 'jours_restants': 5,
         'texte_court': '5 mois 5 jours', 'texte_long': '5 mois et 5 jours',
         'categorie': 'nourrisson'}
    """
    if reference is None:
        reference = date.today()

    # Calcul exact
    rd = relativedelta(reference, date_naissance)

    # Nombre total de jours (pour les très jeunes)
    jours = (reference - date_naissance).days

    annees = rd.years
    mois = rd.months
    jours_restants = rd.days

    categorie = _categorie(annees, mois, jours)

    texte_court = _format_court(annees, mois, jours_restants)
    texte_long = _format_long(annees, mois, jours_restants)

    return {
        'jours': jours,
        'annees': annees,
        'mois': mois,
        'jours_restants': jours_restants,
        'texte_court': texte_court,
        'texte_long': texte_long,
        'categorie': categorie,
    }


# =============================================================================
# Catégorisation
# =============================================================================
def _categorie(annees, mois, jours):
    if annees == 0 and mois == 0:
        return CATEGORIE_NOUVEAU_NE      # moins d'1 mois
    if annees == 0:
        return CATEGORIE_NOURRISSON       # 1 à 11 mois
    if annees < 5:
        return CATEGORIE_ENFANT           # 1 à 4 ans
    if annees < 18:
        return CATEGORIE_ADOLESCENT       # 5 à 17 ans
    return CATEGORIE_ADULTE               # 18 ans et plus


# =============================================================================
# Formatage — version courte (tableaux, badges)
# =============================================================================
def _format_court(annees, mois, jours):
    """
    Format court :
    - < 1 mois   → "X jour(s)"  (critique pour néonatologie)
    - < 1 an     → "X mois Y jour(s)"  (jours omis si 0)
    - ≥ 1 an     → "X an(s) Y mois"    (jours omis — trop de détail pour tableau)
    """
    if annees == 0 and mois == 0:
        return _pluriel(jours, 'jour')

    if annees == 0:
        # Moins d'un an : mois + jours
        if jours == 0:
            return _pluriel(mois, 'mois')
        return f"{_pluriel(mois, 'mois')} {_pluriel(jours, 'jour')}"

    # ≥ 1 an : années + mois (jours omis pour concision)
    if mois == 0:
        return _pluriel(annees, 'an')
    return f"{_pluriel(annees, 'an')} {_pluriel(mois, 'mois')}"


# =============================================================================
# Formatage — version longue (fiches patient, dossier clinique)
# =============================================================================
def _format_long(annees, mois, jours):
    """
    Format long — toutes les composantes non nulles :
    - < 1 mois   → "X jour(s)"
    - < 1 an     → "X mois et Y jour(s)"
    - ≥ 1 an     → "X an(s), Y mois et Z jour(s)"
    """
    if annees == 0 and mois == 0:
        return _pluriel(jours, 'jour')

    if annees == 0:
        if jours == 0:
            return _pluriel(mois, 'mois')
        return f"{_pluriel(mois, 'mois')} et {_pluriel(jours, 'jour')}"

    # ≥ 1 an
    morceaux = [_pluriel(annees, 'an')]
    if mois > 0:
        morceaux.append(_pluriel(mois, 'mois'))
    if jours > 0:
        morceaux.append(_pluriel(jours, 'jour'))

    if len(morceaux) == 1:
        return morceaux[0]
    if len(morceaux) == 2:
        return f"{morceaux[0]} et {morceaux[1]}"
    return f"{morceaux[0]}, {morceaux[1]} et {morceaux[2]}"


# =============================================================================
# Pluriel français
# =============================================================================
# Mots invariables au pluriel (ne prennent JAMAIS de 's')
MOTS_INVARIABLES = {
    'mois',
}

def _pluriel(n, mot):
    """
    Retourne '1 jour', '5 jours', '1 an', '2 ans', '1 mois', '5 mois', etc.

    Règles :
    - 0 et 1 → singulier (convention française : "0 jour", "1 jour")
    - Mots invariables ('mois') → jamais de 's'
    - Autres mots → ajout de 's' au pluriel
    """
    if n <= 1:
        return f"{n} {mot}"
    if mot in MOTS_INVARIABLES:
        return f"{n} {mot}"
    return f"{n} {mot}s"

# =============================================================================
# Helpers pour tests et intégration future
# =============================================================================
def age_en_jours(date_naissance, reference=None):
    """Retourne uniquement le nombre total de jours."""
    if reference is None:
        reference = date.today()
    return (reference - date_naissance).days


def est_nouveau_ne(date_naissance, reference=None):
    """Vrai si le patient a moins de 28 jours (définition OMS)."""
    return age_en_jours(date_naissance, reference) < 28



# dashboard/services/stats.py
"""
Calcul des statistiques pour le dashboard administrateur.

Toutes les fonctions retournent des listes de dicts simples
sérialisables en JSON pour Chart.js.


A APPLIQUER SI UTILISATION DE POSTGRESQL
.extra(select={'mois': "to_char(created_at, 'YYYY-MM')"})

OU 

compteurs = {}
for created_at in Patient.objects.filter(is_deleted=False, created_at__gte=debut).values_list('created_at', flat=True):
    cle = created_at.strftime('%Y-%m')
    compteurs[cle] = compteurs.get(cle, 0) + 1

"""

from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
from django.db.models import Count, Q
from django.utils import timezone

from patients.models import Patient, MedecinReferent
from patients.services.age import age_detaille


# =============================================================================
# Patients créés par mois (12 derniers mois)
# =============================================================================
def patients_par_mois(nb_mois=12):
    """
    Retourne [{mois: '2025-01', label: 'Jan 25', total: 5}, ...]
    sur les `nb_mois` derniers mois (mois courant inclus).
    """
    today = date.today()
    # Premier jour du mois le plus ancien
    debut = today.replace(day=1) - relativedelta(months=nb_mois - 1)

    # On itère sur les mois côté Python pour garantir une liste complète
    # (même les mois vides → 0 patient)
    compteurs = {}
    curseur = debut
    for _ in range(nb_mois):
        cle = curseur.strftime('%Y-%m')
        compteurs[cle] = 0
        curseur = curseur + relativedelta(months=1)

    qs = (
        Patient.objects
        .filter(is_deleted=False, created_at__gte=debut)
        .extra(select={'mois': "strftime('%%Y-%%m', created_at)"})
        .values('mois')
        .annotate(total=Count('id'))
    )
    for ligne in qs:
        mois = ligne['mois']
        if mois in compteurs:
            compteurs[mois] = ligne['total']

    # Format pour Chart.js
    labels_mois = [
        'Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin',
        'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc',
    ]
    result = []
    curseur = debut
    for _ in range(nb_mois):
        cle = curseur.strftime('%Y-%m')
        result.append({
            'mois': cle,
            'label': f"{labels_mois[curseur.month - 1]} {str(curseur.year)[2:]}",
            'total': compteurs[cle],
        })
        curseur = curseur + relativedelta(months=1)

    return result


# =============================================================================
# Répartition par genre
# =============================================================================
def repartition_genre():
    """Retourne [{genre: 'M', label: 'Masculin', total: 12}, ...]."""
    labels = {'M': 'Masculin', 'F': 'Féminin', 'I': 'Indéterminé'}
    qs = (
        Patient.objects
        .filter(is_deleted=False)
        .values('genre')
        .annotate(total=Count('id'))
    )
    par_genre = {ligne['genre']: ligne['total'] for ligne in qs}
    return [
        {'genre': code, 'label': label, 'total': par_genre.get(code, 0)}
        for code, label in labels.items()
    ]


# =============================================================================
# Répartition par tranche d'âge
# =============================================================================
def repartition_tranches_age():
    """
    Calcule la répartition par tranche d'âge.

    Pour la performance, on parcourt une seule fois les dates de naissance
    et on classe côté Python (le volume de patients reste raisonnable).
    """
    tranches = [
        ('0-1', "Moins d'1 an", 0),
        ('1-5', '1 à 5 ans', 0),
        ('6-17', '6 à 17 ans', 0),
        ('18-59', '18 à 59 ans', 0),
        ('60+', '60 ans et plus', 0),
    ]
    compteurs = {code: 0 for code, _, _ in tranches}

    for naissance in Patient.objects.filter(is_deleted=False).values_list(
        'date_naissance', flat=True,
    ):
        age = age_detaille(naissance)['annees']
        if age < 1:
            compteurs['0-1'] += 1
        elif age < 6:
            compteurs['1-5'] += 1
        elif age < 18:
            compteurs['6-17'] += 1
        elif age < 60:
            compteurs['18-59'] += 1
        else:
            compteurs['60+'] += 1

    return [
        {'code': code, 'label': label, 'total': compteurs[code]}
        for code, label, _ in tranches
    ]


# =============================================================================
# Top N communes
# =============================================================================
def top_communes(limit=10):
    """Retourne [{commune: 'Antananarivo', total: 42}, ...] trié desc."""
    qs = (
        Patient.objects
        .filter(is_deleted=False, commune__isnull=False)
        .values('commune__nom')
        .annotate(total=Count('id'))
        .order_by('-total')[:limit]
    )
    return [
        {'commune': ligne['commune__nom'], 'total': ligne['total']}
        for ligne in qs
    ]


# =============================================================================
# Top N médecins référents
# =============================================================================
def top_medecins_referents(limit=10):
    """
    Retourne [{medecin: 'Dr Rakoto', total: 15}, ...]
    pour les médecins référents actifs.
    """
    qs = (
        MedecinReferent.objects
        .filter(actif=True, is_deleted=False)
        .values('medecin__nom', 'medecin__prenom')
        .annotate(total=Count('patient', distinct=True))
        .order_by('-total')[:limit]
    )
    return [
        {
            'medecin': f"Dr {ligne['medecin__nom']} {ligne['medecin__prenom']}",
            'total': ligne['total'],
        }
        for ligne in qs
    ]


# =============================================================================
# Répartition par groupe sanguin
# =============================================================================
def repartition_groupe_sanguin():
    """Retourne [{groupe: 'O+', total: 20}, ...] trié desc."""
    qs = (
        Patient.objects
        .filter(is_deleted=False)
        .values('groupe_sanguin')
        .annotate(total=Count('id'))
        .order_by('-total')
    )
    return [
        {'groupe': ligne['groupe_sanguin'], 'total': ligne['total']}
        for ligne in qs
    ]


# =============================================================================
# Nouveaux-nés dans les 30 derniers jours (utile pour néonatologie)
# =============================================================================
def nouveaux_nes_recents(jours=30):
    """
    Retourne le nombre de patients nés dans les `jours` derniers jours.
    Utilisé pour un badge « X nouveau-nés » dans le dashboard.
    """
    date_limite = date.today() - timedelta(days=jours)
    return Patient.objects.filter(
        is_deleted=False,
        date_naissance__gte=date_limite,
    ).count()


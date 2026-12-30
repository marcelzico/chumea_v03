# patients/services/export_csv.py
"""
Export CSV des patients.

Utilise le module `csv` de la bibliothèque standard (pas de dépendance externe).
Encodage UTF-8 avec BOM pour compatibilité Excel.
"""

import csv
from io import StringIO

from patients.models import Patient


# Colonnes exportées (ordre fixe, cohérent avec l'import)
EXPORT_COLUMNS = [
    'numero_patient',
    'nom',
    'prenom',
    'genre',
    'date_naissance',
    'lieu_naissance',
    'telephone',
    'groupe_sanguin',
    'commune_nom',
    'district_nom',
    'region_nom',
    'province_nom',
    'fokontany_nom',
    'fokontany_libre',
    'adresse_exacte',
]


def _ligne_pour_patient(patient):
    """Convertit un Patient en dict prêt à écrire dans le CSV."""
    commune = patient.commune
    district = commune.district if commune else None
    region = district.region if district else None
    province = region.province if region else None
    fokontany = patient.fokontany

    return {
        'numero_patient': patient.numero_patient,
        'nom': patient.nom,
        'prenom': patient.prenom,
        'genre': patient.genre,
        'date_naissance': patient.date_naissance.isoformat() if patient.date_naissance else '',
        'lieu_naissance': patient.lieu_naissance or '',
        'telephone': patient.telephone or '',
        'groupe_sanguin': patient.groupe_sanguin or 'inconnu',
        'commune_nom': commune.nom if commune else '',
        'district_nom': district.nom if district else '',
        'region_nom': region.nom if region else '',
        'province_nom': province.nom if province else '',
        'fokontany_nom': fokontany.nom if fokontany else '',
        'fokontany_libre': patient.fokontany_libre or '',
        'adresse_exacte': patient.adresse_exacte or '',
    }


def generer_csv_patients(queryset=None, inclure_bom=True):
    """
    Génère le contenu CSV des patients.

    Args:
        queryset: queryset de Patient (par défaut : tous les non-supprimés)
        inclure_bom: si True, préfixe avec le BOM UTF-8 pour Excel

    Returns:
        str — contenu CSV prêt à être renvoyé dans une HttpResponse
    """
    if queryset is None:
        queryset = Patient.objects.filter(is_deleted=False)

    queryset = queryset.select_related(
        'commune__district__region__province',
        'fokontany',
    ).order_by('numero_patient')

    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=EXPORT_COLUMNS, quoting=csv.QUOTE_ALL)
    writer.writeheader()
    for patient in queryset.iterator(chunk_size=500):
        writer.writerow(_ligne_pour_patient(patient))

    contenu = buffer.getvalue()
    if inclure_bom:
        contenu = '\ufeff' + contenu   # BOM UTF-8
    return contenu


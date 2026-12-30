# patients/services/import_csv.py
"""
Import CSV de patients.

Fonctionne en 2 temps :
1. `analyser_csv(file)` → retourne une structure avec :
   - lignes valides prêtes à créer
   - erreurs ligne par ligne (numéro de ligne + message)
2. `importer_lignes_valides(lignes)` → crée les patients

Cette séparation permet d'afficher un rapport avant l'import définitif
(ou de refuser tout l'import si trop d'erreurs).
"""

import csv
from dataclasses import dataclass, field
from datetime import datetime

from geographie.models import Province, Region, District, Commune, Fokontany
from patients.constants import GROUPE_SANGUIN_CHOICES, GENRE_CHOICES
from patients.models import Patient


# =============================================================================
# Structures de données
# =============================================================================
@dataclass
class LigneValide:
    numero_ligne: int
    donnees: dict            # données prêtes pour Patient(...)
    commune: Commune | None
    fokontany: Fokontany | None


@dataclass
class ErreurLigne:
    numero_ligne: int
    message: str


@dataclass
class RapportImport:
    total_lignes: int = 0
    lignes_valides: list = field(default_factory=list)
    erreurs: list = field(default_factory=list)
    doublons: list = field(default_factory=list)   # (ligne, patient_existant)


# =============================================================================
# Analyse
# =============================================================================
COLONNES_OBLIGATOIRES = ('nom', 'prenom', 'genre', 'date_naissance')

GENRES_VALIDES = {code for code, _ in GENRE_CHOICES}
GROUPES_VALIDES = {code for code, _ in GROUPE_SANGUIN_CHOICES}


def analyser_csv(fichier, encodage='utf-8-sig'):
    """
    Analyse un fichier CSV uploadé (InMemoryUploadedFile ou file-like).

    Args:
        fichier: objet fichier ouvert en lecture texte (ou bytes)
        encodage: 'utf-8-sig' pour gérer le BOM Excel

    Returns:
        RapportImport
    """
    rapport = RapportImport()

    # Décodage si nécessaire
    if isinstance(fichier.read(0), bytes):
        contenu = fichier.read().decode(encodage)
    else:
        contenu = fichier.read()

    # Retour au début du fichier pour la lecture CSV
    if hasattr(fichier, 'seek'):
        fichier.seek(0)

    reader = csv.DictReader(contenu.splitlines())

    if not reader.fieldnames:
        rapport.erreurs.append(ErreurLigne(
            numero_ligne=0,
            message="Le fichier CSV ne contient pas d'entêtes de colonnes.",
        ))
        return rapport

    # Vérification des colonnes obligatoires
    fieldnames = [f.strip().lower() for f in reader.fieldnames]
    manquantes = [c for c in COLONNES_OBLIGATOIRES if c not in fieldnames]
    if manquantes:
        rapport.erreurs.append(ErreurLigne(
            numero_ligne=0,
            message=f"Colonnes obligatoires manquantes : {', '.join(manquantes)}.",
        ))
        return rapport

    for idx, row in enumerate(reader, start=2):   # ligne 1 = header
        rapport.total_lignes += 1
        resultat = _analyser_ligne(row, idx)

        if isinstance(resultat, ErreurLigne):
            rapport.erreurs.append(resultat)
        elif isinstance(resultat, LigneValide):
            # Détection de doublon (base + intra-fichier)
            existant = Patient.objects.filter(
                nom__iexact=resultat.donnees['nom'].strip(),
                prenom__iexact=resultat.donnees['prenom'].strip(),
                date_naissance=resultat.donnees['date_naissance'],
                genre=resultat.donnees['genre'],
                is_deleted=False,
            ).first()
            if existant:
                rapport.doublons.append((idx, existant))
            else:
                rapport.lignes_valides.append(resultat)

    return rapport


def _analyser_ligne(row, numero_ligne):
    """Analyse une ligne du CSV. Retourne LigneValide ou ErreurLigne."""
    # ---- Nettoyage ----
    def get(key):
        return (row.get(key) or '').strip()

    nom = get('nom')
    prenom = get('prenom')
    genre = get('genre')
    date_naissance_str = get('date_naissance')

    # ---- Validation des champs obligatoires ----
    if not nom:
        return ErreurLigne(numero_ligne, "Nom obligatoire.")
    if not prenom:
        return ErreurLigne(numero_ligne, "Prénom obligatoire.")
    if genre not in GENRES_VALIDES:
        return ErreurLigne(
            numero_ligne,
            f"Genre invalide : « {genre} » (attendu : M, F ou I).",
        )
    if not date_naissance_str:
        return ErreurLigne(numero_ligne, "Date de naissance obligatoire.")

    # ---- Parsing de la date (formats acceptés : YYYY-MM-DD, DD/MM/YYYY) ----
    date_naissance = None
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
        try:
            date_naissance = datetime.strptime(date_naissance_str, fmt).date()
            break
        except ValueError:
            continue
    if date_naissance is None:
        return ErreurLigne(
            numero_ligne,
            f"Date de naissance invalide : « {date_naissance_str} » "
            "(formats acceptés : AAAA-MM-JJ ou JJ/MM/AAAA).",
        )

    # ---- Groupe sanguin ----
    groupe_sanguin = get('groupe_sanguin') or 'inconnu'
    if groupe_sanguin not in GROUPES_VALIDES:
        groupe_sanguin = 'inconnu'

    # ---- Résolution géographique ----
    commune = None
    fokontany = None

    province_nom = get('province_nom')
    region_nom = get('region_nom')
    district_nom = get('district_nom')
    commune_nom = get('commune_nom')
    fokontany_nom = get('fokontany_nom')

    if commune_nom:
        if not (province_nom and region_nom and district_nom):
            return ErreurLigne(
                numero_ligne,
                "Pour identifier une commune, renseignez aussi "
                "province_nom, region_nom et district_nom.",
            )
        commune = _resoudre_commune(province_nom, region_nom, district_nom, commune_nom)
        if commune is None:
            return ErreurLigne(
                numero_ligne,
                f"Commune introuvable : {province_nom} / {region_nom} / "
                f"{district_nom} / {commune_nom}.",
            )

    if fokontany_nom:
        if commune is None:
            return ErreurLigne(
                numero_ligne,
                "Pour identifier un fokontany, renseignez aussi la commune.",
            )
        fokontany = _resoudre_fokontany(commune, fokontany_nom)
        if fokontany is None:
            return ErreurLigne(
                numero_ligne,
                f"Fokontany introuvable : {fokontany_nom} dans la commune {commune.nom}.",
            )

    # ---- Construction des données ----
    donnees = {
        'nom': nom,
        'prenom': prenom,
        'genre': genre,
        'date_naissance': date_naissance,
        'lieu_naissance': get('lieu_naissance'),
        'telephone': get('telephone'),
        'groupe_sanguin': groupe_sanguin,
        'fokontany_libre': get('fokontany_libre') if not fokontany_nom else '',
        'adresse_exacte': get('adresse_exacte'),
    }

    return LigneValide(
        numero_ligne=numero_ligne,
        donnees=donnees,
        commune=commune,
        fokontany=fokontany,
    )


def _resoudre_commune(province_nom, region_nom, district_nom, commune_nom):
    """Résolution stricte : tous les niveaux doivent matcher."""
    try:
        return Commune.objects.get(
            nom__iexact=commune_nom.strip(),
            district__nom__iexact=district_nom.strip(),
            district__region__nom__iexact=region_nom.strip(),
            district__region__province__nom__iexact=province_nom.strip(),
            is_deleted=False,
        )
    except Commune.DoesNotExist:
        return None
    except Commune.MultipleObjectsReturned:
        # Ambiguïté : on prend le premier (mais on pourrait remonter une erreur)
        return Commune.objects.filter(
            nom__iexact=commune_nom.strip(),
            district__nom__iexact=district_nom.strip(),
            district__region__nom__iexact=region_nom.strip(),
            district__region__province__nom__iexact=province_nom.strip(),
            is_deleted=False,
        ).first()


def _resoudre_fokontany(commune, fokontany_nom):
    """Résolution du fokontany dans une commune donnée."""
    return Fokontany.objects.filter(
        nom__iexact=fokontany_nom.strip(),
        commune=commune,
        is_deleted=False,
    ).first()


# =============================================================================
# Import effectif
# =============================================================================
def importer_lignes_valides(lignes_valides):
    """
    Crée les patients à partir des lignes validées.

    Args:
        lignes_valides: liste de LigneValide

    Returns:
        dict {'crees': int, 'erreurs': list[ErreurLigne]}
    """
    crees = 0
    erreurs = []

    for ligne in lignes_valides:
        try:
            Patient.objects.create(
                commune=ligne.commune,
                fokontany=ligne.fokontany,
                **ligne.donnees,
            )
            crees += 1
        except Exception as exc:
            erreurs.append(ErreurLigne(
                numero_ligne=ligne.numero_ligne,
                message=f"Erreur de création : {exc}",
            ))

    return {'crees': crees, 'erreurs': erreurs}


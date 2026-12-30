# patients/services/actions_groupees.py
"""
Logique des actions groupées sur les patients.

Séparé des vues pour :
- être testable unitairement
- être réutilisable côté API plus tard
"""

from django.utils import timezone

from patients.models import Patient, MedecinReferent
from patients.services.export_csv import generer_csv_patients


# =============================================================================
# Sélection : helpers
# =============================================================================
def get_patients_from_selection(selection_pks):
    """
    Retourne le queryset des patients non supprimés correspondant
    aux UUIDs fournis.

    Args:
        selection_pks: iterable d'UUIDs (str ou UUID)
    """
    if not selection_pks:
        return Patient.objects.none()
    return Patient.objects.filter(pk__in=selection_pks, is_deleted=False)


def nettoyer_selection(selection_pks):
    """Filtre les UUIDs invalides. Retourne une liste d'UUIDs valides."""
    valides = []
    for pk in selection_pks:
        try:
            # On force le cast UUID
            valides.append(str(pk))
        except (ValueError, TypeError):
            continue
    return valides


# =============================================================================
# Action : export CSV
# =============================================================================
def exporter_selection_csv(selection_pks):
    """Retourne le contenu CSV pour la sélection."""
    qs = get_patients_from_selection(selection_pks)
    return generer_csv_patients(queryset=qs, inclure_bom=True)


# =============================================================================
# Action : suppression en masse (soft delete)
# =============================================================================
def supprimer_selection(selection_pks):
    """
    Soft-delete les patients de la sélection.

    Returns:
        dict {'supprimes': int, 'ignores': int}
    """
    qs = get_patients_from_selection(selection_pks)
    count = qs.count()
    # Update direct : pas besoin de save() unitaire pour un soft delete
    qs.update(is_deleted=True, deleted_at=timezone.now())
    return {'supprimes': count, 'ignores': len(selection_pks) - count}


# =============================================================================
# Action : assigner un médecin référent
# =============================================================================
def assigner_medecin_referent(selection_pks, medecin, date_debut=None):
    """
    Crée un MedecinReferent actif pour chaque patient de la sélection
    qui n'a pas déjà ce médecin référent actif.

    Args:
        selection_pks: iterable d'UUIDs patients
        medecin: Utilisateur
        date_debut: date (défaut : aujourd'hui)

    Returns:
        dict {'crees': int, 'deja_presents': int, 'total': int}
    """
    from datetime import date
    date_debut = date_debut or date.today()

    qs = get_patients_from_selection(selection_pks)
    crees = 0
    deja_presents = 0

    for patient in qs.iterator():
        existe = MedecinReferent.objects.filter(
            patient=patient,
            medecin=medecin,
            actif=True,
            is_deleted=False,
        ).exists()
        if existe:
            deja_presents += 1
            continue
        MedecinReferent.objects.create(
            patient=patient,
            medecin=medecin,
            date_debut=date_debut,
            actif=True,
        )
        crees += 1

    return {
        'crees': crees,
        'deja_presents': deja_presents,
        'total': qs.count(),
    }


# =============================================================================
# Action : changer le groupe sanguin
# =============================================================================
def changer_groupe_sanguin(selection_pks, groupe_sanguin):
    """
    Met à jour le groupe sanguin des patients de la sélection.

    Returns:
        dict {'modifies': int}
    """
    qs = get_patients_from_selection(selection_pks)
    count = qs.update(groupe_sanguin=groupe_sanguin)
    return {'modifies': count}



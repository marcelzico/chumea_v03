"""
Règles de visibilité de l'application `patients` — modèle à 4 couches.

Les helpers de portée par service viennent de `permissions.services`
(module déjà existant, non recréé ici).
"""
from permissions.services import (
    get_user_services,
    user_can_access_service,
)


# -----------------------------------------------------------------------------
# Couche 1 — Identité hospitalière
# -----------------------------------------------------------------------------
def patient_identite_visible(user, patient) -> bool:
    """Toute identité de patient est visible à tout clinicien authentifié du CHU."""
    if not user or not user.is_authenticated:
        return False
    return user.is_clinician() or user.is_administrator() or user.is_superuser


# -----------------------------------------------------------------------------
# Couche 4 — Médecin référent
# -----------------------------------------------------------------------------
def patient_est_medecin_referent(user, patient) -> bool:
    if not user or not user.is_authenticated:
        return False
    from patients.models import MedecinReferent
    return MedecinReferent.objects.filter(
        patient=patient, medecin=user, actif=True, is_deleted=False,
    ).exists()


# -----------------------------------------------------------------------------
# Couches 2 / 3 — Données cliniques d'un service + résumé de sortie
# -----------------------------------------------------------------------------
def patient_a_episode_dans_services(user, patient) -> bool:
    """
    Couche 2 : le patient a-t-il une admission/consultation dans l'un
    des services de `user` ?
    Dépend de l'app `admission` (pas encore créée).
    """
    # TODO(admission) : décommenter quand `admission` existera
    # from admission.models import Admission
    # services = get_user_services(user)
    # return Admission.objects.filter(
    #     patient=patient,
    #     service__in=services,
    #     is_deleted=False,
    # ).exists()
    return False


def patient_a_resume_sortie_publie(user, patient) -> bool:
    """
    Couche 3 : patient sorti avec résumé publié → visible à tout clinicien.
    Dépend de l'app `admission` (pas encore créée).
    """
    # TODO(admission) : décommenter quand `admission` existera
    # from admission.models import Admission
    # return Admission.objects.filter(
    #     patient=patient,
    #     statut='sorti',
    #     resume_publie=True,
    #     is_deleted=False,
    # ).exists()
    return False


# -----------------------------------------------------------------------------
# Agrégateur : accès clinique complet
# -----------------------------------------------------------------------------
def patient_acces_clinique_complet(user, patient) -> bool:
    """
    Accès complet (Couches 2+3+4) :
    - administrateur / superuser
    - médecin référent
    - épisode dans un service de l'utilisateur
    - résumé de sortie publié
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_administrator():
        return True
    if patient_est_medecin_referent(user, patient):
        return True
    if patient_a_episode_dans_services(user, patient):
        return True
    if patient_a_resume_sortie_publie(user, patient):
        return True
    return False


def patient_peut_etre_modifie(user, patient) -> bool:
    """
    Qui peut modifier l'identité d'un patient ?
    - administrateur / superuser
    - médecin référent
    (les autres cliniciens ont accès en lecture seule à l'identité)
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_administrator():
        return True
    return patient_est_medecin_referent(user, patient)



# consultations/permissions.py
"""
Permissions spécifiques à l'app `consultations`.
"""

from permissions.services import user_can_access_service


def user_can_access_visite(user, visite) -> bool:
    """
    Un clinicien peut accéder à une visite si :
    - administrateur métier
    - la visite appartient à un service de l'utilisateur
    - OU accès complet au patient (Couche 2/3/4)
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_administrator():
        return True
    if visite.service and user_can_access_service(user, visite.service):
        return True
    from patients.permissions import patient_acces_clinique_complet
    return patient_acces_clinique_complet(user, visite.patient)


def user_can_valider_visite(user, visite) -> bool:
    """
    Qui peut valider une visite ?
    - Médecin non-supervisé avec accès à la visite
    - Administrateur métier
    - Interne / étudiant / stagiaire : NON
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_under_supervision():
        return False
    if user.is_administrator():
        return True
    return user.is_clinician() and user_can_access_visite(user, visite)


def user_can_modifier_visite(user, visite) -> bool:
    """
    Un clinicien peut modifier une visite si :
    - accès à la visite
    - si la visite est validée, seuls les médecins non-supervisés ou
      l'administrateur peuvent modifier
    """
    if not user_can_access_visite(user, visite):
        return False
    if visite.statut_validation == 'valide':
        return user.is_administrator() or (
            user.is_clinician() and not user.is_under_supervision()
        )
    return True



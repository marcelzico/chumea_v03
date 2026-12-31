# observations/permissions.py
"""
Permissions pour l'app observations.
"""

from permissions.services import user_can_access_service


def user_can_access_observation(user, instance) -> bool:
    """Un clinicien peut accéder à une observation si :
    - administrateur
    - accès au service (via instance.service)
    - OU accès complet au patient
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_administrator():
        return True
    if instance.service and user_can_access_service(user, instance.service):
        return True
    from patients.permissions import patient_acces_clinique_complet
    return patient_acces_clinique_complet(user, instance.patient)


def user_can_valider_observation(user, instance) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_under_supervision():
        return False
    if user.is_administrator():
        return True
    return user.is_clinician() and user_can_access_observation(user, instance)


def user_can_modifier_observation(user, instance) -> bool:
    if not user_can_access_observation(user, instance):
        return False
    if instance.statut_validation == 'valide':
        return user.is_administrator() or (
            user.is_clinician() and not user.is_under_supervision()
        )
    return True


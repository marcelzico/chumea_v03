# evolutions/permissions.py
"""
Permissions de l'app evolutions.

Autonome — ne dépend pas de `observations.permissions`.
"""

from permissions.services import user_can_access_service


def user_can_access_evolution(user, instance) -> bool:
    """
    Accès à une EvolutionInstance :
    - administrateur métier
    - OU accès au service (via instance.service → hospitalisation.admission.service)
    - OU accès complet au patient (Couche 2/3/4)
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_administrator():
        return True
    service = instance.service
    if service is not None and user_can_access_service(user, service):
        return True
    from patients.permissions import patient_acces_clinique_complet
    return patient_acces_clinique_complet(user, instance.patient)


def user_can_valider_evolution(user, instance) -> bool:
    """Validation : médecin non-supervisé avec accès à l'instance."""
    if not user or not user.is_authenticated:
        return False
    if user.is_under_supervision():
        return False
    if user.is_administrator():
        return True
    return user.is_clinician() and user_can_access_evolution(user, instance)


def user_can_modifier_evolution(user, instance) -> bool:
    """Modification : accès + (non validée OU médecin non-supervisé)."""
    if not user_can_access_evolution(user, instance):
        return False
    if instance.statut_validation == 'valide':
        return user.is_administrator() or (
            user.is_clinician() and not user.is_under_supervision()
        )
    return True


def user_can_creer_template_evolution(user, hospitalisation) -> bool:
    """
    Qui peut créer un EvolutionTemplate depuis une hospitalisation ?
    - Administrateur métier
    - Médecin non-supervisé avec accès à l'hospitalisation
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_administrator():
        return True
    if user.is_under_supervision():
        return False
    if not user.is_clinician():
        return False
    # Accès via patient
    from patients.permissions import patient_acces_clinique_complet
    return patient_acces_clinique_complet(user, hospitalisation.admission.patient)



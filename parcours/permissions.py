# parcours/permissions.py
"""
Permissions spécifiques à l'app `parcours`.

S'appuie sur les helpers génériques de `permissions.services`.
"""

from permissions.services import user_can_access_service


def user_can_access_admission(user, admission) -> bool:
    """
    Un clinicien peut accéder à une admission si :
    - administrateur métier
    - accès complet au patient (Couche 2/3/4 — délégué à patients.permissions)
    - OU l'admission appartient à un service de l'utilisateur
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_administrator():
        return True

    # Service scope : via admission.service ou admission.episode_atu.visite.service
    service = admission.service
    if service is None and admission.episode_atu_id:
        service = getattr(admission.episode_atu.visite, 'service', None)
    if service is not None and user_can_access_service(user, service):
        return True

    # Accès via patient (couches 2/3/4)
    from patients.permissions import patient_acces_clinique_complet
    return patient_acces_clinique_complet(user, admission.patient)


def user_can_valider_admission(user, admission) -> bool:
    """
    Qui peut valider une admission ?
    - Médecin non-supervisé avec accès au service/patient
    - Administrateur métier (au cas où)
    - Interne/étudiant/stagiaire : NON
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_under_supervision():
        return False
    if user.is_administrator():
        return True
    # Doit être clinicien ET avoir accès à l'admission
    return user.is_clinician() and user_can_access_admission(user, admission)


def user_can_modifier_admission(user, admission) -> bool:
    """
    Un clinicien peut modifier une admission si :
    - elle n'est pas validée (sinon, seul un validateur peut la modifier)
    - accès service/patient requis
    """
    if not user_can_access_admission(user, admission):
        return False
    if admission.statut == 'valide':
        return user.is_administrator() or user.is_clinician() and not user.is_under_supervision()
    return True



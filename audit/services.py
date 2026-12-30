# audit/services.py
"""
Point d'entrée unique pour journaliser un événement d'audit.

Usage :
    from audit.services import log_evenement
    from audit.constants import ACTION_PATIENT_SUPPRIME, CATEGORIE_PATIENT

    log_evenement(
        request=request,
        action=ACTION_PATIENT_SUPPRIME,
        categorie=CATEGORIE_PATIENT,
        cible=patient,
        metadata={'motif': 'doublon'},
    )
"""

from audit.constants import NIVEAU_INFO
from audit.models import AuditLog


def log_evenement(
    request=None,
    action=None,
    categorie=None,
    cible=None,
    cible_type=None,
    cible_id=None,
    cible_libelle=None,
    metadata=None,
    niveau=NIVEAU_INFO,
    acteur=None,
):
    """
    Crée une entrée dans le journal d'audit.

    Args:
        request: HttpRequest (pour acteur, IP, user-agent). Peut être None.
        action: identifiant sémantique (ex. 'patient.supprime').
        categorie: 'patient' | 'utilisateur' | 'profil' | 'auth'.
        cible: instance du modèle concerné (Patient, Utilisateur, Profil…).
               Si fourni, `cible_type`, `cible_id`, `cible_libelle` sont
               déduits automatiquement.
        cible_type / cible_id / cible_libelle: à fournir si `cible` n'est
               pas passé (ex. pour un événement sans objet concret).
        metadata: dict de contexte additionnel.
        niveau: INFO | WARNING | CRITICAL.
        acteur: Utilisateur (si pas de request, ex. action système).

    Returns:
        AuditLog (instance créée)
    """
    # ---- Acteur ----
    acteur_obj = acteur
    acteur_email = ''
    acteur_nom = ''

    if acteur_obj is None and request is not None:
        user = getattr(request, 'user', None)
        if user is not None and getattr(user, 'is_authenticated', False):
            acteur_obj = user

    if acteur_obj is not None:
        acteur_email = getattr(acteur_obj, 'email', '') or ''
        acteur_nom = getattr(acteur_obj, 'nom_complet', '') or ''

    # ---- Cible ----
    if cible is not None:
        cible_type = cible.__class__.__name__
        cible_id = str(getattr(cible, 'pk', '') or '')
        # Libellé : on essaie `nom_complet`, sinon `str(cible)`
        cible_libelle = (
            getattr(cible, 'nom_complet', None)
            or getattr(cible, 'nom', None)
            or str(cible)[:256]
        )

    # ---- Contexte requête ----
    ip_address = None
    user_agent = ''
    if request is not None:
        ip_address = _extraire_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:1000]

    # ---- Création ----
    return AuditLog.objects.create(
        acteur=acteur_obj,
        acteur_email=acteur_email,
        acteur_nom_complet=acteur_nom,
        action=action,
        categorie=categorie,
        niveau=niveau,
        cible_type=cible_type or '',
        cible_id=cible_id or '',
        cible_libelle=cible_libelle or '',
        metadata=metadata or {},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def _extraire_ip(request):
    """Extrait l'IP réelle en tenant compte des proxies."""
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


# =============================================================================
# Helpers spécifiques (raccourcis pour les cas fréquents)
# =============================================================================
def log_patient_action(request, action, patient, metadata=None, niveau=NIVEAU_INFO):
    from audit.constants import CATEGORIE_PATIENT
    return log_evenement(
        request=request,
        action=action,
        categorie=CATEGORIE_PATIENT,
        cible=patient,
        metadata=metadata,
        niveau=niveau,
    )


def log_utilisateur_action(request, action, utilisateur, metadata=None, niveau=NIVEAU_INFO):
    from audit.constants import CATEGORIE_UTILISATEUR
    return log_evenement(
        request=request,
        action=action,
        categorie=CATEGORIE_UTILISATEUR,
        cible=utilisateur,
        metadata=metadata,
        niveau=niveau,
    )


def log_profil_action(request, action, profil, metadata=None, niveau=NIVEAU_INFO):
    from audit.constants import CATEGORIE_PROFIL
    return log_evenement(
        request=request,
        action=action,
        categorie=CATEGORIE_PROFIL,
        cible=profil,
        metadata=metadata,
        niveau=niveau,
    )




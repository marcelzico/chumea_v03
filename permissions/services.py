# permissions/services.py
"""
Helpers centraux pour l'autorisation et le service scope.

RÈGLE : aucune référence à `is_superuser` dans ce module.
Les permissions métier CHUMEA sont portées par les Profils.
"""

from django.core.exceptions import PermissionDenied

from etablissements.models import Service


# =============================================================================
# Helpers de portée par service
# =============================================================================
def get_user_services(user):
    """
    Queryset des services accessibles par l'utilisateur (via ses profils actifs).
    Source de vérité UNIQUE.
    """
    if not user or not user.is_authenticated:
        return Service.objects.none()
    return user.services_autorises()


def user_can_access_service(user, service) -> bool:
    """Vrai si l'utilisateur a un profil actif sur ce service."""
    if not user or not user.is_authenticated or not service:
        return False
    return get_user_services(user).filter(pk=service.pk).exists()


def user_can_access_object(user, obj) -> bool:
    """
    Vrai si l'utilisateur peut accéder à `obj` au sens « portée service ».

    Règles :
    - Administrateur métier : accès large (tous les services).
    - Sinon : `obj` doit être rattaché à un service accessible.
      Le service est cherché sur `obj.service`, puis via les relations
      usuelles (`admission.service`, `consultation.service`, etc.).
    """
    if not user or not user.is_authenticated or obj is None:
        return False

    # Administrateur métier : accès large (spec §12)
    if user.is_administrator():
        return True

    service = _extraire_service(obj)
    if service is None:
        # Pas de service identifiable → refus par sécurité
        return False

    return user_can_access_service(user, service)


def filter_queryset_by_service(user, queryset, service_field=None):
    """
    Filtre `queryset` pour ne garder que les objets dont le service appartient
    aux services de l'utilisateur.

    - Si `service_field` est fourni (ex. 'admission__service'), on l'utilise.
    - Sinon, on détecte automatiquement (voir `_champs_service_candidats`).
    """
    if not user or not user.is_authenticated:
        return queryset.none()

    # Administrateur métier : voit tout
    if user.is_administrator():
        return queryset

    services = get_user_services(user)
    if not services.exists():
        return queryset.none()

    # 1) Champ explicite fourni
    if service_field:
        return queryset.filter(**{f'{service_field}__in': services})

    # 2) Détection automatique
    candidats = _champs_service_candidats(queryset.model)
    for field in candidats:
        try:
            return queryset.filter(**{f'{field}__in': services})
        except Exception:
            continue

    # 3) Fallback : refus par sécurité
    return queryset.none()


def require_service_access(user, obj):
    """Lève PermissionDenied si l'utilisateur n'a pas accès à `obj`."""
    if not user_can_access_object(user, obj):
        raise PermissionDenied(
            "Vous n'avez pas accès aux données de ce service."
        )


# =============================================================================
# Helpers internes
# =============================================================================
def _extraire_service(obj):
    """Extrait le Service d'un objet, selon les conventions usuelles."""
    service = getattr(obj, 'service', None)
    if service is not None:
        return service
    for attr in ('admission', 'consultation', 'hospitalisation', 'visite', 'episode'):
        rel = getattr(obj, attr, None)
        if rel is not None:
            service = getattr(rel, 'service', None)
            if service is not None:
                return service
    return None


def _champs_service_candidats(model):
    """
    Retourne les chemins probables vers un Service sur `model`.
    Utilisé par `filter_queryset_by_service` quand `service_field` n'est pas fourni.
    """
    candidats = []
    field_names = {f.name for f in model._meta.get_fields() if hasattr(f, 'name')}

    if 'service' in field_names:
        candidats.append('service')
    if 'admission' in field_names:
        candidats.append('admission__service')
    if 'consultation' in field_names:
        candidats.append('consultation__service')
    if 'hospitalisation' in field_names:
        candidats.append('hospitalisation__service')
    if 'episode' in field_names:
        candidats.append('episode__service')

    return candidats


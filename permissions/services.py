# permissions/services.py
"""
Helpers centraux pour l'autorisation et le service scope.
"""

from django.core.exceptions import PermissionDenied
from etablissements.models import Service
from utilisateur.constants import PROFILS_ADMINISTRATEUR, PROFILS_CLINICIEN, PROFILS_SOUS_SUPERVISION


def get_user_services(user):
    """
    Retourne le queryset des services autorisés pour l'utilisateur.
    Source de vérité unique.
    """
    if not user or not user.is_authenticated:
        return Service.objects.none()

    if user.is_superuser:
        return Service.objects.filter(is_deleted=False)

    return user.services_autorises()


def user_can_access_service(user, service) -> bool:
    """Vérifie si l'utilisateur peut accéder à un service donné."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return get_user_services(user).filter(pk=service.pk).exists()


def user_can_access_object(user, obj) -> bool:
    """
    Vérifie si l'utilisateur peut accéder à un objet.
    L'objet doit avoir un attribut `service` (direct ou via related).
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True

    # Administrateurs système : accès large (on pourra affiner plus tard)
    if hasattr(user, 'is_administrator') and user.is_administrator():
        return True

    service = getattr(obj, 'service', None)

    # Cas fréquent : l'objet n'a pas de service direct
    # → on essaie de le récupérer via des relations courantes
    if service is None:
        for attr in ('admission', 'consultation', 'hospitalisation', 'visite'):
            related = getattr(obj, attr, None)
            if related is not None:
                service = getattr(related, 'service', None)
                if service is not None:
                    break

    if service is None:
        # Pas de service trouvé → on refuse par sécurité
        return False

    return user_can_access_service(user, service)


def filter_queryset_by_service(user, queryset):
    """
    Filtre un queryset pour ne garder que les objets
    accessibles via le service scope de l'utilisateur.
    """
    if not user or not user.is_authenticated:
        return queryset.none()

    if user.is_superuser:
        return queryset

    if hasattr(user, 'is_administrator') and user.is_administrator():
        # Les administrateurs voient tout (pour l'instant)
        return queryset

    services = get_user_services(user)
    if not services.exists():
        return queryset.none()

    # On suppose que le modèle a un champ `service`
    # (sinon il faudra adapter par modèle)
    if hasattr(queryset.model, 'service'):
        return queryset.filter(service__in=services)

    # Fallback : essayer les relations courantes
    for field in ('admission__service', 'consultation__service', 'hospitalisation__service'):
        try:
            return queryset.filter(**{f"{field}__in": services})
        except Exception:
            continue

    # Par sécurité
    return queryset.none()


def require_service_access(user, obj):
    """Lève PermissionDenied si l'utilisateur n'a pas accès."""
    if not user_can_access_object(user, obj):
        raise PermissionDenied("Vous n'avez pas accès aux données de ce service.")



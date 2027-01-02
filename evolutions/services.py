# evolutions/services.py — NOUVEAU fichier (ou complétez celui existant)

"""
Services métier spécifiques à l'app evolutions.
"""

from django.db import transaction

from evolutions.models import EvolutionInstance


@transaction.atomic
def creer_evolution_instance_from_template(
    template, cree_par=None, hospitalisation=None, visite=None,
    statut_validation='brouillon', date_heure=None,
):
    """
    Crée une EvolutionInstance à partir d'un EvolutionTemplate,
    puis matérialise la structure (appareils/temps/signes).

    Args:
        template: EvolutionTemplate (obligatoire)
        cree_par: Utilisateur
        hospitalisation: Hospitalisation (optionnel — déduit du template si absent)
        visite: Visite (optionnel)
        statut_validation: 'brouillon' | 'en_attente' | 'valide'
        date_heure: datetime (défaut : maintenant)

    Returns:
        EvolutionInstance créé et matérialisé
    """
    from observations.services import materialiser_evolution
    from django.utils import timezone

    if hospitalisation is None:
        hospitalisation = template.hospitalisation

    instance = EvolutionInstance.objects.create(
        patient=template.patient,
        template=template,
        hospitalisation=hospitalisation,
        visite=visite,
        date_heure=date_heure or timezone.now(),
        cree_par=cree_par,
        statut_validation=statut_validation,
    )
    materialiser_evolution(instance)
    return instance



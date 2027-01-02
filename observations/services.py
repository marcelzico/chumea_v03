# observations/services.py
"""
Services de matérialisation des observations et évolutions.

Reprend le fichier existant + ajouts :
- creer_observation_instance() : crée l'instance + matérialise
- creer_evolution_instance() : idem pour évolution
"""

from django.db import transaction

from observations.models import (
    ObservationAppareilInstance,
    ObservationSigneCocherInstance,
    ObservationSigneCompleterInstance,
    ObservationTempsInstance,
    ObservationInstance,
    ObservationTemplate,
)
from evolutions.models import (
    EvolutionAppareilInstance,
    EvolutionSigneCocherInstance,
    EvolutionSigneCompleterInstance,
    EvolutionTempsInstance,
    EvolutionAppareilTemplate,
    EvolutionSigneCocherTemplate,
    EvolutionSigneCompleterTemplate,
    EvolutionTemplate,
    EvolutionTempsTemplate,
    EvolutionInstance,
)
from observations.models import GabaritTemplate


@transaction.atomic
def materialiser_observation(instance):
    """Idempotent — crée la structure manquante d'une ObservationInstance."""
    template = instance.template

    for app_tpl in template.appareils.all().order_by("ordre"):
        app_inst, _ = ObservationAppareilInstance.objects.get_or_create(
            instance=instance,
            appareil_template=app_tpl,
            defaults={"ordre": app_tpl.ordre},
        )
        for temps_tpl in app_tpl.temps.all().order_by("ordre"):
            temps_inst, _ = ObservationTempsInstance.objects.get_or_create(
                appareil_instance=app_inst,
                temps_template=temps_tpl,
                defaults={"ordre": temps_tpl.ordre},
            )
            for sc_tpl in temps_tpl.signes_cocher.all().order_by("ordre"):
                ObservationSigneCocherInstance.objects.get_or_create(
                    temps_instance=temps_inst,
                    signe_template=sc_tpl,
                )
            for scom_tpl in temps_tpl.signes_completer.all().order_by("ordre"):
                ObservationSigneCompleterInstance.objects.get_or_create(
                    temps_instance=temps_inst,
                    signe_template=scom_tpl,
                    defaults={"unite": scom_tpl.unite or ""},
                )
    return instance


@transaction.atomic
def materialiser_evolution(instance):
    """Idempotent — crée la structure manquante d'une EvolutionInstance."""
    template = instance.template

    for app_tpl in template.appareils.all().order_by("ordre"):
        app_inst, _ = EvolutionAppareilInstance.objects.get_or_create(
            instance=instance,
            appareil_template=app_tpl,
            defaults={"ordre": app_tpl.ordre},
        )
        for temps_tpl in app_tpl.temps.all().order_by("ordre"):
            temps_inst, _ = EvolutionTempsInstance.objects.get_or_create(
                appareil_instance=app_inst,
                temps_template=temps_tpl,
                defaults={"ordre": temps_tpl.ordre},
            )
            for sc_tpl in temps_tpl.signes_cocher.all().order_by("ordre"):
                EvolutionSigneCocherInstance.objects.get_or_create(
                    temps_instance=temps_inst,
                    signe_template=sc_tpl,
                )
            for scom_tpl in temps_tpl.signes_completer.all().order_by("ordre"):
                EvolutionSigneCompleterInstance.objects.get_or_create(
                    temps_instance=temps_inst,
                    signe_template=scom_tpl,
                    defaults={"unite": scom_tpl.unite or ""},
                )
    return instance


@transaction.atomic
def creer_template_evolution_depuis_gabarit(hospitalisation, gabarit=None, nom=None):
    """Idem fichier existant — inchangé."""
    if gabarit is None:
        gabarit = (
            GabaritTemplate.objects
            .filter(est_actif=True, est_par_defaut=True)
            .order_by("categorie", "nom")
            .first()
        )

    if nom is None:
        date_str = hospitalisation.date_heure_entree.strftime("%d/%m/%Y")
        nom = f"Évolution — {date_str}"

    template = EvolutionTemplate.objects.create(
        patient=hospitalisation.patient,
        hospitalisation=hospitalisation,
        nom=nom,
        description="",
        version=1,
        est_actif=True,
        est_par_defaut=False,
    )

    if gabarit:
        for app_g in gabarit.appareils.all().order_by("ordre"):
            app_t = EvolutionAppareilTemplate.objects.create(
                template=template,
                appareil=app_g.appareil,
                ordre=app_g.ordre,
                description=app_g.description,
            )
            for temps_g in app_g.temps.all().order_by("ordre"):
                temps_t = EvolutionTempsTemplate.objects.create(
                    appareil_template=app_t,
                    nom=temps_g.nom,
                    ordre=temps_g.ordre,
                    description=temps_g.description,
                )
                for sc_g in temps_g.signes_cocher.all().order_by("ordre"):
                    EvolutionSigneCocherTemplate.objects.create(
                        temps_template=temps_t,
                        nom=sc_g.nom,
                        ordre=sc_g.ordre,
                        description=sc_g.description,
                    )
                for scom_g in temps_g.signes_completer.all().order_by("ordre"):
                    EvolutionSigneCompleterTemplate.objects.create(
                        temps_template=temps_t,
                        nom=scom_g.nom,
                        type_valeur=scom_g.type_valeur,
                        options=scom_g.options or [],
                        unite=scom_g.unite,
                        valeur_min=scom_g.valeur_min,
                        valeur_max=scom_g.valeur_max,
                        ordre=scom_g.ordre,
                        description=scom_g.description,
                    )
    return template


# =============================================================================
# Helpers d'orchestration (nouveaux)
# =============================================================================
@transaction.atomic
def creer_observation_instance(
    patient, template, cree_par=None,
    visite=None, admission=None, type_observation='consultation',
    statut_validation='brouillon',
):
    """Crée une ObservationInstance + matérialise la structure."""
    instance = ObservationInstance.objects.create(
        patient=patient,
        template=template,
        visite=visite,
        admission=admission,
        type_observation=type_observation,
        cree_par=cree_par,
        statut_validation=statut_validation,
    )
    materialiser_observation(instance)
    return instance


@transaction.atomic
def creer_evolution_instance(
    patient, template, cree_par=None,
    hospitalisation=None, visite=None,
    statut_validation='brouillon',
):
    """Crée une EvolutionInstance + matérialise la structure."""
    instance = EvolutionInstance.objects.create(
        patient=patient,
        template=template,
        hospitalisation=hospitalisation,
        visite=visite,
        cree_par=cree_par,
        statut_validation=statut_validation,
    )
    materialiser_evolution(instance)
    return instance


# observations/services.py — ajout à la fin

@transaction.atomic
def creer_observation_template_depuis_gabarit(service, gabarit=None, nom=None, categorie=None):
    """
    Crée un ObservationTemplate pour un service, copié depuis un
    GabaritTemplate (ou vide si gabarit=None).

    Args:
        service: Service (obligatoire) — le service cible
        gabarit: GabaritTemplate source (optionnel)
        nom: nom du template (optionnel — généré depuis le gabarit ou un défaut)
        categorie: catégorie du template (optionnel — héritée du gabarit)

    Returns:
        ObservationTemplate créé (avec sa structure appareils/temps/signes)

    Exemple :
        >>> from etablissements.models import Service
        >>> from observations.models import GabaritTemplate
        >>> cardio = Service.objects.get(nom='Cardiologie')
        >>> gab = GabaritTemplate.objects.get(nom='Examen cardio standard')
        >>> tpl = creer_observation_template_depuis_gabarit(cardio, gab, nom='Obs. initiale cardio')
    """
    from observations.models import (
        ObservationTemplate,
        ObservationAppareilTemplate,
        ObservationTempsTemplate,
        ObservationSigneCocherTemplate,
        ObservationSigneCompleterTemplate,
    )

    # Nom par défaut
    if nom is None:
        if gabarit:
            nom = f"{gabarit.nom} — {service.nom}"
        else:
            nom = f"Observation initiale — {service.nom}"

    # Catégorie par défaut
    if categorie is None:
        categorie = gabarit.categorie if gabarit else "general"

    # Création du template racine
    template = ObservationTemplate.objects.create(
        service=service,
        nom=nom,
        description=gabarit.description if gabarit else "",
        categorie=categorie,
        version=1,
        est_actif=True,
        est_par_defaut=False,
    )

    # Copie de la structure depuis le gabarit (si fourni)
    if gabarit:
        for app_g in gabarit.appareils.filter(is_deleted=False).order_by("ordre"):
            app_t = ObservationAppareilTemplate.objects.create(
                template=template,
                appareil=app_g.appareil,
                ordre=app_g.ordre,
                description=app_g.description,
            )
            for temps_g in app_g.temps.filter(is_deleted=False).order_by("ordre"):
                temps_t = ObservationTempsTemplate.objects.create(
                    appareil_template=app_t,
                    nom=temps_g.nom,
                    ordre=temps_g.ordre,
                    description=temps_g.description,
                )
                for sc_g in temps_g.signes_cocher.filter(is_deleted=False).order_by("ordre"):
                    ObservationSigneCocherTemplate.objects.create(
                        temps_template=temps_t,
                        nom=sc_g.nom,
                        ordre=sc_g.ordre,
                        description=sc_g.description,
                    )
                for scom_g in temps_g.signes_completer.filter(is_deleted=False).order_by("ordre"):
                    ObservationSigneCompleterTemplate.objects.create(
                        temps_template=temps_t,
                        nom=scom_g.nom,
                        type_valeur=scom_g.type_valeur,
                        options=scom_g.options or [],
                        unite=scom_g.unite,
                        valeur_min=scom_g.valeur_min,
                        valeur_max=scom_g.valeur_max,
                        ordre=scom_g.ordre,
                        description=scom_g.description,
                    )

    return template



# dashboard/views/clinician.py
"""
Tableau de bord clinicien (spec §6).

Point d'entrée de l'univers clinicien :
- Recherche patient (point d'entrée principal)
- Admissions actives dans mes services (dépend de l'app admission)
- Tâches en attente de ma validation
- Patients récents sur lesquels j'ai travaillé

RÈGLE : ce fichier ne contient QUE des vues clinicien.
Aucune vue administrateur ne doit être définie ici (spec §13 règle 1).
"""

from django.views.generic import TemplateView

from permissions.mixins import ClinicianRequiredMixin
from permissions.services import get_user_services
from patients.models import Patient, MedecinReferent


class DashboardClinicianView(ClinicianRequiredMixin, TemplateView):
    template_name = 'dashboard/clinician/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        # --- Services de l'utilisateur ---
        services = get_user_services(user)
        ctx['services_autorises'] = services
        ctx['nb_services'] = services.count()

        # --- Profils actifs (pour l'en-tête) ---
        ctx['profils_actifs'] = list(
            user.profils_actifs()
            .select_related('service')
            .values('profil', 'service__nom')
        )

        # ---- Visites récentes dans mes services ----
        from consultations.models import Visite
        ctx['visites_recentes'] = Visite.objects.filter(
            service__in=services,
            is_deleted=False,
        ).select_related('patient', 'service').order_by('-date', '-heure_debut')[:5]

        # --- Patients dont je suis médecin référent (Couche 4) ---
        ctx['mes_patients_referes'] = (
            Patient.objects
            .filter(
                medecins_referents__medecin=user,
                medecins_referents__actif=True,
                medecins_referents__is_deleted=False,
                is_deleted=False,
            )
            .distinct()
            .order_by('-updated_at')[:10]
        )
        ctx['nb_patients_referes'] = (
            Patient.objects
            .filter(
                medecins_referents__medecin=user,
                medecins_referents__actif=True,
                medecins_referents__is_deleted=False,
                is_deleted=False,
            )
            .distinct()
            .count()
        )

        # --- Placeholders pour futures apps ---
        # Ces clés seront remplies au fur et à mesure :
        ctx['admissions_actives'] = []        # TODO(admission)
        ctx['taches_en_attente'] = []         # TODO(workflow validation)
        ctx['consultations_du_jour'] = []     # TODO(consultation)

        # --- Documents en attente de validation dans mes services ---
        # (uniquement les documents des patients que je peux voir en accès complet)
        from patients.models import DocumentPatient
        from patients.permissions import patient_acces_clinique_complet

        # On ne peut pas filtrer directement par "accès complet" en SQL,
        # on filtre donc les documents en_attente et on vérifie côté Python.
        # Limité aux 50 plus récents pour éviter une requête trop large.
        docs_en_attente = (
            DocumentPatient.objects
            .filter(
                statut_validation='en_attente',
                is_deleted=False,
            )
            .select_related('patient')
            .order_by('-created_at')[:50]
        )
        ctx['documents_a_valider'] = [
            d for d in docs_en_attente
            if patient_acces_clinique_complet(user, d.patient)
        ]

        return ctx


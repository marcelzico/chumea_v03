# dashboard/views/administrator.py

from django.db.models import Count
from django.utils import timezone
from django.views.generic import TemplateView

from permissions.mixins import AdministratorRequiredMixin
from patients.models import Patient
from patients.services.age import age_detaille
from utilisateur.models import Utilisateur, Profil
from dashboard.services import stats


class DashboardAdministratorView(AdministratorRequiredMixin, TemplateView):
    template_name = 'dashboard/administrator/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        # ---- Statistiques de base (inchangé) ----
        ctx['stats'] = {
            'patients_total': Patient.objects.filter(is_deleted=False).count(),
            'patients_ce_mois': Patient.objects.filter(
                is_deleted=False,
                created_at__year=timezone.now().year,
                created_at__month=timezone.now().month,
            ).count(),
            'utilisateurs_actifs': Utilisateur.objects.filter(
                is_active=True, is_deleted=False,
            ).count(),
            'profils_actifs': Profil.objects.filter(
                actif=True, is_deleted=False,
            ).count(),
            'nouveaux_nes_30j': stats.nouveaux_nes_recents(30),
        }

        # ---- Données pour les graphiques ----
        # Chaque liste est passée en JSON au template pour Chart.js
        ctx['chart_patients_par_mois'] = stats.patients_par_mois(12)
        ctx['chart_repartition_genre'] = stats.repartition_genre()
        ctx['chart_tranches_age'] = stats.repartition_tranches_age()
        ctx['chart_top_communes'] = stats.top_communes(10)
        ctx['chart_groupes_sanguins'] = stats.repartition_groupe_sanguin()
        ctx['top_medecins_referents'] = stats.top_medecins_referents(10)

        # ---- Listes existantes (inchangées) ----
        ctx['repartition_profils'] = (
            Profil.objects
            .filter(actif=True, is_deleted=False)
            .values('profil')
            .annotate(total=Count('id'))
            .order_by('-total')[:10]
        )
        ctx['derniers_patients'] = (
            Patient.objects
            .filter(is_deleted=False)
            .order_by('-created_at')[:5]
        )
        ctx['derniers_utilisateurs'] = (
            Utilisateur.objects
            .filter(is_deleted=False)
            .order_by('-created_at')[:5]
        )

        return ctx


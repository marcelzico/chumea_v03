# audit/views/administrator.py
"""
Consultation du journal d'audit dans l'interface admin CHUMEA.

- Liste paginée avec filtres (catégorie, niveau, acteur, période, recherche)
- Détail d'une entrée
"""

from datetime import timedelta

from django.db.models import Q
from django.utils import timezone
from django.views.generic import ListView, DetailView

from permissions.mixins import AdministratorRequiredMixin
from audit.models import AuditLog
from audit.constants import CATEGORIE_CHOICES, NIVEAU_CHOICES


class AuditLogAdministratorListView(AdministratorRequiredMixin, ListView):
    model = AuditLog
    template_name = 'audit/administrator/log_list.html'
    context_object_name = 'logs'
    paginate_by = 50

    def get_queryset(self):
        qs = AuditLog.objects.select_related('acteur').order_by('-timestamp')

        # ---- Filtres ----
        categorie = self.request.GET.get('categorie', '').strip()
        if categorie:
            qs = qs.filter(categorie=categorie)

        niveau = self.request.GET.get('niveau', '').strip()
        if niveau:
            qs = qs.filter(niveau=niveau)

        acteur = self.request.GET.get('acteur', '').strip()
        if acteur:
            qs = qs.filter(
                Q(acteur_email__icontains=acteur)
                | Q(acteur_nom_complet__icontains=acteur)
            )

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(action__icontains=q)
                | Q(cible_libelle__icontains=q)
                | Q(cible_type__icontains=q)
                | Q(acteur_email__icontains=q)
            )

        # ---- Période ----
        periode = self.request.GET.get('periode', '').strip()
        maintenant = timezone.now()
        if periode == '24h':
            qs = qs.filter(timestamp__gte=maintenant - timedelta(hours=24))
        elif periode == '7j':
            qs = qs.filter(timestamp__gte=maintenant - timedelta(days=7))
        elif periode == '30j':
            qs = qs.filter(timestamp__gte=maintenant - timedelta(days=30))

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'categorie': self.request.GET.get('categorie', ''),
            'niveau': self.request.GET.get('niveau', ''),
            'acteur': self.request.GET.get('acteur', ''),
            'q': self.request.GET.get('q', ''),
            'periode': self.request.GET.get('periode', ''),
        }
        ctx['categories_choices'] = CATEGORIE_CHOICES
        ctx['niveaux_choices'] = NIVEAU_CHOICES
        ctx['periodes_choices'] = [
            ('', '— Toute la période —'),
            ('24h', '24 dernières heures'),
            ('7j', '7 derniers jours'),
            ('30j', '30 derniers jours'),
        ]
        ctx['filtres_actifs'] = any(self.request.GET.get(k) for k in
                                    ('categorie', 'niveau', 'acteur', 'q', 'periode'))
        return ctx


class AuditLogAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = AuditLog
    template_name = 'audit/administrator/log_detail.html'
    context_object_name = 'log'



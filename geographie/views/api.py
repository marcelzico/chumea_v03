# geographie/views/api.py
"""
Endpoints API pour la cascade géographique Province → Region → District
→ Commune → Fokontany.

Utilisés par le formulaire patient (admin) et plus tard par d'autres
formulaires (admission, consultation, etc.).

Auth : tout utilisateur authentifié (administrateur ou clinicien).
"""

from django.http import JsonResponse
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin

from geographie.models import Province, Region, District, Commune, Fokontany


class _BaseCascadeView(LoginRequiredMixin, View):
    """Base commune : retourne une liste {id, nom} filtrée par un parent."""

    model = None
    parent_field = None          # ex: 'province'
    parent_param = None          # ex: 'province' (nom du query param)

    def get(self, request):
        parent_pk = request.GET.get(self.parent_param)
        if not parent_pk:
            return JsonResponse({'results': []})

        try:
            qs = self.model.objects.filter(
                is_deleted=False,
                **{f'{self.parent_field}_id': parent_pk},
            ).order_by('nom')
        except (ValueError, TypeError):
            return JsonResponse({'results': []})

        data = [{'id': str(obj.pk), 'nom': obj.nom} for obj in qs]
        return JsonResponse({'results': data})


class RegionsParProvinceView(_BaseCascadeView):
    model = Region
    parent_field = 'province'
    parent_param = 'province'


class DistrictsParRegionView(_BaseCascadeView):
    model = District
    parent_field = 'region'
    parent_param = 'region'


class CommunesParDistrictView(_BaseCascadeView):
    model = Commune
    parent_field = 'district'
    parent_param = 'district'


class FokontanyParCommuneView(_BaseCascadeView):
    model = Fokontany
    parent_field = 'commune'
    parent_param = 'commune'


class ProvincesListView(LoginRequiredMixin, View):
    """Liste complète des provinces (chargée une seule fois au démarrage)."""

    def get(self, request):
        qs = Province.objects.filter(is_deleted=False).order_by('nom')
        data = [{'id': str(obj.pk), 'nom': obj.nom} for obj in qs]
        return JsonResponse({'results': data})


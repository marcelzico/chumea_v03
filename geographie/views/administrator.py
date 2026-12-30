# geographie/views/administrator.py
"""
Vues administrateur pour la géographie.

Approche factorisée : une classe de base `_GeoBase*` gère le CRUD
commun, chaque entité ne définit que ses spécificités (modèle, formulaire,
parent, template, message, garde-fou).
"""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, CreateView, UpdateView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import CATEGORIE_GEOGRAPHIE, NIVEAU_WARNING
from geographie.models import Province, Region, District, Commune, Fokontany
from geographie.forms.administrator import (
    ProvinceForm, RegionForm, DistrictForm, CommuneForm, FokontanyForm,
)


# =============================================================================
# Classe de base — Liste
# =============================================================================
class _GeoListView(AdministratorRequiredMixin, ListView):
    """Liste paginée avec recherche `q` + filtres de parent."""

    paginate_by = 50
    # ---- À surcharger ----
    modele = None
    template_name = None
    context_object_name = 'objets'
    action_prefix = ''          # ex. 'province' → cherchera Q(nom__icontains=q)
    parent_filters = {}         # {'region': ('region_id', 'regions_choices', Region)}
    parent_choices_context = {} # {'regions_choices': (Region, 'region', 'region__nom')}
    search_fields = ['nom', 'code']

    def get_queryset(self):
        qs = self.modele.objects.filter(is_deleted=False)

        # Annotations optionnelles (nb enfants)
        if hasattr(self, 'annotate_count'):
            field, attr = self.annotate_count
            qs = qs.annotate(**{
                attr: Count(field, filter=Q(**{f'{field}__is_deleted': False})),
            })

        # ---- Recherche q ----
        q = (self.request.GET.get('q') or '').strip()
        if q:
            q_obj = Q()
            for champ in self.search_fields:
                q_obj |= Q(**{f'{champ}__icontains': q})
            qs = qs.filter(q_obj)

        # ---- Filtres parent ----
        for param, (lookup, _choices_ctx, _model) in self.parent_filters.items():
            val = (self.request.GET.get(param) or '').strip()
            if val:
                try:
                    qs = qs.filter(**{lookup: val})
                except (ValueError, TypeError):
                    pass

        return qs.order_by('nom')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            **{p: self.request.GET.get(p, '') for p in self.parent_filters.keys()},
        }
        # Peupler les listes pour les <select> de filtre
        for ctx_key, (model, _param, order) in self.parent_choices_context.items():
            ctx[ctx_key] = model.objects.filter(is_deleted=False).order_by(order)
        return ctx


# =============================================================================
# Classe de base — Create / Update
# =============================================================================
class _GeoCreateView(AdministratorRequiredMixin, CreateView):
    """Création avec journalisation d'audit."""
    template_name = None
    success_url = None
    titre = ''
    action_cree = None  # ex. ACTION_PROVINCE_CREE

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=self.action_cree,
            categorie=CATEGORIE_GEOGRAPHIE,
            cible=self.object,
        )
        messages.success(self.request, f"« {self.object.nom} » créé(e).")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = self.titre
        return ctx


class _GeoUpdateView(AdministratorRequiredMixin, UpdateView):
    template_name = None
    success_url = None
    titre = ''
    action_modifie = None

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=self.action_modifie,
            categorie=CATEGORIE_GEOGRAPHIE,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Modification enregistrée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"{self.titre} — {self.object.nom}"
        return ctx


# =============================================================================
# Classe de base — Delete (soft + garde-fou)
# =============================================================================
class _GeoDeleteView(AdministratorRequiredMixin, DeleteView):
    template_name = None
    context_object_name = 'objet'
    success_url = None
    action_supprime = None
    # Sous-requêtes de dépendances : liste de (relation_name, message)
    dependances = []

    def form_valid(self, form):
        obj = self.get_object()

        # Garde-fous
        for rel, msg in self.dependances:
            related_qs = getattr(obj, rel, None)
            if related_qs is not None and related_qs.filter(is_deleted=False).exists():
                messages.error(self.request, msg)
                return redirect(self.success_url)

        obj_pk = str(obj.pk)
        obj_libelle = obj.nom
        obj.is_deleted = True
        obj.save(update_fields=['is_deleted', 'updated_at'])

        log_evenement(
            request=self.request,
            action=self.action_supprime,
            categorie=CATEGORIE_GEOGRAPHIE,
            cible_type=obj.__class__.__name__,
            cible_id=obj_pk,
            cible_libelle=obj_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, f"« {obj_libelle} » supprimé(e).")
        return redirect(self.success_url)


# =============================================================================
# Province
# =============================================================================
from audit.constants import (
    ACTION_PROVINCE_CREE, ACTION_PROVINCE_MODIFIE, ACTION_PROVINCE_SUPPRIME,
    ACTION_REGION_CREE, ACTION_REGION_MODIFIE, ACTION_REGION_SUPPRIME,
    ACTION_DISTRICT_CREE, ACTION_DISTRICT_MODIFIE, ACTION_DISTRICT_SUPPRIME,
    ACTION_COMMUNE_CREE, ACTION_COMMUNE_MODIFIE, ACTION_COMMUNE_SUPPRIME,
    ACTION_FOKONTANY_CREE, ACTION_FOKONTANY_MODIFIE, ACTION_FOKONTANY_SUPPRIME,
)


class ProvinceAdministratorListView(_GeoListView):
    modele = Province
    template_name = 'geographie/administrator/province_list.html'
    context_object_name = 'provinces'
    annotate_count = ('regions', 'nb_regions')
    search_fields = ['nom', 'code']


class ProvinceAdministratorCreateView(_GeoCreateView):
    model = Province
    form_class = ProvinceForm
    template_name = 'geographie/administrator/province_form.html'
    success_url = reverse_lazy('geographie_admin:province_list')
    titre = "Nouvelle province"
    action_cree = ACTION_PROVINCE_CREE


class ProvinceAdministratorUpdateView(_GeoUpdateView):
    model = Province
    form_class = ProvinceForm
    template_name = 'geographie/administrator/province_form.html'
    success_url = reverse_lazy('geographie_admin:province_list')
    titre = "Modifier"
    action_modifie = ACTION_PROVINCE_MODIFIE


class ProvinceAdministratorDeleteView(_GeoDeleteView):
    model = Province
    template_name = 'geographie/administrator/province_confirm_delete.html'
    success_url = reverse_lazy('geographie_admin:province_list')
    action_supprime = ACTION_PROVINCE_SUPPRIME
    dependances = [
        ('regions', "Impossible de supprimer cette province : elle contient des régions actives."),
    ]


# =============================================================================
# Region
# =============================================================================
class RegionAdministratorListView(_GeoListView):
    modele = Region
    template_name = 'geographie/administrator/region_list.html'
    context_object_name = 'regions'
    annotate_count = ('districts', 'nb_districts')
    search_fields = ['nom', 'code', 'province__nom']
    parent_filters = {
        'province': ('province_id', None, None),
    }
    parent_choices_context = {
        'provinces_choices': (Province, 'province', 'nom'),
    }


class RegionAdministratorCreateView(_GeoCreateView):
    model = Region
    form_class = RegionForm
    template_name = 'geographie/administrator/region_form.html'
    success_url = reverse_lazy('geographie_admin:region_list')
    titre = "Nouvelle région"
    action_cree = ACTION_REGION_CREE


class RegionAdministratorUpdateView(_GeoUpdateView):
    model = Region
    form_class = RegionForm
    template_name = 'geographie/administrator/region_form.html'
    success_url = reverse_lazy('geographie_admin:region_list')
    titre = "Modifier"
    action_modifie = ACTION_REGION_MODIFIE


class RegionAdministratorDeleteView(_GeoDeleteView):
    model = Region
    template_name = 'geographie/administrator/region_confirm_delete.html'
    success_url = reverse_lazy('geographie_admin:region_list')
    action_supprime = ACTION_REGION_SUPPRIME
    dependances = [
        ('districts', "Impossible de supprimer cette région : elle contient des districts actifs."),
    ]


# =============================================================================
# District
# =============================================================================
class DistrictAdministratorListView(_GeoListView):
    modele = District
    template_name = 'geographie/administrator/district_list.html'
    context_object_name = 'districts'
    annotate_count = ('communes', 'nb_communes')
    search_fields = ['nom', 'code', 'region__nom', 'region__province__nom']
    parent_filters = {
        'region': ('region_id', None, None),
        'province': ('region__province_id', None, None),
    }
    parent_choices_context = {
        'regions_choices': (Region, 'region', 'nom'),
        'provinces_choices': (Province, 'province', 'nom'),
    }


class DistrictAdministratorCreateView(_GeoCreateView):
    model = District
    form_class = DistrictForm
    template_name = 'geographie/administrator/district_form.html'
    success_url = reverse_lazy('geographie_admin:district_list')
    titre = "Nouveau district"
    action_cree = ACTION_DISTRICT_CREE


class DistrictAdministratorUpdateView(_GeoUpdateView):
    model = District
    form_class = DistrictForm
    template_name = 'geographie/administrator/district_form.html'
    success_url = reverse_lazy('geographie_admin:district_list')
    titre = "Modifier"
    action_modifie = ACTION_DISTRICT_MODIFIE


class DistrictAdministratorDeleteView(_GeoDeleteView):
    model = District
    template_name = 'geographie/administrator/district_confirm_delete.html'
    success_url = reverse_lazy('geographie_admin:district_list')
    action_supprime = ACTION_DISTRICT_SUPPRIME
    dependances = [
        ('communes', "Impossible de supprimer ce district : il contient des communes actives."),
    ]


# =============================================================================
# Commune
# =============================================================================
class CommuneAdministratorListView(_GeoListView):
    modele = Commune
    template_name = 'geographie/administrator/commune_list.html'
    context_object_name = 'communes'
    annotate_count = ('fokontany', 'nb_fokontany')
    search_fields = ['nom', 'code', 'district__nom', 'district__region__nom']
    parent_filters = {
        'district': ('district_id', None, None),
        'region': ('district__region_id', None, None),
        'province': ('district__region__province_id', None, None),
    }
    parent_choices_context = {
        'districts_choices': (District, 'district', 'nom'),
        'regions_choices': (Region, 'region', 'nom'),
        'provinces_choices': (Province, 'province', 'nom'),
    }


class CommuneAdministratorCreateView(_GeoCreateView):
    model = Commune
    form_class = CommuneForm
    template_name = 'geographie/administrator/commune_form.html'
    success_url = reverse_lazy('geographie_admin:commune_list')
    titre = "Nouvelle commune"
    action_cree = ACTION_COMMUNE_CREE


class CommuneAdministratorUpdateView(_GeoUpdateView):
    model = Commune
    form_class = CommuneForm
    template_name = 'geographie/administrator/commune_form.html'
    success_url = reverse_lazy('geographie_admin:commune_list')
    titre = "Modifier"
    action_modifie = ACTION_COMMUNE_MODIFIE


class CommuneAdministratorDeleteView(_GeoDeleteView):
    model = Commune
    template_name = 'geographie/administrator/commune_confirm_delete.html'
    success_url = reverse_lazy('geographie_admin:commune_list')
    action_supprime = ACTION_COMMUNE_SUPPRIME
    dependances = [
        ('fokontany', "Impossible de supprimer cette commune : elle contient des fokontany actifs."),
    ]


# =============================================================================
# Fokontany
# =============================================================================
class FokontanyAdministratorListView(_GeoListView):
    modele = Fokontany
    template_name = 'geographie/administrator/fokontany_list.html'
    context_object_name = 'fokontany_list'
    search_fields = ['nom', 'code', 'commune__nom', 'commune__district__nom']
    parent_filters = {
        'commune': ('commune_id', None, None),
        'district': ('commune__district_id', None, None),
        'region': ('commune__district__region_id', None, None),
    }
    parent_choices_context = {
        'communes_choices': (Commune, 'commune', 'nom'),
        'districts_choices': (District, 'district', 'nom'),
        'regions_choices': (Region, 'region', 'nom'),
    }


class FokontanyAdministratorCreateView(_GeoCreateView):
    model = Fokontany
    form_class = FokontanyForm
    template_name = 'geographie/administrator/fokontany_form.html'
    success_url = reverse_lazy('geographie_admin:fokontany_list')
    titre = "Nouveau fokontany"
    action_cree = ACTION_FOKONTANY_CREE


class FokontanyAdministratorUpdateView(_GeoUpdateView):
    model = Fokontany
    form_class = FokontanyForm
    template_name = 'geographie/administrator/fokontany_form.html'
    success_url = reverse_lazy('geographie_admin:fokontany_list')
    titre = "Modifier"
    action_modifie = ACTION_FOKONTANY_MODIFIE


class FokontanyAdministratorDeleteView(_GeoDeleteView):
    model = Fokontany
    template_name = 'geographie/administrator/fokontany_confirm_delete.html'
    success_url = reverse_lazy('geographie_admin:fokontany_list')
    action_supprime = ACTION_FOKONTANY_SUPPRIME
    dependances = [
        # Un fokontany référencé par un patient ne doit pas être supprimé
        # On délègue le check à une méthode dédiée ci-dessous.
    ]

    def form_valid(self, form):
        obj = self.get_object()
        from patients.models import Patient
        if Patient.objects.filter(fokontany=obj, is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer ce fokontany : des patients y sont rattachés.",
            )
            return redirect(self.success_url)
        return super().form_valid(form)

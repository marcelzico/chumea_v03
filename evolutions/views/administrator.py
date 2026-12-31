# evolutions/views/administrator.py
"""
Vues administrateur pour evolutions.

CRUD complet :
- EvolutionTemplate (liste, détail, création, modification, suppression,
  + sous-éléments appareils / temps / signes)
- EvolutionInstance (liste, détail, validation, suppression)
"""

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import (
    ACTION_EVOLUTION_CREE, ACTION_EVOLUTION_VALIDE, ACTION_EVOLUTION_SUPPRIME,
    CATEGORIE_EVOLUTION, NIVEAU_WARNING,
)
from observations.constants import APPAREIL_CHOICES, TEMPS_CHOICES
from evolutions.models import (
    EvolutionTemplate, EvolutionInstance,
    EvolutionAppareilTemplate, EvolutionTempsTemplate,
    EvolutionSigneCocherTemplate, EvolutionSigneCompleterTemplate,
)
from evolutions.forms.administrator import (
    EvolutionTemplateAdministratorForm,
    EvolutionAppareilTemplateForm,
    EvolutionTempsTemplateForm,
    EvolutionSigneCocherTemplateForm,
    EvolutionSigneCompleterTemplateForm,
    EvolutionInstanceAdministratorForm,
)


# =============================================================================
# EvolutionTemplate — CRUD admin
# =============================================================================
class EvolutionTemplateAdministratorListView(AdministratorRequiredMixin, ListView):
    model = EvolutionTemplate
    template_name = 'evolutions/administrator/template_list.html'
    context_object_name = 'templates'
    paginate_by = 25

    def get_queryset(self):
        qs = EvolutionTemplate.objects.filter(is_deleted=False).select_related(
            'patient', 'hospitalisation',
        ).order_by('-updated_at')
        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(nom__icontains=q)
                | Q(patient__nom__icontains=q)
                | Q(patient__prenom__icontains=q)
                | Q(patient__numero_patient__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {'q': self.request.GET.get('q', '')}
        return ctx


class EvolutionTemplateAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = EvolutionTemplate
    form_class = EvolutionTemplateAdministratorForm
    template_name = 'evolutions/administrator/template_form.html'
    success_url = reverse_lazy('evolutions_admin:template_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_EVOLUTION_CREE,
            categorie=CATEGORIE_EVOLUTION,
            cible=self.object,
        )
        messages.success(self.request, "Template d'évolution créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouveau template d'évolution"
        return ctx


class EvolutionTemplateAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = EvolutionTemplate
    form_class = EvolutionTemplateAdministratorForm
    template_name = 'evolutions/administrator/template_form.html'
    success_url = reverse_lazy('evolutions_admin:template_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Template mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.nom}"
        return ctx


class EvolutionTemplateAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = EvolutionTemplate
    template_name = 'evolutions/administrator/template_detail.html'
    context_object_name = 'template'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['appareils'] = self.object.appareils.filter(
            is_deleted=False,
        ).prefetch_related(
            'temps__signes_cocher', 'temps__signes_completer',
        ).order_by('ordre')
        ctx['appareils_choices'] = APPAREIL_CHOICES
        ctx['temps_choices'] = TEMPS_CHOICES
        return ctx


class EvolutionTemplateAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = EvolutionTemplate
    template_name = 'evolutions/administrator/template_confirm_delete.html'
    context_object_name = 'template'
    success_url = reverse_lazy('evolutions_admin:template_list')

    def form_valid(self, form):
        template = self.get_object()
        if template.instances.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer ce template : des instances y sont liées.",
            )
            return redirect('evolutions_admin:template_detail', pk=template.pk)
        template.is_deleted = True
        template.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Template supprimé.")
        return redirect(self.success_url)


# =============================================================================
# Sous-éléments du template (miroir de observations)
# =============================================================================
class EvolutionAppareilAddView(AdministratorRequiredMixin, View):
    def post(self, request, template_pk):
        template = get_object_or_404(EvolutionTemplate, pk=template_pk, is_deleted=False)
        form = EvolutionAppareilTemplateForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.template = template
            app.save()
            messages.success(request, "Appareil ajouté.")
        else:
            for field, errors in form.errors.items():
                for e in errors:
                    messages.error(request, f"{field}: {e}")
        return redirect('evolutions_admin:template_detail', pk=template.pk)


class EvolutionAppareilDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        app = get_object_or_404(EvolutionAppareilTemplate, pk=pk)
        template_pk = app.template_id
        app.is_deleted = True
        app.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Appareil supprimé.")
        return redirect('evolutions_admin:template_detail', pk=template_pk)


class EvolutionTempsAddView(AdministratorRequiredMixin, View):
    def post(self, request, appareil_pk):
        appareil = get_object_or_404(EvolutionAppareilTemplate, pk=appareil_pk, is_deleted=False)
        form = EvolutionTempsTemplateForm(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            t.appareil_template = appareil
            t.save()
            messages.success(request, "Temps ajouté.")
        return redirect('evolutions_admin:template_detail', pk=appareil.template_id)


class EvolutionTempsDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        t = get_object_or_404(EvolutionTempsTemplate, pk=pk)
        template_pk = t.appareil_template.template_id
        t.is_deleted = True
        t.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Temps supprimé.")
        return redirect('evolutions_admin:template_detail', pk=template_pk)


class EvolutionSigneCocherAddView(AdministratorRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(EvolutionTempsTemplate, pk=temps_pk, is_deleted=False)
        form = EvolutionSigneCocherTemplateForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps_template = temps
            s.save()
            messages.success(request, "Signe à cocher ajouté.")
        return redirect('evolutions_admin:template_detail',
                        pk=temps.appareil_template.template_id)


class EvolutionSigneCompleterAddView(AdministratorRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(EvolutionTempsTemplate, pk=temps_pk, is_deleted=False)
        form = EvolutionSigneCompleterTemplateForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps_template = temps
            s.save()
            messages.success(request, "Signe à compléter ajouté.")
        return redirect('evolutions_admin:template_detail',
                        pk=temps.appareil_template.template_id)


class EvolutionSigneDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, kind, pk):
        if kind == 'cocher':
            s = get_object_or_404(EvolutionSigneCocherTemplate, pk=pk)
            template_pk = s.temps_template.appareil_template.template_id
        else:
            s = get_object_or_404(EvolutionSigneCompleterTemplate, pk=pk)
            template_pk = s.temps_template.appareil_template.template_id
        s.is_deleted = True
        s.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Signe supprimé.")
        return redirect('evolutions_admin:template_detail', pk=template_pk)


# =============================================================================
# EvolutionInstance — liste + validation
# =============================================================================
class EvolutionInstanceAdministratorListView(AdministratorRequiredMixin, ListView):
    model = EvolutionInstance
    template_name = 'evolutions/administrator/instance_list.html'
    context_object_name = 'instances'
    paginate_by = 25

    def get_queryset(self):
        qs = EvolutionInstance.objects.filter(is_deleted=False).select_related(
            'patient', 'template',
        ).order_by('-date_heure')

        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(patient__nom__icontains=q)
                | Q(patient__prenom__icontains=q)
                | Q(patient__numero_patient__icontains=q)
            )
        statut = (self.request.GET.get('statut') or '').strip()
        if statut:
            qs = qs.filter(statut_validation=statut)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'statut': self.request.GET.get('statut', ''),
        }
        return ctx


class EvolutionInstanceAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = EvolutionInstance
    template_name = 'evolutions/administrator/instance_detail.html'
    context_object_name = 'instance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['appareils'] = self.object.appareils.filter(
            is_deleted=False,
        ).prefetch_related(
            'temps__signes_cocher', 'temps__signes_completer',
        ).order_by('ordre')
        return ctx


class EvolutionInstanceAdministratorValiderView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        instance = get_object_or_404(EvolutionInstance, pk=pk, is_deleted=False)
        instance.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_EVOLUTION_VALIDE,
            categorie=CATEGORIE_EVOLUTION,
            cible=instance,
        )
        messages.success(request, "Instance validée.")
        return redirect('evolutions_admin:instance_detail', pk=instance.pk)


class EvolutionInstanceAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = EvolutionInstance
    template_name = 'evolutions/administrator/instance_confirm_delete.html'
    context_object_name = 'instance'
    success_url = reverse_lazy('evolutions_admin:instance_list')

    def form_valid(self, form):
        instance = self.get_object()
        pk = str(instance.pk)
        libelle = str(instance)
        instance.is_deleted = True
        instance.save(update_fields=['is_deleted', 'updated_at'])
        log_evenement(
            request=self.request,
            action=ACTION_EVOLUTION_SUPPRIME,
            categorie=CATEGORIE_EVOLUTION,
            cible_type='EvolutionInstance',
            cible_id=pk,
            cible_libelle=libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Instance supprimée.")
        return redirect(self.success_url)





# observations/views/administrator.py
"""
Vues administrateur pour observations.

Trois familles :
1. ObservationTemplate (paramétrage par service)
2. GabaritTemplate (bibliothèque)
3. ObservationInstance (consultation)
"""

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import (
    ACTION_OBSERVATION_CREE, ACTION_OBSERVATION_VALIDE, ACTION_OBSERVATION_REJETE,
    ACTION_OBSERVATION_SUPPRIME,
    ACTION_OBSERVATION_TEMPLATE_CREE, ACTION_OBSERVATION_TEMPLATE_MODIFIE,
    ACTION_OBSERVATION_TEMPLATE_SUPPRIME,
    ACTION_GABARIT_CREE, ACTION_GABARIT_MODIFIE, ACTION_GABARIT_SUPPRIME,
    CATEGORIE_OBSERVATION, CATEGORIE_GABARIT,
    NIVEAU_WARNING,
)
from observations.models import (
    ObservationInstance, ObservationTemplate, GabaritTemplate,
)
from observations.forms.administrator import (
    ObservationInstanceAdministratorForm, ObservationTemplateForm,
    GabaritTemplateForm,
)


# =============================================================================
# ObservationTemplate — CRUD admin
# =============================================================================
class ObservationTemplateAdministratorListView(AdministratorRequiredMixin, ListView):
    model = ObservationTemplate
    template_name = 'observations/administrator/template_list.html'
    context_object_name = 'templates'
    paginate_by = 25

    def get_queryset(self):
        qs = ObservationTemplate.objects.filter(is_deleted=False).select_related('service')
        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(service__nom__icontains=q))
        service = (self.request.GET.get('service') or '').strip()
        if service:
            qs = qs.filter(service_id=service)
        return qs.order_by('service__nom', 'nom')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from etablissements.models import Service
        ctx['services_choices'] = Service.objects.filter(is_deleted=False).order_by('nom')
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'service': self.request.GET.get('service', ''),
        }
        return ctx


class ObservationTemplateAdministratorCreateView(AdministratorRequiredMixin, View):
    """
    GET  : formulaire — choisir service + gabarit source (optionnel) + nom
    POST : crée le template (copie du gabarit si fourni)
    """
    template_name = 'observations/administrator/template_create.html'

    def get(self, request):
        from etablissements.models import Service
        from observations.models import GabaritTemplate
        services = Service.objects.filter(is_deleted=False).order_by('nom')
        gabarits = GabaritTemplate.objects.filter(
            is_deleted=False, est_actif=True,
        ).order_by('categorie', 'nom')
        return render(request, self.template_name, {
            'services': services,
            'gabarits': gabarits,
        })

    def post(self, request):
        from etablissements.models import Service
        from observations.models import GabaritTemplate
        from observations.services import creer_observation_template_depuis_gabarit

        service_id = request.POST.get('service')
        gabarit_id = request.POST.get('gabarit')
        nom = (request.POST.get('nom') or '').strip()
        categorie = (request.POST.get('categorie') or '').strip() or None

        if not service_id:
            messages.error(request, "Le service est obligatoire.")
            return redirect('observations_admin:template_create')

        try:
            service = Service.objects.get(pk=service_id, is_deleted=False)
        except Service.DoesNotExist:
            messages.error(request, "Service introuvable.")
            return redirect('observations_admin:template_create')

        gabarit = None
        if gabarit_id:
            gabarit = GabaritTemplate.objects.filter(pk=gabarit_id, is_deleted=False).first()

        template = creer_observation_template_depuis_gabarit(
            service=service,
            gabarit=gabarit,
            nom=nom or None,
            categorie=categorie,
        )

        log_evenement(
            request=request,
            action=ACTION_OBSERVATION_TEMPLATE_CREE,
            categorie=CATEGORIE_OBSERVATION,
            cible=template,
            metadata={
                'gabarit_source': gabarit.nom if gabarit else None,
                'service': service.nom,
            },
        )
        messages.success(
            request,
            f"Template « {template.nom} » créé pour {service.nom}"
            + (f" (copié du gabarit « {gabarit.nom} »)." if gabarit else "."),
        )
        return redirect('observations_admin:template_detail', pk=template.pk)


class ObservationTemplateAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = ObservationTemplate
    form_class = ObservationTemplateForm
    template_name = 'observations/administrator/template_form.html'
    success_url = reverse_lazy('observations_admin:template_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_OBSERVATION_TEMPLATE_MODIFIE,
            categorie=CATEGORIE_OBSERVATION,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Template mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.nom}"
        return ctx


class ObservationTemplateAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = ObservationTemplate
    template_name = 'observations/administrator/template_detail.html'
    context_object_name = 'template'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['appareils'] = self.object.appareils.filter(is_deleted=False).order_by('ordre')
        
        from observations.constants import APPAREIL_CHOICES, TEMPS_CHOICES
        ctx['appareils_choices'] = APPAREIL_CHOICES
        ctx['temps_choices'] = TEMPS_CHOICES
        
        return ctx


class ObservationTemplateAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = ObservationTemplate
    template_name = 'observations/administrator/template_confirm_delete.html'
    context_object_name = 'template'
    success_url = reverse_lazy('observations_admin:template_list')

    def form_valid(self, form):
        template = self.get_object()
        if template.instances.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer ce template : des observations y sont liées.",
            )
            return redirect('observations_admin:template_list')
        template.is_deleted = True
        template.save(update_fields=['is_deleted', 'updated_at'])
        log_evenement(
            request=self.request,
            action=ACTION_OBSERVATION_TEMPLATE_SUPPRIME,
            categorie=CATEGORIE_OBSERVATION,
            cible_type='ObservationTemplate',
            cible_id=str(template.pk),
            cible_libelle=template.nom,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Template supprimé.")
        return redirect(self.success_url)


# =============================================================================
# GabaritTemplate — CRUD admin
# =============================================================================
class GabaritAdministratorListView(AdministratorRequiredMixin, ListView):
    model = GabaritTemplate
    template_name = 'observations/administrator/gabarit_list.html'
    context_object_name = 'gabarits'
    paginate_by = 25

    def get_queryset(self):
        qs = GabaritTemplate.objects.filter(is_deleted=False)
        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(description__icontains=q))
        return qs.order_by('categorie', 'nom')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {'q': self.request.GET.get('q', '')}
        return ctx


class GabaritAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = GabaritTemplate
    form_class = GabaritTemplateForm
    template_name = 'observations/administrator/gabarit_form.html'
    success_url = reverse_lazy('observations_admin:gabarit_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_GABARIT_CREE,
            categorie=CATEGORIE_GABARIT,
            cible=self.object,
        )
        messages.success(self.request, "Gabarit créé.")
        return response


class GabaritAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = GabaritTemplate
    template_name = 'observations/administrator/gabarit_detail.html'
    context_object_name = 'gabarit'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['appareils'] = self.object.appareils.filter(is_deleted=False).order_by('ordre')
        return ctx


class GabaritAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = GabaritTemplate
    form_class = GabaritTemplateForm
    template_name = 'observations/administrator/gabarit_form.html'
    success_url = reverse_lazy('observations_admin:gabarit_list')


class GabaritAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = GabaritTemplate
    template_name = 'observations/administrator/gabarit_confirm_delete.html'
    context_object_name = 'gabarit'
    success_url = reverse_lazy('observations_admin:gabarit_list')

    def form_valid(self, form):
        gabarit = self.get_object()
        gabarit.is_deleted = True
        gabarit.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Gabarit supprimé.")
        return redirect(self.success_url)


# =============================================================================
# ObservationInstance — liste + validation
# =============================================================================
class ObservationInstanceAdministratorListView(AdministratorRequiredMixin, ListView):
    model = ObservationInstance
    template_name = 'observations/administrator/instance_list.html'
    context_object_name = 'instances'
    paginate_by = 25

    def get_queryset(self):
        qs = ObservationInstance.objects.filter(is_deleted=False).select_related(
            'patient', 'template__service',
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


class ObservationInstanceAdministratorValiderView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        instance = get_object_or_404(ObservationInstance, pk=pk, is_deleted=False)
        instance.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_OBSERVATION_VALIDE,
            categorie=CATEGORIE_OBSERVATION,
            cible=instance,
        )
        messages.success(request, "Observation validée.")
        return redirect('observations_admin:instance_detail', pk=instance.pk)


class ObservationInstanceAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = ObservationInstance
    template_name = 'observations/administrator/instance_detail.html'
    context_object_name = 'instance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['appareils'] = self.object.appareils.filter(is_deleted=False).order_by('ordre')
        return ctx


class ObservationInstanceAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = ObservationInstance
    template_name = 'observations/administrator/instance_confirm_delete.html'
    context_object_name = 'instance'
    success_url = reverse_lazy('observations_admin:instance_list')

    def form_valid(self, form):
        instance = self.get_object()
        instance.is_deleted = True
        instance.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Observation supprimée.")
        return redirect(self.success_url)




# observations/views/administrator.py — ajout à la fin

from observations.forms.administrator import (
    AddAppareilToObservationTemplateForm,
    AddTempsToObservationAppareilForm,
    AddSigneCocherToObservationTempsForm,
    AddSigneCompleterToObservationTempsForm,
    AddAppareilToGabaritForm,
    AddTempsToGabaritAppareilForm,
    AddSigneCocherToGabaritTempsForm,
    AddSigneCompleterToGabaritTempsForm,
)
from observations.models import (
    ObservationAppareilTemplate,
    ObservationTempsTemplate,
    ObservationSigneCocherTemplate,
    ObservationSigneCompleterTemplate,
    GabaritAppareil,
    GabaritTemps,
    GabaritSigneCocher,
    GabaritSigneCompleter,
)


# =============================================================================
# Sous-éléments ObservationTemplate
# =============================================================================
class ObservationAppareilAddView(AdministratorRequiredMixin, View):
    def post(self, request, template_pk):
        template = get_object_or_404(ObservationTemplate, pk=template_pk, is_deleted=False)
        form = AddAppareilToObservationTemplateForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.template = template
            app.save()
            messages.success(request, "Appareil ajouté.")
        else:
            for field, errors in form.errors.items():
                for e in errors:
                    messages.error(request, f"{field}: {e}")
        return redirect('observations_admin:template_detail', pk=template.pk)


class ObservationAppareilDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        app = get_object_or_404(ObservationAppareilTemplate, pk=pk)
        template_pk = app.template_id
        app.is_deleted = True
        app.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Appareil supprimé.")
        return redirect('observations_admin:template_detail', pk=template_pk)


class ObservationTempsAddView(AdministratorRequiredMixin, View):
    def post(self, request, appareil_pk):
        appareil = get_object_or_404(ObservationAppareilTemplate, pk=appareil_pk, is_deleted=False)
        form = AddTempsToObservationAppareilForm(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            t.appareil_template = appareil
            t.save()
            messages.success(request, "Temps ajouté.")
        else:
            for field, errors in form.errors.items():
                for e in errors:
                    messages.error(request, f"{field}: {e}")
        return redirect('observations_admin:template_detail', pk=appareil.template_id)


class ObservationTempsDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        t = get_object_or_404(ObservationTempsTemplate, pk=pk)
        template_pk = t.appareil_template.template_id
        t.is_deleted = True
        t.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Temps supprimé.")
        return redirect('observations_admin:template_detail', pk=template_pk)


class ObservationSigneCocherAddView(AdministratorRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(ObservationTempsTemplate, pk=temps_pk, is_deleted=False)
        form = AddSigneCocherToObservationTempsForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps_template = temps
            s.save()
            messages.success(request, "Signe à cocher ajouté.")
        else:
            for field, errors in form.errors.items():
                for e in errors:
                    messages.error(request, f"{field}: {e}")
        return redirect('observations_admin:template_detail',
                        pk=temps.appareil_template.template_id)


class ObservationSigneCompleterAddView(AdministratorRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(ObservationTempsTemplate, pk=temps_pk, is_deleted=False)
        form = AddSigneCompleterToObservationTempsForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps_template = temps
            s.save()
            messages.success(request, "Signe à compléter ajouté.")
        else:
            for field, errors in form.errors.items():
                for e in errors:
                    messages.error(request, f"{field}: {e}")
        return redirect('observations_admin:template_detail',
                        pk=temps.appareil_template.template_id)


class ObservationSigneDeleteView(AdministratorRequiredMixin, View):
    """Supprime un signe (à cocher ou à compléter) - détecte le type."""
    def post(self, request, kind, pk):
        if kind == 'cocher':
            s = get_object_or_404(ObservationSigneCocherTemplate, pk=pk)
            template_pk = s.temps_template.appareil_template.template_id
        else:
            s = get_object_or_404(ObservationSigneCompleterTemplate, pk=pk)
            template_pk = s.temps_template.appareil_template.template_id
        s.is_deleted = True
        s.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Signe supprimé.")
        return redirect('observations_admin:template_detail', pk=template_pk)


# =============================================================================
# Sous-éléments GabaritTemplate (miroir)
# =============================================================================
class GabaritAppareilAddView(AdministratorRequiredMixin, View):
    def post(self, request, gabarit_pk):
        gabarit = get_object_or_404(GabaritTemplate, pk=gabarit_pk, is_deleted=False)
        form = AddAppareilToGabaritForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.gabarit = gabarit
            app.save()
            messages.success(request, "Appareil ajouté.")
        return redirect('observations_admin:gabarit_detail', pk=gabarit.pk)


class GabaritAppareilDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        app = get_object_or_404(GabaritAppareil, pk=pk)
        gabarit_pk = app.gabarit_id
        app.is_deleted = True
        app.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Appareil supprimé.")
        return redirect('observations_admin:gabarit_detail', pk=gabarit_pk)


class GabaritTempsAddView(AdministratorRequiredMixin, View):
    def post(self, request, appareil_pk):
        appareil = get_object_or_404(GabaritAppareil, pk=appareil_pk, is_deleted=False)
        form = AddTempsToGabaritAppareilForm(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            t.appareil = appareil
            t.save()
            messages.success(request, "Temps ajouté.")
        return redirect('observations_admin:gabarit_detail', pk=appareil.gabarit_id)


class GabaritTempsDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        t = get_object_or_404(GabaritTemps, pk=pk)
        gabarit_pk = t.appareil.gabarit_id
        t.is_deleted = True
        t.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Temps supprimé.")
        return redirect('observations_admin:gabarit_detail', pk=gabarit_pk)


class GabaritSigneCocherAddView(AdministratorRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(GabaritTemps, pk=temps_pk, is_deleted=False)
        form = AddSigneCocherToGabaritTempsForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps = temps
            s.save()
            messages.success(request, "Signe à cocher ajouté.")
        return redirect('observations_admin:gabarit_detail', pk=temps.appareil.gabarit_id)


class GabaritSigneCompleterAddView(AdministratorRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(GabaritTemps, pk=temps_pk, is_deleted=False)
        form = AddSigneCompleterToGabaritTempsForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps = temps
            s.save()
            messages.success(request, "Signe à compléter ajouté.")
        return redirect('observations_admin:gabarit_detail', pk=temps.appareil.gabarit_id)


class GabaritSigneDeleteView(AdministratorRequiredMixin, View):
    def post(self, request, kind, pk):
        if kind == 'cocher':
            s = get_object_or_404(GabaritSigneCocher, pk=pk)
            gabarit_pk = s.temps.appareil.gabarit_id
        else:
            s = get_object_or_404(GabaritSigneCompleter, pk=pk)
            gabarit_pk = s.temps.appareil.gabarit_id
        s.is_deleted = True
        s.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Signe supprimé.")
        return redirect('observations_admin:gabarit_detail', pk=gabarit_pk)






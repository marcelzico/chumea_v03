# evolutions/views/clinician.py
"""
Vues clinicien pour les évolutions.
"""
from permissions.services import get_user_services
from evolutions.permissions import user_can_creer_template_evolution
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, DetailView, ListView
from django.db.models import Q
from permissions.mixins import ClinicianRequiredMixin, ClinicianPatientContextMixin
from patients.models import Patient
from patients.permissions import patient_acces_clinique_complet
from audit.services import log_evenement
from audit.constants import (
    ACTION_EVOLUTION_CREE, ACTION_EVOLUTION_MODIFIE,
    ACTION_EVOLUTION_VALIDE, ACTION_EVOLUTION_REJETE,
    CATEGORIE_EVOLUTION, NIVEAU_WARNING,
)
from observations.permissions import (
    user_can_access_observation as user_can_access_evolution,
    user_can_valider_observation as user_can_valider_evolution,
    user_can_modifier_observation as user_can_modifier_evolution,
)
from observations.services import (
    materialiser_evolution,
    creer_evolution_instance,
    creer_template_evolution_depuis_gabarit,
)
from evolutions.models import EvolutionInstance, EvolutionTemplate
from evolutions.forms.clinician import (
    EvolutionInstanceClinicianForm,
    EvolutionSaisieSignesForm,
)


from evolutions.forms.administrator import (
    EvolutionAppareilTemplateForm,
    EvolutionTempsTemplateForm,
    EvolutionSigneCocherTemplateForm,
    EvolutionSigneCompleterTemplateForm,
)
from evolutions.models import (
    EvolutionAppareilTemplate,
    EvolutionTempsTemplate,
    EvolutionSigneCocherTemplate,
    EvolutionSigneCompleterTemplate,
)
from observations.constants import APPAREIL_CHOICES, TEMPS_CHOICES



class EvolutionInstanceClinicianCreateView(
    ClinicianRequiredMixin, ClinicianPatientContextMixin, CreateView,
):
    """Créer une instance d'évolution depuis une hospitalisation."""
    model = EvolutionInstance
    form_class = EvolutionInstanceClinicianForm
    template_name = 'evolutions/clinician/instance_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.hospitalisation = None
        hosp_pk = kwargs.get('hospitalisation_pk')
        if hosp_pk:
            from parcours.models import Hospitalisation
            self.hospitalisation = get_object_or_404(Hospitalisation, pk=hosp_pk)
            patient = self.hospitalisation.admission.patient
        else:
            patient = get_object_or_404(Patient, pk=kwargs['patient_pk'])
        if not patient_acces_clinique_complet(request.user, patient):
            raise PermissionDenied
        self.patient_obj = patient
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['hospitalisation'] = self.hospitalisation
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        statut = 'en_attente' if user.is_under_supervision() else 'valide'
        instance = creer_evolution_instance(
            patient=self.patient_obj,
            template=form.cleaned_data['template'],
            cree_par=user,
            hospitalisation=self.hospitalisation,
            statut_validation=statut,
        )
        for field in ('date_heure', 'statut', 'conclusion'):
            if field in form.cleaned_data:
                setattr(instance, field, form.cleaned_data[field])
        instance.save()

        log_evenement(
            request=self.request,
            action=ACTION_EVOLUTION_CREE,
            categorie=CATEGORIE_EVOLUTION,
            cible=instance,
        )
        messages.success(self.request, "Évolution créée.")
        return redirect('evolutions_clinician:instance_detail', pk=instance.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient'] = self.patient_obj
        ctx['hospitalisation'] = self.hospitalisation
        ctx['titre'] = "Nouvelle évolution"
        return ctx


class EvolutionInstanceClinicianDetailView(ClinicianRequiredMixin, DetailView):
    model = EvolutionInstance
    template_name = 'evolutions/clinician/instance_detail.html'
    context_object_name = 'instance'

    def get_object(self, queryset=None):
        instance = get_object_or_404(EvolutionInstance, pk=self.kwargs['pk'])
        if not user_can_access_evolution(self.request.user, instance):
            raise PermissionDenied
        materialiser_evolution(instance)
        return instance

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['peut_valider'] = user_can_valider_evolution(self.request.user, self.object)
        ctx['peut_modifier'] = user_can_modifier_evolution(self.request.user, self.object)
        ctx['appareils'] = self.object.appareils.filter(is_deleted=False).order_by('ordre')
        return ctx


class EvolutionInstanceClinicianSaisieView(ClinicianRequiredMixin, View):
    """Saisie des signes d'une évolution."""
    template_name = 'evolutions/clinician/instance_saisie.html'

    def get(self, request, pk):
        instance = get_object_or_404(EvolutionInstance, pk=pk)
        if not user_can_access_evolution(request.user, instance):
            raise PermissionDenied
        if not user_can_modifier_evolution(request.user, instance):
            messages.warning(request, "Vous ne pouvez pas modifier cette évolution.")
            return redirect('evolutions_clinician:instance_detail', pk=instance.pk)
        materialiser_evolution(instance)
        form = EvolutionSaisieSignesForm(
            instance=instance, initial={'conclusion': instance.conclusion},
        )
        return render(request, self.template_name, {
            'instance': instance, 'form': form,
        })

    def post(self, request, pk):
        instance = get_object_or_404(EvolutionInstance, pk=pk)
        if not user_can_access_evolution(request.user, instance):
            raise PermissionDenied
        if not user_can_modifier_evolution(request.user, instance):
            raise PermissionDenied
        form = EvolutionSaisieSignesForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            log_evenement(
                request=request,
                action=ACTION_EVOLUTION_MODIFIE,
                categorie=CATEGORIE_EVOLUTION,
                cible=instance,
            )
            messages.success(request, "Saisie enregistrée.")
            return redirect('evolutions_clinician:instance_detail', pk=instance.pk)
        return render(request, self.template_name, {
            'instance': instance, 'form': form,
        })


class EvolutionInstanceClinicianValiderView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        instance = get_object_or_404(EvolutionInstance, pk=pk)
        if not user_can_valider_evolution(request.user, instance):
            raise PermissionDenied
        instance.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_EVOLUTION_VALIDE,
            categorie=CATEGORIE_EVOLUTION,
            cible=instance,
        )
        messages.success(request, "Évolution validée.")
        return redirect('evolutions_clinician:instance_detail', pk=instance.pk)


class EvolutionInstanceClinicianRejeterView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        instance = get_object_or_404(EvolutionInstance, pk=pk)
        if not user_can_valider_evolution(request.user, instance):
            raise PermissionDenied
        motif = request.POST.get('motif', '').strip()
        if not motif:
            messages.error(request, "Un motif de rejet est obligatoire.")
            return redirect('evolutions_clinician:instance_detail', pk=instance.pk)
        instance.rejeter(request.user, motif)
        log_evenement(
            request=request,
            action=ACTION_EVOLUTION_REJETE,
            categorie=CATEGORIE_EVOLUTION,
            cible=instance,
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, "Évolution rejetée.")
        return redirect('evolutions_clinician:instance_detail', pk=instance.pk)


class EvolutionTemplateCreateFromGabaritView(ClinicianRequiredMixin, View):
    """GET : affiche le formulaire de sélection du gabarit.
    POST : crée le template + redirige vers la création d'instance."""
    template_name = 'evolutions/clinician/template_create.html'

    def get(self, request, hospitalisation_pk):
        from parcours.models import Hospitalisation
        from observations.models import GabaritTemplate
        hospitalisation = get_object_or_404(Hospitalisation, pk=hospitalisation_pk)
        if not user_can_creer_template_evolution(request.user, hospitalisation):
            raise PermissionDenied
        gabarits = GabaritTemplate.objects.filter(
            is_deleted=False, est_actif=True,
        ).order_by('categorie', 'nom')
        return render(request, self.template_name, {
            'hospitalisation': hospitalisation,
            'patient': hospitalisation.admission.patient,
            'gabarits': gabarits,
        })

    def post(self, request, hospitalisation_pk):
        from parcours.models import Hospitalisation
        from observations.models import GabaritTemplate
        from evolutions.services import creer_evolution_instance_from_template

        hospitalisation = get_object_or_404(Hospitalisation, pk=hospitalisation_pk)
        if not user_can_creer_template_evolution(request.user, hospitalisation):
            raise PermissionDenied
        gabarit_pk = request.POST.get('gabarit')
        gabarit = None
        if gabarit_pk:
            gabarit = get_object_or_404(GabaritTemplate, pk=gabarit_pk, is_deleted=False)

        # Créer le template
        template = creer_template_evolution_depuis_gabarit(
            hospitalisation=hospitalisation, gabarit=gabarit,
        )
        messages.success(request, f"Template d'évolution « {template.nom} » créé.")

        # ⚠️ Créer automatiquement une instance J0
        statut = 'en_attente' if request.user.is_under_supervision() else 'valide'
        instance = creer_evolution_instance_from_template(
            template=template,
            cree_par=request.user,
            hospitalisation=hospitalisation,
            statut_validation=statut,
        )
        messages.success(request, "Une première évolution (J0) a été créée. Saisissez-la maintenant.")
        return redirect('evolutions_clinician:instance_saisie', pk=instance.pk)


class EvolutionInstanceClinicianListView(ClinicianRequiredMixin, ListView):
    """Liste des évolutions accessibles à l'utilisateur (via services)."""
    model = EvolutionInstance
    template_name = 'evolutions/clinician/instance_list.html'
    context_object_name = 'instances'
    paginate_by = 25

    def get_queryset(self):
        services = get_user_services(self.request.user)
        return EvolutionInstance.objects.filter(
            is_deleted=False,
        ).filter(
            Q(hospitalisation__admission__service__in=services)
            | Q(visite__service__in=services)
        ).select_related(
            'patient', 'template', 'hospitalisation',
        ).distinct().order_by('-date_heure')


class EvolutionTemplateClinicianListView(ClinicianRequiredMixin, ListView):
    """Liste des templates d'évolution des patients accessibles."""
    model = EvolutionTemplate
    template_name = 'evolutions/clinician/template_list.html'
    context_object_name = 'templates'
    paginate_by = 25

    def get_queryset(self):
        services = get_user_services(self.request.user)
        return EvolutionTemplate.objects.filter(
            is_deleted=False,
        ).filter(
            Q(hospitalisation__admission__service__in=services)
            | Q(patient__admissions__service__in=services)
        ).select_related('patient', 'hospitalisation').distinct().order_by('-updated_at')



# =============================================================================
# Personnalisation du template par le médecin
# =============================================================================
class EvolutionTemplateClinicianDetailView(ClinicianRequiredMixin, DetailView):
    """
    Vue de personnalisation du template d'évolution pour le médecin.

    Le médecin voit la structure du template (appareils/temps/signes) et
    peut :
    - ajouter un appareil
    - supprimer un appareil
    - ajouter un temps dans un appareil
    - supprimer un temps
    - ajouter un signe (à cocher / à compléter) dans un temps
    - supprimer un signe

    Toutes les opérations sont journalisées et limitées aux médecins
    ayant accès au patient.
    """
    model = EvolutionTemplate
    template_name = 'evolutions/clinician/template_detail.html'
    context_object_name = 'template'

    def get_object(self, queryset=None):
        template = get_object_or_404(EvolutionTemplate, pk=self.kwargs['pk'])
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(self.request.user, template.patient):
            raise PermissionDenied
        return template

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


class EvolutionAppareilClinicianAddView(ClinicianRequiredMixin, View):
    def post(self, request, template_pk):
        template = get_object_or_404(EvolutionTemplate, pk=template_pk)
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        form = EvolutionAppareilTemplateForm(request.POST)
        if form.is_valid():
            app = form.save(commit=False)
            app.template = template
            app.save()
            messages.success(request, "Appareil ajouté.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)


class EvolutionAppareilClinicianDeleteView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        app = get_object_or_404(EvolutionAppareilTemplate, pk=pk)
        template = app.template
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        app.is_deleted = True
        app.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Appareil supprimé.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)


class EvolutionTempsClinicianAddView(ClinicianRequiredMixin, View):
    def post(self, request, appareil_pk):
        appareil = get_object_or_404(EvolutionAppareilTemplate, pk=appareil_pk)
        template = appareil.template
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        form = EvolutionTempsTemplateForm(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            t.appareil_template = appareil
            t.save()
            messages.success(request, "Temps ajouté.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)


class EvolutionTempsClinicianDeleteView(ClinicianRequiredMixin, View):
    def post(self, request, pk):
        t = get_object_or_404(EvolutionTempsTemplate, pk=pk)
        template = t.appareil_template.template
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        t.is_deleted = True
        t.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Temps supprimé.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)


class EvolutionSigneCocherClinicianAddView(ClinicianRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(EvolutionTempsTemplate, pk=temps_pk)
        template = temps.appareil_template.template
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        form = EvolutionSigneCocherTemplateForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps_template = temps
            s.save()
            messages.success(request, "Signe à cocher ajouté.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)


class EvolutionSigneCompleterClinicianAddView(ClinicianRequiredMixin, View):
    def post(self, request, temps_pk):
        temps = get_object_or_404(EvolutionTempsTemplate, pk=temps_pk)
        template = temps.appareil_template.template
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        form = EvolutionSigneCompleterTemplateForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.temps_template = temps
            s.save()
            messages.success(request, "Signe à compléter ajouté.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)


class EvolutionSigneClinicianDeleteView(ClinicianRequiredMixin, View):
    def post(self, request, kind, pk):
        if kind == 'cocher':
            s = get_object_or_404(EvolutionSigneCocherTemplate, pk=pk)
            template = s.temps_template.appareil_template.template
        else:
            s = get_object_or_404(EvolutionSigneCompleterTemplate, pk=pk)
            template = s.temps_template.appareil_template.template
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied
        s.is_deleted = True
        s.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(request, "Signe supprimé.")
        return redirect('evolutions_clinician:template_detail', pk=template.pk)



class EvolutionInstanceClinicianCreateFromTemplateView(ClinicianRequiredMixin, View):
    """
    Crée une nouvelle EvolutionInstance quotidienne à partir du template
    déjà existant pour une hospitalisation.

    Flux : depuis la page `template_detail`, cliquer « Nouvelle évolution ».
    Le template est déjà choisi → pas de formulaire, création directe.
    """

    def post(self, request, template_pk):
        from evolutions.services import creer_evolution_instance_from_template
        template = get_object_or_404(EvolutionTemplate, pk=template_pk)
        from patients.permissions import patient_acces_clinique_complet
        if not patient_acces_clinique_complet(request.user, template.patient):
            raise PermissionDenied

        statut = 'en_attente' if request.user.is_under_supervision() else 'valide'
        instance = creer_evolution_instance_from_template(
            template=template,
            cree_par=request.user,
            hospitalisation=template.hospitalisation,
            statut_validation=statut,
        )
        log_evenement(
            request=request,
            action=ACTION_EVOLUTION_CREE,
            categorie=CATEGORIE_EVOLUTION,
            cible=instance,
            metadata={'template': template.nom, 'quotidien': True},
        )
        messages.success(
            request,
            "Nouvelle évolution créée. Saisissez les signes.",
        )
        return redirect('evolutions_clinician:instance_saisie', pk=instance.pk)


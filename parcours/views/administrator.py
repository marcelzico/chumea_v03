# parcours/views/administrator.py
"""
Vues administrateur — CRUD complet, champ `patient` visible.
"""

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import (
    ACTION_ATU_CREE, ACTION_ATU_MODIFIE, ACTION_ATU_CLOTURE, ACTION_ATU_SUPPRIME,
    ACTION_ADMISSION_CREE, ACTION_ADMISSION_MODIFIE, ACTION_ADMISSION_VALIDE,
    ACTION_ADMISSION_ANNULE, ACTION_ADMISSION_SUPPRIME,
    ACTION_HOSPITALISATION_CREE, ACTION_HOSPITALISATION_SORTIE,
    ACTION_MOUVEMENT_CREE,
    ACTION_SORTIE_CREE,
    ACTION_DECES_CREE, ACTION_DECES_MODIFIE, ACTION_DECES_SUPPRIME,
    CATEGORIE_PARCOURS, NIVEAU_INFO, NIVEAU_WARNING,
)
from parcours.models import (
    EpisodeATU, Admission, Hospitalisation, MouvementPatient, Sortie, Deces,
)
from parcours.forms.administrator import (
    EpisodeATUAdministratorForm, AdmissionAdministratorForm,
    HospitalisationAdministratorForm, MouvementAdministratorForm,
    SortieAdministratorForm, DecesAdministratorForm,
)


# =============================================================================
# Épisodes ATU
# =============================================================================
class EpisodeATUAdministratorListView(AdministratorRequiredMixin, ListView):
    model = EpisodeATU
    template_name = 'parcours/administrator/atu_list.html'
    context_object_name = 'episodes'
    paginate_by = 25

    def get_queryset(self):
        qs = EpisodeATU.objects.filter(is_deleted=False).select_related(
            'visite__patient',
        ).order_by('-date_heure_arrivee')

        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(visite__patient__nom__icontains=q)
                | Q(visite__patient__prenom__icontains=q)
                | Q(visite__patient__numero_patient__icontains=q)
            )

        statut = (self.request.GET.get('statut') or '').strip()
        if statut:
            qs = qs.filter(statut_episode=statut)

        triage = (self.request.GET.get('triage') or '').strip()
        if triage:
            qs = qs.filter(triage=triage)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'statut': self.request.GET.get('statut', ''),
            'triage': self.request.GET.get('triage', ''),
        }
        from parcours import constants
        ctx['statuts_choices'] = constants.STATUT_EPISODE_CHOICES
        ctx['triages_choices'] = constants.TRIAGE_CHOICES
        return ctx


class EpisodeATUAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = EpisodeATU
    form_class = EpisodeATUAdministratorForm
    template_name = 'parcours/administrator/atu_form.html'
    success_url = reverse_lazy('parcours_admin:atu_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_ATU_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Épisode ATU créé.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvel épisode ATU"
        return ctx


class EpisodeATUAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = EpisodeATU
    form_class = EpisodeATUAdministratorForm
    template_name = 'parcours/administrator/atu_form.html'
    success_url = reverse_lazy('parcours_admin:atu_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_ATU_MODIFIE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Épisode ATU mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier l'épisode {self.object.pk}"
        return ctx


class EpisodeATUAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = EpisodeATU
    template_name = 'parcours/administrator/atu_detail.html'
    context_object_name = 'episode'


class EpisodeATUAdministratorClotureView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        episode = get_object_or_404(EpisodeATU, pk=pk, is_deleted=False)
        episode.clore()
        log_evenement(
            request=request,
            action=ACTION_ATU_CLOTURE,
            categorie=CATEGORIE_PARCOURS,
            cible=episode,
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, "Épisode ATU clôturé.")
        return redirect('parcours_admin:atu_detail', pk=episode.pk)


class EpisodeATUAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = EpisodeATU
    template_name = 'parcours/administrator/atu_confirm_delete.html'
    context_object_name = 'episode'
    success_url = reverse_lazy('parcours_admin:atu_list')

    def form_valid(self, form):
        episode = self.get_object()
        if episode.admissions.filter(is_deleted=False).exists():
            messages.error(
                self.request,
                "Impossible de supprimer cet épisode : une admission y est liée.",
            )
            return redirect('parcours_admin:atu_list')
        pk = str(episode.pk)
        libelle = str(episode)
        episode.is_deleted = True
        episode.save(update_fields=['is_deleted', 'updated_at'])
        log_evenement(
            request=self.request,
            action=ACTION_ATU_SUPPRIME,
            categorie=CATEGORIE_PARCOURS,
            cible_type='EpisodeATU',
            cible_id=pk,
            cible_libelle=libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Épisode ATU supprimé.")
        return redirect(self.success_url)


# =============================================================================
# Admissions
# =============================================================================
class AdmissionAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Admission
    template_name = 'parcours/administrator/admission_list.html'
    context_object_name = 'admissions'
    paginate_by = 25

    def get_queryset(self):
        qs = Admission.objects.filter(is_deleted=False).select_related(
            'patient', 'service', 'unite', 'chambre', 'lit',
        ).order_by('-date_heure_admission')

        q = (self.request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(
                Q(numero_admission__icontains=q)
                | Q(patient__nom__icontains=q)
                | Q(patient__prenom__icontains=q)
                | Q(patient__numero_patient__icontains=q)
            )

        statut = (self.request.GET.get('statut') or '').strip()
        if statut:
            qs = qs.filter(statut=statut)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {
            'q': self.request.GET.get('q', ''),
            'statut': self.request.GET.get('statut', ''),
        }
        from parcours import constants
        ctx['statuts_choices'] = constants.STATUT_ADMISSION_CHOICES
        return ctx


class AdmissionAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Admission
    form_class = AdmissionAdministratorForm
    template_name = 'parcours/administrator/admission_form.html'
    success_url = reverse_lazy('parcours_admin:admission_list')

    def form_valid(self, form):
        form.instance.id_utilisateur_enregistreur = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_ADMISSION_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            metadata={'numero_admission': self.object.numero_admission},
        )
        messages.success(self.request, f"Admission {self.object.numero_admission} créée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle admission"
        return ctx


class AdmissionAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Admission
    form_class = AdmissionAdministratorForm
    template_name = 'parcours/administrator/admission_form.html'
    success_url = reverse_lazy('parcours_admin:admission_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_ADMISSION_MODIFIE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Admission mise à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier {self.object.numero_admission}"
        return ctx


class AdmissionAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = Admission
    template_name = 'parcours/administrator/admission_detail.html'
    context_object_name = 'admission'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['hospitalisations'] = self.object.hospitalisations.filter(is_deleted=False)
        ctx['mouvements'] = MouvementPatient.objects.filter(
            admission=self.object, is_deleted=False,
        ).order_by('-date_heure')
        ctx['sorties'] = self.object.sorties.filter(is_deleted=False)
        return ctx


class AdmissionAdministratorValiderView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        admission = get_object_or_404(Admission, pk=pk, is_deleted=False)
        admission.valider(request.user)
        log_evenement(
            request=request,
            action=ACTION_ADMISSION_VALIDE,
            categorie=CATEGORIE_PARCOURS,
            cible=admission,
        )
        messages.success(request, f"Admission {admission.numero_admission} validée.")
        return redirect('parcours_admin:admission_detail', pk=admission.pk)


class AdmissionAdministratorAnnulerView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        admission = get_object_or_404(Admission, pk=pk, is_deleted=False)
        admission.annuler(request.user)
        log_evenement(
            request=request,
            action=ACTION_ADMISSION_ANNULE,
            categorie=CATEGORIE_PARCOURS,
            cible=admission,
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, "Admission annulée.")
        return redirect('parcours_admin:admission_detail', pk=admission.pk)


class AdmissionAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Admission
    template_name = 'parcours/administrator/admission_confirm_delete.html'
    context_object_name = 'admission'
    success_url = reverse_lazy('parcours_admin:admission_list')

    def form_valid(self, form):
        admission = self.get_object()
        if admission.statut == 'valide':
            messages.error(
                self.request,
                "Impossible de supprimer une admission validée. "
                "Annulez-la d'abord ou passez par l'admin Django.",
            )
            return redirect('parcours_admin:admission_detail', pk=admission.pk)
        pk = str(admission.pk)
        libelle = admission.numero_admission
        admission.is_deleted = True
        admission.save(update_fields=['is_deleted', 'updated_at'])
        log_evenement(
            request=self.request,
            action=ACTION_ADMISSION_SUPPRIME,
            categorie=CATEGORIE_PARCOURS,
            cible_type='Admission',
            cible_id=pk,
            cible_libelle=libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Admission supprimée.")
        return redirect(self.success_url)


# =============================================================================
# Hospitalisations
# =============================================================================
class HospitalisationAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Hospitalisation
    template_name = 'parcours/administrator/hospitalisation_list.html'
    context_object_name = 'hospitalisations'
    paginate_by = 25

    def get_queryset(self):
        qs = Hospitalisation.objects.filter(is_deleted=False).select_related(
            'admission__patient', 'admission__service',
        ).order_by('-date_heure_entree')

        actif = (self.request.GET.get('actif') or '').strip()
        if actif == '1':
            qs = qs.filter(date_heure_sortie__isnull=True)
        elif actif == '0':
            qs = qs.filter(date_heure_sortie__isnull=False)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = {'actif': self.request.GET.get('actif', '')}
        return ctx


class HospitalisationAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Hospitalisation
    form_class = HospitalisationAdministratorForm
    template_name = 'parcours/administrator/hospitalisation_form.html'
    success_url = reverse_lazy('parcours_admin:hospitalisation_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_HOSPITALISATION_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Hospitalisation créée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle hospitalisation"
        return ctx


class HospitalisationAdministratorSortieView(AdministratorRequiredMixin, View):
    def post(self, request, pk):
        hosp = get_object_or_404(Hospitalisation, pk=pk, is_deleted=False)
        hosp.sortir(request.user)
        log_evenement(
            request=request,
            action=ACTION_HOSPITALISATION_SORTIE,
            categorie=CATEGORIE_PARCOURS,
            cible=hosp,
        )
        messages.success(request, "Sortie enregistrée.")
        return redirect('parcours_admin:hospitalisation_list')


# =============================================================================
# Mouvements
# =============================================================================
class MouvementAdministratorListView(AdministratorRequiredMixin, ListView):
    model = MouvementPatient
    template_name = 'parcours/administrator/mouvement_list.html'
    context_object_name = 'mouvements'
    paginate_by = 25

    def get_queryset(self):
        return MouvementPatient.objects.filter(is_deleted=False).select_related(
            'admission__patient',
        ).order_by('-date_heure')


class MouvementAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = MouvementPatient
    form_class = MouvementAdministratorForm
    template_name = 'parcours/administrator/mouvement_form.html'
    success_url = reverse_lazy('parcours_admin:mouvement_list')

    def form_valid(self, form):
        form.instance.id_utilisateur = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_MOUVEMENT_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Mouvement enregistré.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouveau mouvement"
        return ctx


# =============================================================================
# Sorties
# =============================================================================
class SortieAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Sortie
    template_name = 'parcours/administrator/sortie_list.html'
    context_object_name = 'sorties'
    paginate_by = 25

    def get_queryset(self):
        return Sortie.objects.filter(is_deleted=False).select_related(
            'patient', 'admission',
        ).order_by('-date_heure')


class SortieAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Sortie
    form_class = SortieAdministratorForm
    template_name = 'parcours/administrator/sortie_form.html'
    success_url = reverse_lazy('parcours_admin:sortie_list')

    def form_valid(self, form):
        form.instance.id_medecin = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_SORTIE_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
        )
        messages.success(self.request, "Sortie enregistrée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouvelle sortie"
        return ctx


# =============================================================================
# Décès
# =============================================================================
class DecesAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Deces
    template_name = 'parcours/administrator/deces_list.html'
    context_object_name = 'deces_list'
    paginate_by = 25

    def get_queryset(self):
        return Deces.objects.filter(is_deleted=False).select_related(
            'patient', 'admission',
        ).order_by('-date_heure_deces')


class DecesAdministratorCreateView(AdministratorRequiredMixin, CreateView):
    model = Deces
    form_class = DecesAdministratorForm
    template_name = 'parcours/administrator/deces_form.html'
    success_url = reverse_lazy('parcours_admin:deces_list')

    def form_valid(self, form):
        form.instance.id_medecin_constat = self.request.user
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_DECES_CREE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Décès enregistré.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = "Nouveau décès"
        return ctx


class DecesAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = Deces
    form_class = DecesAdministratorForm
    template_name = 'parcours/administrator/deces_form.html'
    success_url = reverse_lazy('parcours_admin:deces_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_DECES_MODIFIE,
            categorie=CATEGORIE_PARCOURS,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Décès mis à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre'] = f"Modifier le décès"
        return ctx






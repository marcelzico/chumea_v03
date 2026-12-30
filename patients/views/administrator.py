# patients/views/administrator.py
"""
Vues administrateur — CRUD complet, champ `patient` visible.

Support du pré-remplissage `?patient=<pk>` :
- sur une CreateView : le champ `patient` est verrouillé (HiddenInput)
- sur une ListView : le queryset est filtré sur ce patient
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    ListView, CreateView, UpdateView, DetailView, DeleteView,
)
from patients.models import (
    Patient, PersonneContacter, DocumentPatient, MedecinReferent,
)
from django.http import HttpResponse
from django.views import View
from patients.services.import_csv import (
    analyser_csv,
    importer_lignes_valides,
    RapportImport,
)
from datetime import date
from django.db.models import Q
from django.http import HttpResponse

from permissions.mixins import AdministratorRequiredMixin
from patients.forms.administrator import (
    PatientAdministratorForm,
    PersonneContacterAdministratorForm,
    DocumentPatientAdministratorForm,
    MedecinReferentAdministratorForm,
    ImportPatientsCSVForm,
    BulkActionForm,
)
from patients.constants import GROUPE_SANGUIN_CHOICES, GENRE_CHOICES
from patients.services.actions_groupees import (
    exporter_selection_csv,
    supprimer_selection,
    assigner_medecin_referent,
    changer_groupe_sanguin,
    nettoyer_selection,
)
from patients.services.export_csv import generer_csv_patients

from dateutil.relativedelta import relativedelta

from audit.services import log_evenement
from audit.constants import (
    ACTION_PATIENT_CREE, ACTION_PATIENT_MODIFIE, ACTION_PATIENT_SUPPRIME,
    ACTION_PATIENT_IMPORT_CSV, ACTION_PATIENT_EXPORT_CSV,
    ACTION_PATIENT_ACTION_GROUPE,
    CATEGORIE_PATIENT,
    NIVEAU_INFO, NIVEAU_WARNING,
)

# =============================================================================
# Helpers internes
# =============================================================================
def _patient_depuis_url(request):
    """
    Extrait le patient du paramètre `?patient=<pk>` s'il est présent et valide.
    Retourne un Patient ou None.
    """
    patient_pk = request.GET.get('patient')
    if not patient_pk:
        return None
    try:
        return Patient.objects.get(pk=patient_pk, is_deleted=False)
    except (Patient.DoesNotExist, ValueError):
        return None


def _appliquer_filtres_liste(request, qs):
    """
    Applique tous les filtres de la liste patients au queryset `qs`.
    Retourne (qs_filtre, filtres_dict, tri, ordre).

    Le dict `filtres` est passé au template pour pré-remplir les champs.
    """
    # ---- Filtres simples ----
    q = request.GET.get('q', '').strip()
    genre = request.GET.get('genre', '').strip()
    groupe = request.GET.get('groupe_sanguin', '').strip()
    tranche_age = request.GET.get('tranche_age', '').strip()

    if q:
        qs = qs.rechercher_global(q)
    if genre:
        qs = qs.filter(genre=genre)
    if groupe:
        qs = qs.filter(groupe_sanguin=groupe)

    # ---- Filtre tranche d'âge ----
    if tranche_age:
        today = date.today()
        if tranche_age == '0-1':
            date_max = today - relativedelta(years=1)
            qs = qs.filter(date_naissance__gt=date_max)
        elif tranche_age == '1-5':
            date_min = today - relativedelta(years=5)
            date_max = today - relativedelta(years=1)
            qs = qs.filter(date_naissance__gt=date_min, date_naissance__lte=date_max)
        elif tranche_age == '6-17':
            date_min = today - relativedelta(years=17)
            date_max = today - relativedelta(years=6)
            qs = qs.filter(date_naissance__gt=date_min, date_naissance__lte=date_max)
        elif tranche_age == '18-59':
            date_min = today - relativedelta(years=59)
            date_max = today - relativedelta(years=18)
            qs = qs.filter(date_naissance__gt=date_min, date_naissance__lte=date_max)
        elif tranche_age == '60+':
            date_max = today - relativedelta(years=60)
            qs = qs.filter(date_naissance__lte=date_max)

    # ---- Filtre localisation (via cascade côté admin ? commune=uuid) ----
    commune_id = request.GET.get('commune', '').strip()
    if commune_id:
        qs = qs.filter(commune_id=commune_id)

    # ---- Filtre statut ----
    statut = request.GET.get('statut', 'actif').strip()
    if statut == 'actif':
        qs = qs.filter(is_deleted=False)
    elif statut == 'supprime':
        # Utilise all_objects pour voir les soft-deleted
        qs = Patient.all_objects.filter(is_deleted=True)
    elif statut == 'tous':
        qs = Patient.all_objects.all()
    else:
        qs = qs.filter(is_deleted=False)

    # ---- Tri ----
    tri = request.GET.get('tri', 'nom').strip()
    ordre = request.GET.get('ordre', 'asc').strip()
    tri_autorises = {
        'nom': 'nom',
        'numero': 'numero_patient',
        'naissance': 'date_naissance',
        'creation': 'created_at',
    }
    champ_tri = tri_autorises.get(tri, 'nom')
    if ordre == 'desc':
        qs = qs.order_by(f'-{champ_tri}', 'prenom')
    else:
        qs = qs.order_by(champ_tri, 'prenom')

    filtres = {
        'q': q,
        'genre': genre,
        'groupe_sanguin': groupe,
        'tranche_age': tranche_age,
        'commune': commune_id,
        'statut': statut,
        'tri': tri,
        'ordre': ordre,
    }

    return qs, filtres, tri, ordre


class _PatientPrefillMixin:
    """
    Mixin pour les CreateView admin : si `?patient=<pk>` est dans l'URL,
    - injecte le patient dans le formulaire via `_patient_lockable=True` et
      `_patient_initial=<Patient>`,
    - expose `patient_verrouille` dans le contexte du template.
    """
    def get_patient_prefill(self):
        if not hasattr(self, '_patient_prefill'):
            self._patient_prefill = _patient_depuis_url(self.request)
        return self._patient_prefill

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        patient = self.get_patient_prefill()
        if patient is not None:
            kwargs['_patient_lockable'] = True
            kwargs['_patient_initial'] = patient
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient_verrouille'] = self.get_patient_prefill()
        return ctx

    def get_success_url(self):
        # Après création depuis un patient, retour au détail du patient
        patient = self.get_patient_prefill()
        if patient is not None:
            return reverse('patients_admin:detail', kwargs={'pk': patient.pk})
        return super().get_success_url()


class _PatientFilterMixin:
    """
    Mixin pour les ListView admin : si `?patient=<pk>` est dans l'URL,
    - filtre le queryset sur ce patient,
    - expose `patient_filtre` (pour afficher un bandeau et un bouton « Retirer le filtre »).
    """
    patient_filter_field = 'patient'  # nom du champ FK dans le modèle

    def get_patient_filtre(self):
        if not hasattr(self, '_patient_filtre'):
            self._patient_filtre = _patient_depuis_url(self.request)
        return self._patient_filtre

    def get_queryset(self):
        qs = super().get_queryset()
        patient = self.get_patient_filtre()
        if patient is not None:
            qs = qs.filter(**{self.patient_filter_field: patient})
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['patient_filtre'] = self.get_patient_filtre()
        return ctx


class _PatientFormContextMixin:
    """
    Injecte dans le contexte du template les URLs des endpoints cascade
    et doublon, pour que le JS sache où appeler.
    """

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['api'] = {
            'provinces': reverse('geographie_cascade:provinces'),
            'regions': reverse('geographie_cascade:regions'),
            'districts': reverse('geographie_cascade:districts'),
            'communes': reverse('geographie_cascade:communes'),
            'fokontany': reverse('geographie_cascade:fokontany'),
            'verifier_doublon': reverse('patients_api:verifier_doublon'),
        }
        # Mode édition : on transmet l'UUID du patient pour le JS doublon
        # (le patient en cours d'édition ne doit pas s'auto-signaler)
        if hasattr(self, 'object') and self.object is not None:
            ctx['patient_courant_pk'] = str(self.object.pk)
        else:
            ctx['patient_courant_pk'] = ''
        return ctx


# =============================================================================
# Patient
# =============================================================================

class PatientAdministratorListView(AdministratorRequiredMixin, ListView):
    model = Patient
    template_name = 'patients/administrator/patient_list.html'
    context_object_name = 'patients'
    paginate_by = 25

    def get_queryset(self):
        qs = Patient.all_objects.all()  # pour gérer statut=supprime/tous
        qs, filtres, tri, ordre = _appliquer_filtres_liste(self.request, qs)
        self._filtres = filtres
        self._tri = tri
        self._ordre = ordre
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtres'] = self._filtres
        ctx['tri'] = self._tri
        ctx['ordre'] = self._ordre
        ctx['genres_choices'] = GENRE_CHOICES
        ctx['groupes_choices'] = GROUPE_SANGUIN_CHOICES
        ctx['tranches_age_choices'] = [
            ('', '— Tous âges —'),
            ('0-1', 'Moins d\'1 an'),
            ('1-5', '1 à 5 ans'),
            ('6-17', '6 à 17 ans'),
            ('18-59', '18 à 59 ans'),
            ('60+', '60 ans et plus'),
        ]
        ctx['statuts_choices'] = [
            ('actif', 'Actifs'),
            ('supprime', 'Supprimés'),
            ('tous', 'Tous'),
        ]
        ctx['filtres_actifs'] = any([
            self._filtres['q'],
            self._filtres['genre'],
            self._filtres['groupe_sanguin'],
            self._filtres['tranche_age'],
            self._filtres['commune'],
            self._filtres['statut'] != 'actif',
        ])
        from utilisateur.models import Utilisateur
        ctx['medecins_choices'] = Utilisateur.objects.filter(
            is_deleted=False,
            is_active=True,
            profils__profil='medecin',
            profils__actif=True,
            profils__is_deleted=False,
        ).distinct().order_by('nom', 'prenom')
        return ctx


class PatientAdministratorCreateView(
    AdministratorRequiredMixin, _PatientFormContextMixin, CreateView,
):
    model = Patient
    form_class = PatientAdministratorForm
    template_name = 'patients/administrator/patient_form.html'
    success_url = reverse_lazy('patients_admin:list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_PATIENT_CREE,
            categorie=CATEGORIE_PATIENT,
            cible=self.object,
            metadata={'numero_patient': self.object.numero_patient},
        )
        messages.success(self.request, "Patient créé avec succès.")
        return response


class PatientAdministratorUpdateView(
    AdministratorRequiredMixin, _PatientFormContextMixin, UpdateView,
):
    model = Patient
    form_class = PatientAdministratorForm
    template_name = 'patients/administrator/patient_form.html'
    success_url = reverse_lazy('patients_admin:list')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_evenement(
            request=self.request,
            action=ACTION_PATIENT_MODIFIE,
            categorie=CATEGORIE_PATIENT,
            cible=self.object,
            metadata={'champs_modifies': list(form.changed_data)},
        )
        messages.success(self.request, "Patient mis à jour.")
        return response


class PatientAdministratorDetailView(AdministratorRequiredMixin, DetailView):
    model = Patient
    template_name = 'patients/administrator/patient_detail.html'
    context_object_name = 'patient'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['contacts'] = self.object.contacts.filter(is_deleted=False)
        ctx['documents'] = self.object.documents.filter(is_deleted=False)
        ctx['medecins_referents'] = self.object.medecins_referents.filter(
            actif=True, is_deleted=False,
        )
        return ctx


class PatientAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = Patient
    template_name = 'patients/administrator/patient_confirm_delete.html'
    success_url = reverse_lazy('patients_admin:list')

    def form_valid(self, form):
        self.object = self.get_object()
        patient_pk = str(self.object.pk)
        patient_libelle = self.object.nom_complet
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        log_evenement(
            request=self.request,
            action=ACTION_PATIENT_SUPPRIME,
            categorie=CATEGORIE_PATIENT,
            cible_type='Patient',
            cible_id=patient_pk,
            cible_libelle=patient_libelle,
            metadata={'soft_delete': True},
            niveau=NIVEAU_WARNING,
        )
        messages.success(self.request, "Patient supprimé.")
        return redirect(self.success_url)

# =============================================================================
# Contacts
# =============================================================================
class PersonneContacterAdministratorListView(
    AdministratorRequiredMixin, _PatientFilterMixin, ListView,
):
    model = PersonneContacter
    template_name = 'patients/administrator/contact_list.html'
    context_object_name = 'contacts'
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset().select_related('patient').order_by(
            'patient__nom', 'patient__prenom', '-principal', 'nom'
        )
        return qs


class PersonneContacterAdministratorCreateView(
    AdministratorRequiredMixin, _PatientPrefillMixin, CreateView,
):
    model = PersonneContacter
    form_class = PersonneContacterAdministratorForm
    template_name = 'patients/administrator/contact_form.html'
    success_url = reverse_lazy('patients_admin:contact_list')


class PersonneContacterAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = PersonneContacter
    form_class = PersonneContacterAdministratorForm
    template_name = 'patients/administrator/contact_form.html'
    success_url = reverse_lazy('patients_admin:contact_list')


class PersonneContacterAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = PersonneContacter
    template_name = 'patients/administrator/contact_confirm_delete.html'
    success_url = reverse_lazy('patients_admin:contact_list')

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Contact supprimé.")
        return redirect(self.success_url)


# =============================================================================
# Documents
# =============================================================================
class DocumentPatientAdministratorListView(
    AdministratorRequiredMixin, _PatientFilterMixin, ListView,
):
    model = DocumentPatient
    template_name = 'patients/administrator/document_list.html'
    context_object_name = 'documents'
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset().select_related('patient', 'valide_par').order_by(
            '-created_at'
        )
        return qs


class DocumentPatientAdministratorCreateView(
    AdministratorRequiredMixin, _PatientPrefillMixin, CreateView,
):
    model = DocumentPatient
    form_class = DocumentPatientAdministratorForm
    template_name = 'patients/administrator/document_form.html'
    success_url = reverse_lazy('patients_admin:document_list')


class DocumentPatientAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = DocumentPatient
    form_class = DocumentPatientAdministratorForm
    template_name = 'patients/administrator/document_form.html'
    success_url = reverse_lazy('patients_admin:document_list')


class DocumentPatientAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = DocumentPatient
    template_name = 'patients/administrator/document_confirm_delete.html'
    success_url = reverse_lazy('patients_admin:document_list')

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Document supprimé.")
        return redirect(self.success_url)


# =============================================================================
# Médecins référents
# =============================================================================
class MedecinReferentAdministratorListView(
    AdministratorRequiredMixin, _PatientFilterMixin, ListView,
):
    model = MedecinReferent
    template_name = 'patients/administrator/medecin_referent_list.html'
    context_object_name = 'medecins_referents'
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset().select_related('patient', 'medecin').order_by(
            'patient__nom', 'patient__prenom', '-actif'
        )
        return qs


class MedecinReferentAdministratorCreateView(
    AdministratorRequiredMixin, _PatientPrefillMixin, CreateView,
):
    model = MedecinReferent
    form_class = MedecinReferentAdministratorForm
    template_name = 'patients/administrator/medecin_referent_form.html'
    success_url = reverse_lazy('patients_admin:medecin_referent_list')


class MedecinReferentAdministratorUpdateView(AdministratorRequiredMixin, UpdateView):
    model = MedecinReferent
    form_class = MedecinReferentAdministratorForm
    template_name = 'patients/administrator/medecin_referent_form.html'
    success_url = reverse_lazy('patients_admin:medecin_referent_list')


class MedecinReferentAdministratorDeleteView(AdministratorRequiredMixin, DeleteView):
    model = MedecinReferent
    template_name = 'patients/administrator/medecin_referent_confirm_delete.html'
    success_url = reverse_lazy('patients_admin:medecin_referent_list')

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.save(update_fields=['is_deleted', 'updated_at'])
        messages.success(self.request, "Médecin référent supprimé.")
        return redirect(self.success_url)



# =============================================================================
# Import / Export CSV
# =============================================================================


class PatientExportCSVView(AdministratorRequiredMixin, View):
    """GET /administration/patients/export/ — télécharge un CSV."""

    def get(self, request):
        q = request.GET.get('q', '').strip()
        qs = Patient.objects.filter(is_deleted=False)
        if q:
            qs = qs.rechercher_global(q)

        log_evenement(
            request=request,
            action=ACTION_PATIENT_EXPORT_CSV,
            categorie=CATEGORIE_PATIENT,
            cible_type='Export',
            cible_id='',
            cible_libelle=f'Export {qs.count()} patient(s)',
            metadata={'filtre_q': q, 'nb_patients': qs.count()},
        )

        contenu = generer_csv_patients(queryset=qs, inclure_bom=True)
    
        response = HttpResponse(contenu, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = (
            'attachment; filename="patients_export.csv"'
        )
        return response


class PatientImportCSVView(AdministratorRequiredMixin, View):
    """
    GET  /administration/patients/import/     → formulaire d'upload
    POST /administration/patients/import/     → analyse + import + rapport
    """

    template_name = 'patients/administrator/import_patients.html'
    template_resultat = 'patients/administrator/import_result.html'

    def get(self, request):
        form = ImportPatientsCSVForm()
        return render(request, self.template_name, {
            'form': form,
            'titre': 'Importer des patients (CSV)',
        })

    def post(self, request):
        form = ImportPatientsCSVForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, self.template_name, {
                'form': form,
                'titre': 'Importer des patients (CSV)',
            })
        log_evenement(
            request=request,
            action=ACTION_PATIENT_IMPORT_CSV,
            categorie=CATEGORIE_PATIENT,
            cible_type='Import',
            cible_id='',
            cible_libelle=f'Import CSV : {crees} créé(s)',
            metadata={
                'total_lignes': rapport.total_lignes,
                'crees': crees,
                'doublons': len(rapport.doublons),
                'erreurs': len(rapport.erreurs) + len(erreurs_creation),
            },
        )
        
        fichier = form.cleaned_data['fichier']
        rapport = analyser_csv(fichier)

        # On n'importe QUE les lignes valides si l'utilisateur a confirmé,
        # sinon on affiche un rapport intermédiaire.
        # Pour simplifier : on importe directement (le rapport est complet),
        # et l'utilisateur voit ce qui a été ignoré.
        if rapport.lignes_valides:
            resultat = importer_lignes_valides(rapport.lignes_valides)
            crees = resultat['crees']
            erreurs_creation = resultat['erreurs']
        else:
            crees = 0
            erreurs_creation = []

        if crees > 0:
            messages.success(
                request,
                f"Import terminé : {crees} patient(s) créé(s).",
            )
        if rapport.erreurs or erreurs_creation:
            messages.warning(
                request,
                f"{len(rapport.erreurs) + len(erreurs_creation)} ligne(s) "
                "en erreur — voir le rapport ci-dessous.",
            )

        return render(request, self.template_resultat, {
            'rapport': rapport,
            'crees': crees,
            'erreurs_creation': erreurs_creation,
            'titre': 'Rapport d\'import',
        })



# =============================================================================
# Actions groupées — endpoint unique
# =============================================================================
class PatientBulkActionView(AdministratorRequiredMixin, View):
    """
    POST /administration/patients/actions-groupees/

    Corps :
    - action                 : 'export' | 'delete' | 'assign_medecin' | 'change_groupe'
    - selection              : 'uuid1,uuid2,uuid3'
    - medecin_referent (opt) : UUID du médecin (action 'assign_medecin')
    - groupe_sanguin (opt)   : code groupe (action 'change_groupe')
    - redirect_to (opt)      : URL de retour après action (défaut : liste)
    """

    def post(self, request):
        form = BulkActionForm(request.POST)
        if not form.is_valid():
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field} : {error}")
            return redirect(self._get_redirect_url(request))

        action = form.cleaned_data['action']
        selection_pks = nettoyer_selection(form.cleaned_data['selection_pks'])

        if not selection_pks:
            messages.error(request, "Aucun patient sélectionné.")
            return redirect(self._get_redirect_url(request))

        # ---- Dispatch selon l'action ----
        if action == 'export':
            return self._export(selection_pks)

        if action == 'delete':
            return self._delete(request, selection_pks)

        if action == 'assign_medecin':
            medecin = form.cleaned_data['medecin_referent']
            return self._assign_medecin(request, selection_pks, medecin)

        if action == 'change_groupe':
            groupe = form.cleaned_data['groupe_sanguin']
            return self._change_groupe(request, selection_pks, groupe)

        messages.error(request, f"Action inconnue : {action}")
        return redirect(self._get_redirect_url(request))

    def _get_redirect_url(self, request):
        return request.POST.get('redirect_to') or reverse('patients_admin:list')

    def _export(self, selection_pks):
        contenu = exporter_selection_csv(selection_pks)
        response = HttpResponse(contenu, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = (
            'attachment; filename="patients_selection.csv"'
        )
        return response

    def _delete(self, request, selection_pks):
        resultat = supprimer_selection(selection_pks)
        log_evenement(
            request=request,
            action=ACTION_PATIENT_ACTION_GROUPE,
            categorie=CATEGORIE_PATIENT,
            cible_type='ActionGroupée',
            cible_libelle=f'Suppression de {resultat["supprimes"]} patient(s)',
            metadata={
                'type_action': 'delete',
                'selection': selection_pks,
                'supprimes': resultat['supprimes'],
            },
            niveau=NIVEAU_WARNING,
        )
        messages.success(request, f"{resultat['supprimes']} patient(s) supprimé(s).")
        return redirect(self._get_redirect_url(request))

    def _assign_medecin(self, request, selection_pks, medecin):
        resultat = assigner_medecin_referent(selection_pks, medecin)
        messages.success(
            request,
            f"Médecin référent {medecin.nom_complet} assigné : "
            f"{resultat['crees']} nouveau(x), "
            f"{resultat['deja_presents']} déjà présent(s).",
        )
        return redirect(self._get_redirect_url(request))

    def _change_groupe(self, request, selection_pks, groupe):
        resultat = changer_groupe_sanguin(selection_pks, groupe)
        messages.success(
            request,
            f"Groupe sanguin mis à jour pour {resultat['modifies']} patient(s).",
        )
        return redirect(self._get_redirect_url(request))


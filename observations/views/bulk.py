# observations/views/bulk.py
"""
Vues bulk CHUMEA — import / export de templates et gabarits (JSON/CSV).
"""

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from permissions.mixins import AdministratorRequiredMixin
from audit.services import log_evenement
from audit.constants import (
    ACTION_GABARIT_CREE, ACTION_OBSERVATION_TEMPLATE_CREE,
    CATEGORIE_GABARIT, CATEGORIE_OBSERVATION,
)
from patients.models import Patient
from etablissements.models import Service
from observations.models import ObservationTemplate, GabaritTemplate
from evolutions.models import EvolutionTemplate
from observations.bulk import (
    export_gabarit_json, export_template_csv, export_template_json,
    import_gabarit_json, import_template_csv, import_template_json,
)

import csv
import json
from django.views import View


class ExportGabaritJSONView(AdministratorRequiredMixin, View):
    def get(self, request, pk):
        gabarit = get_object_or_404(GabaritTemplate, pk=pk, is_deleted=False)
        data = export_gabarit_json(gabarit)
        response = HttpResponse(
            json.dumps(data, indent=2, ensure_ascii=False),
            content_type="application/json",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="gabarit_{gabarit.nom}.json"'
        )
        return response


class ImportTemplateView(AdministratorRequiredMixin, View):
    template_name = 'observations/administrator/import_template.html'

    def get(self, request):
        return render(request, self.template_name, {
            'services': Service.objects.filter(is_deleted=False).order_by('nom'),
            'patients': Patient.objects.filter(is_deleted=False).order_by('nom', 'prenom'),
        })

    def post(self, request):
        fichier = request.FILES.get('fichier')
        type_ = request.POST.get('type')
        service_id = request.POST.get('service')
        patient_id = request.POST.get('patient')

        if not fichier:
            messages.error(request, "Aucun fichier fourni.")
            return redirect('observations_admin:import_template')

        try:
            if fichier.name.endswith('.json'):
                data = json.load(fichier)
                if data.get('type') == 'gabarit':
                    gabarit = import_gabarit_json(data)
                    log_evenement(
                        request=request,
                        action=ACTION_GABARIT_CREE,
                        categorie=CATEGORIE_GABARIT,
                        cible=gabarit,
                        metadata={'import': 'json'},
                    )
                    messages.success(request, f"Gabarit « {gabarit.nom} » importé.")
                    return redirect('observations_admin:gabarit_detail', pk=gabarit.pk)
                else:
                    service = Service.objects.get(pk=service_id) if service_id else None
                    patient = Patient.objects.get(pk=patient_id) if patient_id else None
                    template = import_template_json(data, service=service, patient=patient)
                    log_evenement(
                        request=request,
                        action=ACTION_OBSERVATION_TEMPLATE_CREE,
                        categorie=CATEGORIE_OBSERVATION,
                        cible=template,
                        metadata={'import': 'json'},
                    )
                    messages.success(request, f"Template « {template.nom} » importé.")
                    return redirect('observations_admin:template_detail', pk=template.pk)

            elif fichier.name.endswith('.csv'):
                service = Service.objects.get(pk=service_id) if service_id else None
                patient = Patient.objects.get(pk=patient_id) if patient_id else None
                templates = import_template_csv(fichier, service=service, patient=patient)
                messages.success(request, f"{len(templates)} template(s) importé(s).")
                return redirect('observations_admin:template_list')

            else:
                messages.error(request, "Format non reconnu (JSON ou CSV attendu).")
                return redirect('observations_admin:import_template')

        except Exception as e:
            messages.error(request, f"Erreur d'import : {e}")
            return redirect('observations_admin:import_template')


class CreateTemplateFromJSONView(AdministratorRequiredMixin, View):
    template_name = 'observations/administrator/create_template_json.html'

    def get(self, request):
        return render(request, self.template_name, {
            'services': Service.objects.filter(is_deleted=False).order_by('nom'),
            'patients': Patient.objects.filter(is_deleted=False).order_by('nom', 'prenom'),
        })

    def post(self, request):
        try:
            data = json.loads(request.POST['json'])
            service_id = request.POST.get('service')
            patient_id = request.POST.get('patient')
            service = Service.objects.get(pk=service_id) if service_id else None
            patient = Patient.objects.get(pk=patient_id) if patient_id else None
            template = import_template_json(data, service=service, patient=patient)
            log_evenement(
                request=request,
                action=ACTION_OBSERVATION_TEMPLATE_CREE,
                categorie=CATEGORIE_OBSERVATION,
                cible=template,
                metadata={'import': 'json_inline'},
            )
            messages.success(request, f"Template « {template.nom} » créé.")
            return redirect('observations_admin:template_detail', pk=template.pk)
        except json.JSONDecodeError as e:
            messages.error(request, f"JSON invalide : {e}")
        except Exception as e:
            messages.error(request, f"Erreur : {e}")
        return redirect('observations_admin:create_template_json')
    



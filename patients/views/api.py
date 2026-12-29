"""
Vues API (JSON) pour l'app `patients` — endpoints de recherche et de
consultation rapide. Séparation stricte d'avec les vues HTML.
"""
from django.http import JsonResponse
from django.views import View

from permissions.mixins import ClinicianRequiredMixin
from patients.models import Patient


class PatientRechercheAPIView(ClinicianRequiredMixin, View):
    """GET /api/patients/recherche/?q=... — Couche 1 (identité)."""

    def get(self, request):
        q = request.GET.get('q', '').strip()
        qs = Patient.objects.identite_pour(request.user)
        if q:
            qs = qs.rechercher(numero_patient=q, nom=q, prenom=q)
        else:
            qs = qs.none()
        data = [
            {
                'id': str(p.pk),
                'numero_patient': p.numero_patient,
                'nom_complet': p.nom_complet,
                'date_naissance': p.date_naissance.isoformat(),
                'age': p.age,
                'genre': p.genre,
                'telephone': p.telephone,
            }
            for p in qs[:50]
        ]
        return JsonResponse({'results': data})




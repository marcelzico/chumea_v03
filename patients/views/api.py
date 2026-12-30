# patients/views/api.py
"""
Vues API (JSON) pour l'app `patients`.

Endpoints :
- GET /api/patients/recherche/?q=...             → Couche 1 (identité)
- GET /api/patients/verifier-doublon/?...        → anti-doublon temps réel
"""

from datetime import date, datetime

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
            qs = qs.rechercher_global(q)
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


class PatientVerifierDoublonAPIView(View):
    """
    GET /api/patients/verifier-doublon/?nom=&prenom=&date_naissance=&genre=

    Retourne les patients existants qui matchent les critères fournis,
    pour alerter l'administrateur en temps réel avant la création.

    Critères de matching (progressif) :
    - nom (icontains)        → si fourni
    - prenom (icontains)     → si fourni
    - date_naissance (exact) → si fourni
    - genre (exact)          → si fourni

    Au moins 2 critères doivent être fournis pour renvoyer des résultats
    (sinon, on retourne [] — pas de recherche "à l'aveugle").

    Retourne : {count, results: [{id, numero_patient, nom_complet,
                                  date_naissance, genre, url_detail}]}
    """

    MIN_CRITERES = 2

    def get(self, request):
        nom = (request.GET.get('nom') or '').strip()
        prenom = (request.GET.get('prenom') or '').strip()
        date_naissance_str = (request.GET.get('date_naissance') or '').strip()
        genre = (request.GET.get('genre') or '').strip()

        # Compte les critères renseignés
        criteres = sum(bool(x) for x in (nom, prenom, date_naissance_str, genre))
        if criteres < self.MIN_CRITERES:
            return JsonResponse({'count': 0, 'results': []})

        qs = Patient.objects.filter(is_deleted=False)

        # Nom et prénom en icontains : matche "Rakoto" mais aussi "Rakotobe"
        if nom:
            qs = qs.filter(nom__icontains=nom)
        if prenom:
            qs = qs.filter(prenom__icontains=prenom)

        # Date de naissance exacte (le parse doit être strict)
        if date_naissance_str:
            try:
                date_naissance = datetime.strptime(
                    date_naissance_str, '%Y-%m-%d'
                ).date()
            except ValueError:
                return JsonResponse(
                    {'count': 0, 'results': [], 'error': 'date_invalide'},
                    status=400,
                )
            qs = qs.filter(date_naissance=date_naissance)

        if genre:
            qs = qs.filter(genre=genre)

        qs = qs.order_by('nom', 'prenom')[:10]   # au plus 10 suggestions

        data = [
            {
                'id': str(p.pk),
                'numero_patient': p.numero_patient,
                'nom_complet': p.nom_complet,
                'date_naissance': p.date_naissance.isoformat(),
                'date_naissance_affiche': p.date_naissance.strftime('%d/%m/%Y'),
                'age': p.age,
                'genre': p.genre,
                'genre_affiche': p.get_genre_display(),
                'url_detail': f'/administration/patients/{p.pk}/',
            }
            for p in qs
        ]
        return JsonResponse({'count': len(data), 'results': data})


from datetime import datetime

from patients.services.age import age_detaille


class AgePatientAPIView(View):
    """
    GET /api/patients/age/?date_naissance=YYYY-MM-DD

    Retourne l'âge détaillé à la date du jour.
    Utile pour les formulaires (ex. formulaire d'admission qui doit
    afficher l'âge en temps réel à mesure que l'utilisateur tape la date).
    """

    def get(self, request):
        date_str = (request.GET.get('date_naissance') or '').strip()
        if not date_str:
            return JsonResponse({'error': 'date_naissance requis'}, status=400)

        try:
            date_naissance = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'error': 'date invalide'}, status=400)

        if date_naissance > datetime.now().date():
            return JsonResponse(
                {'error': 'La date de naissance ne peut pas être dans le futur'},
                status=400,
            )

        return JsonResponse(age_detaille(date_naissance))

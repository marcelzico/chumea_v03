# config/urls.py  (ou le nom de votre module racine)

from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    # =========================================================================
    # AUTHENTIFICATION (comptes)
    # =========================================================================
    # /connexion/, /deconnexion/, /mot-de-passe/..., /redirection/, /sans-profil/
    path('', include('comptes.urls')),

    # =========================================================================
    # DASHBOARDS
    # =========================================================================
    # /dashboard/admin/     → dashboard.views.administrator.DashboardAdministratorView
    # /dashboard/clinician/ → dashboard.views.clinician.DashboardClinicianView
    path('dashboard/', include('dashboard.urls')),

    # =========================================================================
    # ADMIN DJANGO (technique) — DOIT rester isolé sous admin/
    # =========================================================================
    path('admin/', admin.site.urls),

    # =========================================================================
    # APPLICATION PATIENTS
    # =========================================================================
    # ATTENTION : ne PAS utiliser 'admin/patients/' — conflit avec admin/
    # Le préfixe 'administration/' est volontaire (spec §5.2 — corrigée)
    path('administration/patients/', include('patients.urls.administrator')),
    path('clinician/patients/', include('patients.urls.clinician')),
    
    # ---- Administration utilisateurs / profils ----
    path('administration/utilisateurs/', include('utilisateur.urls.administrator')),
    path('administration/audit/', include('audit.urls.administrator')),
    
    path('administration/parcours/', include('parcours.urls.administrator')),
    path('clinician/parcours/', include('parcours.urls.clinician')),
    
    path('administration/consultations/', include('consultations.urls.administrator')),
    path('clinician/consultations/', include('consultations.urls.clinician')),
    
    path('administration/observations/', include('observations.urls.administrator')),
    path('clinician/observations/', include('observations.urls.clinician')),

    path('administration/evolutions/', include('evolutions.urls.administrator')),
    path('clinician/evolutions/', include('evolutions.urls.clinician')),

    
    # =========================================================================
    # AUTRES APPLICATIONS
    # =========================================================================
    path('utilisateur/', include('utilisateur.urls.urls')),
    path('geographie/', include('geographie.urls.urls_web', namespace='geographie_web')),
    path('etablissements/', include('etablissements.urls.urls_web')),
    path('administration/etablissements/', include('etablissements.urls.administrator')),

    # =========================================================================
    # APIs
    # =========================================================================
    path('api/etablissements/', include('etablissements.urls.urls')),
    path('api/permissions/', include('permissions.urls')),
    # path('api/geographie/', include('geographie.urls')),
    path('api/geographie/cascade/', include('geographie.urls.api_cascade')),
    path('api/patients/', include('patients.urls.api')),
]

    
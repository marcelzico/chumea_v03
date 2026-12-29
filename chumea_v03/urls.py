from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
# from core.views import home_redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/login/', auth_views.LoginView.as_view(), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Smart redirect after login
    # path('', home_redirect, name='home'),

    path('api/etablissements/', include('etablissements.urls')),
    path('api/permissions/', include('permissions.urls')),
    path('api/geographie/', include('geographie.urls')),

    # Dashboards
    path('dashboard/admin/', include('core.urls_administrator')),
    path('dashboard/clinician/', include('core.urls_clinician')),

    path('geographie/', include('geographie.urls_web', namespace='geographie_web')),

    path('etablissements/', include('etablissements.urls_web')),


    # Patients
    path('admin/patients/', include('patients.urls.administrator')),
    path('clinician/patients/', include('patients.urls.clinician')),

    # Admission
    # path('admin/admission/', include('admission.urls.administrator')),
    # path('clinician/admission/', include('admission.urls.clinician')),

    # API (later)
    # path('api/', include(...)),
    path ('', include('utilisateur.urls')),
]

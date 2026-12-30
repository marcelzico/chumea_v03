# utilisateur/urls/administrator.py

from django.urls import path

from utilisateur.views.administrator import (
    UtilisateurAdministratorListView,
    UtilisateurAdministratorCreateView,
    UtilisateurAdministratorUpdateView,
    UtilisateurAdministratorDetailView,
    UtilisateurAdministratorDeleteView,
    UtilisateurAdministratorPasswordResetView,
    ProfilAdministratorListView,
    ProfilAdministratorCreateView,
    ProfilAdministratorUpdateView,
    ProfilAdministratorDeleteView,
)

app_name = 'utilisateur_admin'

urlpatterns = [
    # ---- Utilisateurs ----
    path('', UtilisateurAdministratorListView.as_view(), name='user_list'),
    path('nouveau/', UtilisateurAdministratorCreateView.as_view(), name='user_create'),
    path('<uuid:pk>/', UtilisateurAdministratorDetailView.as_view(), name='user_detail'),
    path('<uuid:pk>/modifier/', UtilisateurAdministratorUpdateView.as_view(), name='user_update'),
    path('<uuid:pk>/supprimer/', UtilisateurAdministratorDeleteView.as_view(), name='user_delete'),
    path('<uuid:pk>/mot-de-passe/', UtilisateurAdministratorPasswordResetView.as_view(), name='user_password_reset'),

    # ---- Profils ----
    path('profils/', ProfilAdministratorListView.as_view(), name='profil_list'),
    path('profils/nouveau/', ProfilAdministratorCreateView.as_view(), name='profil_create'),
    path('profils/<uuid:pk>/modifier/', ProfilAdministratorUpdateView.as_view(), name='profil_update'),
    path('profils/<uuid:pk>/supprimer/', ProfilAdministratorDeleteView.as_view(), name='profil_delete'),
]


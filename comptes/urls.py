# comptes/urls.py

from django.urls import path

from . import views

app_name = 'comptes'

urlpatterns = [
    # --- Login / Logout ---
    path('connexion/', views.ConnexionView.as_view(), name='login'),
    path('deconnexion/', views.DeconnexionView.as_view(), name='logout'),

    # --- Redirection intelligente ---
    path('redirection/', views.RedirectionApresLoginView.as_view(), name='redirection'),

    # --- Page « sans profil » ---
    path('sans-profil/', views.SansProfilView.as_view(), name='sans_profil'),

    # --- Changement de mot de passe ---
    path('mot-de-passe/changer/',
        views.ChangementMotDePasseView.as_view(),
        name='changement_mot_de_passe'),
    path('mot-de-passe/change/',
        views.ChangementMotDePasseTermineView.as_view(),
        name='changement_mot_de_passe_termine'),

    # --- Mot de passe oublié ---
    path('mot-de-passe/oublie/',
        views.MotDePasseOublieView.as_view(),
        name='mot_de_passe_oublie'),
    path('mot-de-passe/oublie/envoye/',
        views.MotDePasseOublieEnvoyeView.as_view(),
        name='mot_de_passe_oublie_envoye'),
    path('mot-de-passe/reinitialiser/<uidb64>/<token>/',
        views.ReinitialisationMotDePasseView.as_view(),
        name='reinitialisation_mot_de_passe'),
    path('mot-de-passe/reinitialise/',
        views.ReinitialisationMotDePasseTermineeView.as_view(),
        name='reinitialisation_mot_de_passe_terminee'),
]

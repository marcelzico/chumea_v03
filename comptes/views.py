# comptes/views.py
"""
Vues d'authentification CHUMEA.

- Login : formulaire par email (pas username — cohérent avec USERNAME_FIELD='email')
- Logout : POST uniquement (Django 5+ l'exige)
- Redirection intelligente après login : selon les profils de l'utilisateur
- Changement de mot de passe (connecté)
- Mot de passe oublié (par email)

Aucune référence à is_superuser dans la logique de redirection.
"""

from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View

from utilisateur.models import Utilisateur

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from audit.services import log_evenement
from audit.constants import (
    ACTION_AUTH_CONNEXION, ACTION_AUTH_ECHEC, ACTION_AUTH_DECONNEXION,
    CATEGORIE_AUTH, NIVEAU_INFO, NIVEAU_WARNING,
)

# =============================================================================
# LOGIN
# =============================================================================
class ConnexionView(auth_views.LoginView):
    """
    Vue de connexion.

    - Template : comptes/login.html
    - Champs : email + password (cohérent avec USERNAME_FIELD='email')
    - Redirection après login : voir `get_success_url()`
    - Message d'erreur personnalisé en français
    """
    template_name = 'comptes/login.html'
    redirect_authenticated_user = True       # si déjà connecté → redirige direct
    extra_context = {
        'titre': 'Connexion',
    }

    def form_invalid(self, form):
        messages.error(
            self.request,
            "Email ou mot de passe incorrect. Vérifiez vos identifiants.",
        )
        return super().form_invalid(form)

    def get_success_url(self):
        """
        Redirection intelligente après login :
        - l'URL `next` a priorité (Django la gère)
        - sinon, on regarde les profils de l'utilisateur :
          - administrateur → /dashboard/admin/
          - clinicien → /dashboard/clinician/
          - les deux → /dashboard/admin/ (choix par défaut, l'utilisateur
            peut basculer via les liens du dashboard)
          - aucun profil → /dashboard/vide/
        """
        next_url = self.get_redirect_url()
        if next_url:
            return next_url

        user = self.request.user
        if user.is_administrator():
            return reverse_lazy('dashboard:administrator')
        if user.is_clinician():
            return reverse_lazy('dashboard:clinician')
        return reverse_lazy('comptes:sans_profil')


# =============================================================================
# LOGOUT
# =============================================================================
class DeconnexionView(auth_views.LogoutView):
    """
    Vue de déconnexion.

    - Django 5+ exige un POST (protection CSRF).
    - Le template n'est jamais rendu directement : on redirige vers le login.
    - `LOGOUT_REDIRECT_URL` (dans settings) contrôle la destination.
    """
    # Tout le comportement vient de LogoutView + settings.LOGOUT_REDIRECT_URL
    pass


# =============================================================================
# REDIRECTION APRÈS LOGIN (vue utilitaire)
# =============================================================================
class RedirectionApresLoginView(LoginRequiredMixin, View):
    """
    Vue qui redirige l'utilisateur vers le bon dashboard selon ses profils.
    Utile si un utilisateur arrive sur /dashboard/ sans préciser lequel.
    """

    def get(self, request):
        user = request.user
        if user.is_administrator():
            return redirect('dashboard:administrator')
        if user.is_clinician():
            return redirect('dashboard:clinician')
        return redirect('comptes:sans_profil')


# =============================================================================
# PAGE « SANS PROFIL »
# =============================================================================
class SansProfilView(LoginRequiredMixin, View):
    """
    Page affichée quand un utilisateur authentifié n'a aucun profil actif
    (ni administrateur, ni clinicien). Il ne peut pas accéder aux dashboards.
    """

    template_name = 'comptes/sans_profil.html'

    def get(self, request):
        if request.user.is_administrator() or request.user.is_clinician():
            # Ne devrait pas arriver ici : redirection vers le bon dashboard
            return redirect('dashboard:administrator') if request.user.is_administrator() \
                else redirect('dashboard:clinician')
        return render(request, self.template_name)


# =============================================================================
# CHANGEMENT DE MOT DE PASSE (connecté)
# =============================================================================
class ChangementMotDePasseView(auth_views.PasswordChangeView):
    template_name = 'comptes/changement_mot_de_passe.html'
    success_url = reverse_lazy('comptes:changement_mot_de_passe_termine')

    def form_valid(self, form):
        messages.success(self.request, "Votre mot de passe a été modifié.")
        return super().form_valid(form)


class ChangementMotDePasseTermineView(auth_views.PasswordChangeDoneView):
    template_name = 'comptes/changement_mot_de_passe_termine.html'


# =============================================================================
# MOT DE PASSE OUBLIÉ
# =============================================================================
class MotDePasseOublieView(auth_views.PasswordResetView):
    template_name = 'comptes/mot_de_passe_oublie.html'
    email_template_name = 'comptes/emails/mot_de_passe_oublie_email.txt'
    subject_template_name = 'comptes/emails/mot_de_passe_oublie_sujet.txt'
    success_url = reverse_lazy('comptes:mot_de_passe_oublie_envoye')


class MotDePasseOublieEnvoyeView(auth_views.PasswordResetDoneView):
    template_name = 'comptes/mot_de_passe_oublie_envoye.html'


class ReinitialisationMotDePasseView(auth_views.PasswordResetConfirmView):
    template_name = 'comptes/reinitialisation_mot_de_passe.html'
    success_url = reverse_lazy('comptes:reinitialisation_mot_de_passe_terminee')


class ReinitialisationMotDePasseTermineeView(auth_views.PasswordResetCompleteView):
    template_name = 'comptes/reinitialisation_mot_de_passe_terminee.html'
    


# =============================================================================
# Journalisation des événements d'authentification
# =============================================================================
@receiver(user_logged_in)
def log_connexion_reussie(sender, request, user, **kwargs):
    log_evenement(
        request=request,
        action=ACTION_AUTH_CONNEXION,
        categorie=CATEGORIE_AUTH,
        cible=user,
        metadata={'email': user.email},
    )


@receiver(user_logged_out)
def log_deconnexion(sender, request, user, **kwargs):
    if user is not None:
        log_evenement(
            request=request,
            action=ACTION_AUTH_DECONNEXION,
            categorie=CATEGORIE_AUTH,
            cible=user,
            metadata={'email': user.email},
        )


@receiver(user_login_failed)
def log_echec_connexion(sender, credentials, request, **kwargs):
    email = credentials.get('username', '') or credentials.get('email', '')
    log_evenement(
        request=request,
        action=ACTION_AUTH_ECHEC,
        categorie=CATEGORIE_AUTH,
        cible_type='Utilisateur',
        cible_libelle=email,
        metadata={'email': email},
        niveau=NIVEAU_WARNING,
    )




# dashboard/views/__init__.py  (à remplacer)

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views import View


class RedirectionApresLoginView(LoginRequiredMixin, View):
    """Redirige l'utilisateur vers le bon dashboard selon ses profils."""

    def get(self, request):
        if request.user.is_administrator():
            return redirect('dashboard:administrator')
        if request.user.is_clinician():
            return redirect('dashboard:clinician')
        # Ni l'un ni l'autre : page d'accueil générique
        return redirect('dashboard:clinician')  # ou une page d'accueil dédiée



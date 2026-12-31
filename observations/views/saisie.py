# observations/views/saisie.py
"""
Vue commune pour la saisie des signes d'une instance (observation ou évolution).
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View

from audit.services import log_evenement
from audit.constants import (
    ACTION_OBSERVATION_MODIFIE, CATEGORIE_OBSERVATION,
)
from observations.forms.clinician import SaisieSignesForm
from observations.permissions import (
    user_can_access_observation,
    user_can_modifier_observation,
)


class SaisieObservationView(View):
    """Saisie des signes pour une ObservationInstance."""

    template_name = 'observations/clinician/instance_saisie.html'

    def get(self, request, pk):
        from observations.models import ObservationInstance
        instance = get_object_or_404(ObservationInstance, pk=pk)
        if not user_can_access_observation(request.user, instance):
            raise PermissionDenied
        if not user_can_modifier_observation(request.user, instance):
            messages.warning(request, "Vous ne pouvez pas modifier cette observation.")
            return redirect('observations_clinician:instance_detail', pk=instance.pk)

        form = SaisieSignesForm(instance=instance, initial={'conclusion': instance.conclusion})
        return render(request, self.template_name, {
            'instance': instance,
            'form': form,
        })

    def post(self, request, pk):
        from observations.models import ObservationInstance
        instance = get_object_or_404(ObservationInstance, pk=pk)
        if not user_can_access_observation(request.user, instance):
            raise PermissionDenied
        if not user_can_modifier_observation(request.user, instance):
            raise PermissionDenied

        form = SaisieSignesForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            log_evenement(
                request=request,
                action=ACTION_OBSERVATION_MODIFIE,
                categorie=CATEGORIE_OBSERVATION,
                cible=instance,
            )
            messages.success(request, "Saisie enregistrée.")
            return redirect('observations_clinician:instance_detail', pk=instance.pk)

        return render(request, self.template_name, {
            'instance': instance,
            'form': form,
        })




# observations/forms/clinician.py
"""
Formulaires clinicien — PAS de champ `patient` (injecté depuis l'URL).
"""

from django import forms
from observations.models import (
    ObservationInstance,
    ObservationSigneCocherInstance,
    ObservationSigneCompleterInstance,
)
from observations.constants import PRESENT_CHOICES



class ObservationInstanceClinicianForm(forms.Form):
    """
    Formulaire de création d'une observation initiale.
    Le patient est injecté par la vue — PAS dans le formulaire.

    Champs :
    - template : choix parmi les templates actifs des services de l'utilisateur
    - type_observation : consultation / admission / evolution
    - date_heure, statut, conclusion (optionnels — peuvent être remplis après)
    - visite / admission : injectés automatiquement par la vue en contexte
    """
    template = forms.ModelChoiceField(
        queryset=None,
        label="Template d'observation",
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="— Choisir un template —",
    )
    type_observation = forms.ChoiceField(
        choices=[
            ('consultation', 'Consultation'),
            ('admission', 'Admission (observation initiale)'),
            ('evolution', 'Évolution'),
        ],
        initial='consultation',
        label="Type d'observation",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    date_heure = forms.DateTimeField(
        required=False,
        label="Date et heure",
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
    )
    statut = forms.ChoiceField(
        choices=[('en_cours', 'En cours'), ('termine', 'Terminé'), ('valide', 'Validé')],
        initial='en_cours',
        required=False,
        label="Statut",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    conclusion = forms.CharField(
        required=False,
        label="Conclusion",
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        from observations.models import ObservationTemplate
        if user is not None:
            from permissions.services import get_user_services
            services = get_user_services(user)
            self.fields['template'].queryset = ObservationTemplate.objects.filter(
                is_deleted=False, est_actif=True,
                service__in=services,
            ).select_related('service').order_by('service__nom', 'nom')
        else:
            self.fields['template'].queryset = ObservationTemplate.objects.none()           



# =============================================================================
# Saisie en masse des signes d'une instance
# =============================================================================
class SaisieSignesForm(forms.Form):
    """
    Formulaire dynamique pour saisir tous les signes d'une instance.

    Les champs sont générés dans `__init__` en parcourant les signes de
    l'instance. Chaque signe à cocher a un `<select>` (PRESENT_CHOICES),
    chaque signe à compléter a un `<input>` selon son type_valeur.

    Nommage des champs :
    - `cocher_<uuid>` pour les signes à cocher
    - `completer_<uuid>_texte` pour les signes à compléter (texte / choix)
    - `completer_<uuid>_nombre` pour les signes à compléter (nombre / échelle)
    - `completer_<uuid>_choix_multiple` (JSON) si le type est choix multiple
    """

    conclusion = forms.CharField(
        required=False,
        label="Conclusion",
        widget=forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
    )

    def __init__(self, *args, instance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance = instance
        self._champs_signes = []  # pour reconstruction et affichage

        if instance is None:
            return

        # Parcours de la structure
        for appareil in instance.appareils.filter(is_deleted=False).order_by('ordre'):
            appareil_info = {
                'appareil': appareil,
                'temps': [],
            }
            for temps in appareil.temps.filter(is_deleted=False).order_by('ordre'):
                temps_info = {
                    'temps': temps,
                    'signes_cocher': [],
                    'signes_completer': [],
                }
                # --- Signes à cocher ---
                for signe in temps.signes_cocher.filter(is_deleted=False):
                    field_name = f'cocher_{signe.pk}'
                    self.fields[field_name] = forms.ChoiceField(
                        required=False,
                        choices=PRESENT_CHOICES,
                        initial=signe.present,
                        label=signe.signe_template.nom,
                        widget=forms.Select(attrs={
                            'class': 'form-select form-select-sm',
                            'data-signe-id': str(signe.pk),
                            'data-signe-type': 'cocher',
                        }),
                    )
                    temps_info['signes_cocher'].append({
                        'instance': signe,
                        'field_name': field_name,
                    })

                # --- Signes à compléter ---
                for signe in temps.signes_completer.filter(is_deleted=False):
                    type_valeur = signe.signe_template.type_valeur
                    if type_valeur in ('texte', 'choix'):
                        field_name = f'completer_{signe.pk}_texte'
                        if type_valeur == 'choix' and signe.signe_template.options:
                            choices = [('', '—')] + [
                                (opt, opt) for opt in signe.signe_template.options
                            ]
                            self.fields[field_name] = forms.ChoiceField(
                                required=False,
                                choices=choices,
                                initial=signe.valeur_choix,
                                label=signe.signe_template.nom,
                                widget=forms.Select(attrs={
                                    'class': 'form-select form-select-sm',
                                    'data-signe-id': str(signe.pk),
                                    'data-signe-type': 'completer',
                                }),
                            )
                        else:
                            self.fields[field_name] = forms.CharField(
                                required=False,
                                initial=signe.valeur_texte,
                                label=signe.signe_template.nom,
                                widget=forms.TextInput(attrs={
                                    'class': 'form-control form-control-sm',
                                    'data-signe-id': str(signe.pk),
                                    'data-signe-type': 'completer',
                                }),
                            )
                    elif type_valeur in ('nombre', 'echelle'):
                        field_name = f'completer_{signe.pk}_nombre'
                        self.fields[field_name] = forms.FloatField(
                            required=False,
                            initial=signe.valeur_nombre,
                            label=signe.signe_template.nom,
                            widget=forms.NumberInput(attrs={
                                'class': 'form-control form-control-sm',
                                'data-signe-id': str(signe.pk),
                                'data-signe-type': 'completer',
                                'step': 'any',
                            }),
                        )
                    else:
                        # Fallback texte
                        field_name = f'completer_{signe.pk}_texte'
                        self.fields[field_name] = forms.CharField(
                            required=False,
                            initial=signe.valeur_texte,
                            label=signe.signe_template.nom,
                            widget=forms.TextInput(attrs={
                                'class': 'form-control form-control-sm',
                            }),
                        )
                    temps_info['signes_completer'].append({
                        'instance': signe,
                        'field_name': field_name,
                    })

                appareil_info['temps'].append(temps_info)
            self._champs_signes.append(appareil_info)

    @property
    def appareils_structure(self):
        return self._champs_signes

    def save(self):
        """Sauvegarde toutes les valeurs saisies."""
        if self.instance is None:
            return
        for appareil_info in self._champs_signes:
            for temps_info in appareil_info['temps']:
                # Signes à cocher
                for s in temps_info['signes_cocher']:
                    instance = s['instance']
                    value = self.cleaned_data.get(s['field_name'], instance.present)
                    instance.present = value or instance.present
                    instance.save(update_fields=['present', 'updated_at'])

                # Signes à compléter
                for s in temps_info['signes_completer']:
                    instance = s['instance']
                    value = self.cleaned_data.get(s['field_name'])
                    type_valeur = instance.signe_template.type_valeur
                    if type_valeur in ('texte', 'choix'):
                        if type_valeur == 'choix':
                            instance.valeur_choix = value or ''
                        else:
                            instance.valeur_texte = value or ''
                    elif type_valeur in ('nombre', 'echelle'):
                        instance.valeur_nombre = value
                    instance.save(update_fields=[
                        'valeur_texte', 'valeur_choix', 'valeur_nombre',
                        'updated_at',
                    ])

        # Conclusion
        conclusion = self.cleaned_data.get('conclusion', '')
        if conclusion != self.instance.conclusion:
            self.instance.conclusion = conclusion
            self.instance.save(update_fields=['conclusion', 'updated_at'])






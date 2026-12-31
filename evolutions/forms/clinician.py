# evolutions/forms/clinician.py
"""
Formulaires clinicien pour les évolutions.
"""

from django import forms

from observations.constants import PRESENT_CHOICES
from evolutions.models import EvolutionInstance


class EvolutionInstanceClinicianForm(forms.ModelForm):
    """Création d'une instance d'évolution."""

    class Meta:
        model = EvolutionInstance
        fields = ['template', 'date_heure', 'statut', 'conclusion']
        widgets = {
            'template': forms.Select(attrs={'class': 'form-select'}),
            'date_heure': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'conclusion': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

    def __init__(self, *args, hospitalisation=None, **kwargs):
        super().__init__(*args, **kwargs)
        if hospitalisation is not None:
            self.fields['template'].queryset = (
                hospitalisation.evolution_templates.filter(is_deleted=False).order_by('-version')
                if hasattr(hospitalisation, 'evolution_templates') else
                EvolutionInstance._meta.get_field('template').related_model.objects.filter(
                    hospitalisation=hospitalisation, is_deleted=False,
                ).order_by('-version')
            )
        else:
            self.fields['template'].queryset = (
                EvolutionInstance._meta.get_field('template').related_model.objects.none()
            )


class EvolutionSaisieSignesForm(forms.Form):
    """
    Miroir de SaisieSignesForm (observations) mais pour EvolutionInstance.
    Les champs sont générés à partir de la structure matérialisée.
    """

    conclusion = forms.CharField(
        required=False,
        label="Conclusion",
        widget=forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
    )

    def __init__(self, *args, instance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance = instance
        self._champs_signes = []

        if instance is None:
            return

        for appareil in instance.appareils.filter(is_deleted=False).order_by('ordre'):
            appareil_info = {'appareil': appareil, 'temps': []}
            for temps in appareil.temps.filter(is_deleted=False).order_by('ordre'):
                temps_info = {'temps': temps, 'signes_cocher': [], 'signes_completer': []}
                for signe in temps.signes_cocher.filter(is_deleted=False).order_by('ordre'):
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
                for signe in temps.signes_completer.filter(is_deleted=False).order_by('ordre'):
                    type_valeur = signe.signe_template.type_valeur
                    if type_valeur in ('texte', 'choix'):
                        field_name = f'completer_{signe.pk}_texte'
                        if type_valeur == 'choix' and signe.signe_template.options:
                            choices = [('', '—')] + [
                                (opt, opt) for opt in signe.signe_template.options
                            ]
                            self.fields[field_name] = forms.ChoiceField(
                                required=False, choices=choices,
                                initial=signe.valeur_choix,
                                label=signe.signe_template.nom,
                                widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
                            )
                        else:
                            self.fields[field_name] = forms.CharField(
                                required=False, initial=signe.valeur_texte,
                                label=signe.signe_template.nom,
                                widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
                            )
                    elif type_valeur in ('nombre', 'echelle'):
                        field_name = f'completer_{signe.pk}_nombre'
                        self.fields[field_name] = forms.FloatField(
                            required=False, initial=signe.valeur_nombre,
                            label=signe.signe_template.nom,
                            widget=forms.NumberInput(attrs={
                                'class': 'form-control form-control-sm',
                                'step': 'any',
                            }),
                        )
                    else:
                        field_name = f'completer_{signe.pk}_texte'
                        self.fields[field_name] = forms.CharField(
                            required=False, initial=signe.valeur_texte,
                            label=signe.signe_template.nom,
                            widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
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
        if self.instance is None:
            return
        for appareil_info in self._champs_signes:
            for temps_info in appareil_info['temps']:
                for s in temps_info['signes_cocher']:
                    instance = s['instance']
                    value = self.cleaned_data.get(s['field_name'], instance.present)
                    instance.present = value or instance.present
                    instance.save(update_fields=['present', 'updated_at'])
                for s in temps_info['signes_completer']:
                    instance = s['instance']
                    value = self.cleaned_data.get(s['field_name'])
                    type_valeur = instance.signe_template.type_valeur
                    if type_valeur == 'choix':
                        instance.valeur_choix = value or ''
                    elif type_valeur == 'texte':
                        instance.valeur_texte = value or ''
                    elif type_valeur in ('nombre', 'echelle'):
                        instance.valeur_nombre = value
                    instance.save(update_fields=[
                        'valeur_texte', 'valeur_choix', 'valeur_nombre', 'updated_at',
                    ])
        conclusion = self.cleaned_data.get('conclusion', '')
        if conclusion != self.instance.conclusion:
            self.instance.conclusion = conclusion
            self.instance.save(update_fields=['conclusion', 'updated_at'])
            




from django import forms
from admission.models import Admission

class AdmissionAdminForm(forms.ModelForm):
    class Meta:
        model = Admission
        fields = [
            'patient', 'service', 'unite', 'chambre', 'lit',
            'motif_admission', 'date_heure_admission', 'statut',
            'id_medecin_demandeur',
        ]

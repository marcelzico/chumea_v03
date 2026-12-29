from django import forms
from admission.models import Admission

class AdmissionClinicianForm(forms.ModelForm):
    """
    Patient is NOT in the form — it is injected from the patient page.
    """
    class Meta:
        model = Admission
        fields = [
            'service', 'unite', 'chambre', 'lit',
            'motif_admission', 'date_heure_admission',
        ]
        
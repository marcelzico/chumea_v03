from .administrator import (
    PatientAdministratorListView,
    PatientAdministratorCreateView,
    PatientAdministratorUpdateView,
    PatientAdministratorDetailView,
    PatientAdministratorDeleteView,
)
from .clinician import (
    PatientRechercheView,
    DossierCliniquePatientView,
    PatientClinicianUpdateView,
    PersonneContacterClinicianCreateView,
    DocumentPatientClinicianCreateView,
    MedecinReferentClinicianCreateView,
)

__all__ = [
    'PatientAdministratorListView', 'PatientAdministratorCreateView',
    'PatientAdministratorUpdateView', 'PatientAdministratorDetailView',
    'PatientAdministratorDeleteView',
    'PatientRechercheView', 'DossierCliniquePatientView',
    'PatientClinicianUpdateView',
    'PersonneContacterClinicianCreateView',
    'DocumentPatientClinicianCreateView',
    'MedecinReferentClinicianCreateView',
]


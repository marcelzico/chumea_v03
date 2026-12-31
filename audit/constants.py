# audit/constants.py
"""
Constantes du journal d'audit CHUMEA.

Actions : identifiants sémantiques (domaine.verbe).
Catégories : regroupement pour filtrage.
Niveaux : INFO / WARNING / CRITICAL (aligné sur logging Python).
"""

# =============================================================================
# Actions (identifiants sémantiques)
# =============================================================================
ACTION_PATIENT_CREE = 'patient.cree'
ACTION_PATIENT_MODIFIE = 'patient.modifie'
ACTION_PATIENT_SUPPRIME = 'patient.supprime'
ACTION_PATIENT_IMPORT_CSV = 'patient.import_csv'
ACTION_PATIENT_EXPORT_CSV = 'patient.export_csv'
ACTION_PATIENT_ACTION_GROUPE = 'patient.action_groupee'

ACTION_UTILISATEUR_CREE = 'utilisateur.cree'
ACTION_UTILISATEUR_MODIFIE = 'utilisateur.modifie'
ACTION_UTILISATEUR_SUPPRIME = 'utilisateur.supprime'
ACTION_UTILISATEUR_MDP_REINIT = 'utilisateur.mot_de_passe_reinitialise'

ACTION_PROFIL_CREE = 'profil.cree'
ACTION_PROFIL_MODIFIE = 'profil.modifie'
ACTION_PROFIL_SUPPRIME = 'profil.supprime'

ACTION_AUTH_CONNEXION = 'auth.connexion'
ACTION_AUTH_ECHEC = 'auth.echec_connexion'
ACTION_AUTH_DECONNEXION = 'auth.deconnexion'

# =============================================================================
# Catégories (pour filtrage)
# =============================================================================
CATEGORIE_PATIENT = 'patient'
CATEGORIE_UTILISATEUR = 'utilisateur'
CATEGORIE_PROFIL = 'profil'
CATEGORIE_AUTH = 'auth'

CATEGORIE_CHOICES = [
    (CATEGORIE_PATIENT, 'Patients'),
    (CATEGORIE_UTILISATEUR, 'Utilisateurs'),
    (CATEGORIE_PROFIL, 'Profils'),
    (CATEGORIE_AUTH, 'Authentification'),
]

# =============================================================================
# Niveaux
# =============================================================================
NIVEAU_INFO = 'INFO'
NIVEAU_WARNING = 'WARNING'
NIVEAU_CRITICAL = 'CRITICAL'

NIVEAU_CHOICES = [
    (NIVEAU_INFO, 'Information'),
    (NIVEAU_WARNING, 'Avertissement'),
    (NIVEAU_CRITICAL, 'Critique'),
]


# =============================================================================
# Établissements
# =============================================================================
ACTION_HOPITAL_CREE = 'hopital.cree'
ACTION_HOPITAL_MODIFIE = 'hopital.modifie'
ACTION_HOPITAL_SUPPRIME = 'hopital.supprime'

ACTION_SERVICE_CREE = 'service.cree'
ACTION_SERVICE_MODIFIE = 'service.modifie'
ACTION_SERVICE_SUPPRIME = 'service.supprime'

ACTION_UNITE_CREE = 'unite.cree'
ACTION_UNITE_MODIFIE = 'unite.modifie'
ACTION_UNITE_SUPPRIME = 'unite.supprime'

ACTION_CHAMBRE_CREE = 'chambre.cree'
ACTION_CHAMBRE_MODIFIE = 'chambre.modifie'
ACTION_CHAMBRE_SUPPRIME = 'chambre.supprime'

ACTION_LIT_CREE = 'lit.cree'
ACTION_LIT_MODIFIE = 'lit.modifie'
ACTION_LIT_SUPPRIME = 'lit.supprime'

CATEGORIE_ETABLISSEMENT = 'etablissement'

# Ajoutez CATEGORIE_ETABLISSEMENT à CATEGORIE_CHOICES :
# CATEGORIE_CHOICES = [
#     (CATEGORIE_PATIENT, 'Patients'),
#     (CATEGORIE_UTILISATEUR, 'Utilisateurs'),
#     (CATEGORIE_PROFIL, 'Profils'),
#     (CATEGORIE_AUTH, 'Authentification'),
#     (CATEGORIE_ETABLISSEMENT, 'Établissements'),
# ]

# audit/constants.py — ajout à la fin

# ---- Géographie ----
ACTION_PROVINCE_CREE = 'province.cree'
ACTION_PROVINCE_MODIFIE = 'province.modifie'
ACTION_PROVINCE_SUPPRIME = 'province.supprime'

ACTION_REGION_CREE = 'region.cree'
ACTION_REGION_MODIFIE = 'region.modifie'
ACTION_REGION_SUPPRIME = 'region.supprime'

ACTION_DISTRICT_CREE = 'district.cree'
ACTION_DISTRICT_MODIFIE = 'district.modifie'
ACTION_DISTRICT_SUPPRIME = 'district.supprime'

ACTION_COMMUNE_CREE = 'commune.cree'
ACTION_COMMUNE_MODIFIE = 'commune.modifie'
ACTION_COMMUNE_SUPPRIME = 'commune.supprime'

ACTION_FOKONTANY_CREE = 'fokontany.cree'
ACTION_FOKONTANY_MODIFIE = 'fokontany.modifie'
ACTION_FOKONTANY_SUPPRIME = 'fokontany.supprime'

CATEGORIE_GEOGRAPHIE = 'geographie'

# Ajoutez à CATEGORIE_CHOICES :
# (CATEGORIE_GEOGRAPHIE, 'Géographie'),


# audit/constants.py — ajout à la fin

# ---- Parcours ----
ACTION_ATU_CREE = 'atu.cree'
ACTION_ATU_MODIFIE = 'atu.modifie'
ACTION_ATU_CLOTURE = 'atu.cloture'
ACTION_ATU_SUPPRIME = 'atu.supprime'

ACTION_ADMISSION_CREE = 'admission.cree'
ACTION_ADMISSION_MODIFIE = 'admission.modifie'
ACTION_ADMISSION_VALIDE = 'admission.valide'
ACTION_ADMISSION_ANNULE = 'admission.annule'
ACTION_ADMISSION_SUPPRIME = 'admission.supprime'

ACTION_HOSPITALISATION_CREE = 'hospitalisation.cree'
ACTION_HOSPITALISATION_SORTIE = 'hospitalisation.sortie'
ACTION_HOSPITALISATION_SUPPRIME = 'hospitalisation.supprime'

ACTION_MOUVEMENT_CREE = 'mouvement.cree'

ACTION_SORTIE_CREE = 'sortie.cree'
ACTION_SORTIE_SUPPRIME = 'sortie.supprime'

ACTION_DECES_CREE = 'deces.cree'
ACTION_DECES_MODIFIE = 'deces.modifie'
ACTION_DECES_SUPPRIME = 'deces.supprime'

CATEGORIE_PARCOURS = 'parcours'

# Ajouter à CATEGORIE_CHOICES :
# (CATEGORIE_PARCOURS, 'Parcours'),


# ---- Consultations (Visite) ----
ACTION_VISITE_CREE = 'visite.cree'
ACTION_VISITE_MODIFIE = 'visite.modifie'
ACTION_VISITE_CLOTURE = 'visite.cloture'
ACTION_VISITE_ANNULE = 'visite.annule'
ACTION_VISITE_VALIDE = 'visite.valide'
ACTION_VISITE_REJETE = 'visite.rejete'
ACTION_VISITE_SUPPRIME = 'visite.supprime'

CATEGORIE_CONSULTATION = 'consultation'

# Ajoutez à CATEGORIE_CHOICES :
# (CATEGORIE_CONSULTATION, 'Consultations'),



# audit/constants.py — ajout à la fin

# ---- Observations / Évolutions / Gabarits ----
ACTION_OBSERVATION_CREE = 'observation.cree'
ACTION_OBSERVATION_MODIFIE = 'observation.modifie'
ACTION_OBSERVATION_VALIDE = 'observation.valide'
ACTION_OBSERVATION_REJETE = 'observation.rejete'
ACTION_OBSERVATION_SUPPRIME = 'observation.supprime'

ACTION_EVOLUTION_CREE = 'evolution.cree'
ACTION_EVOLUTION_MODIFIE = 'evolution.modifie'
ACTION_EVOLUTION_VALIDE = 'evolution.valide'
ACTION_EVOLUTION_REJETE = 'evolution.rejete'
ACTION_EVOLUTION_SUPPRIME = 'evolution.supprime'

ACTION_GABARIT_CREE = 'gabarit.cree'
ACTION_GABARIT_MODIFIE = 'gabarit.modifie'
ACTION_GABARIT_SUPPRIME = 'gabarit.supprime'

ACTION_OBSERVATION_TEMPLATE_CREE = 'observation_template.cree'
ACTION_OBSERVATION_TEMPLATE_MODIFIE = 'observation_template.modifie'
ACTION_OBSERVATION_TEMPLATE_SUPPRIME = 'observation_template.supprime'

CATEGORIE_OBSERVATION = 'observation'
CATEGORIE_EVOLUTION = 'evolution'
CATEGORIE_GABARIT = 'gabarit'

# Ajoutez à CATEGORIE_CHOICES :
# (CATEGORIE_OBSERVATION, 'Observations'),
# (CATEGORIE_EVOLUTION, 'Évolutions'),
# (CATEGORIE_GABARIT, 'Gabarits'),







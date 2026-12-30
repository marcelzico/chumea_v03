# utilisateur/constants.py

PROFIL_CHOICES = [
    # ===== Côté Système / Administration =====
    ('administrateur', 'Administrateur'),
    ('administrateur_technique', 'Administrateur technique'),
    ('ressource_humaine', 'Ressource humaine'),
    ('secretaire', 'Secrétaire'),
    ('agent_accueil', "Agent d'accueil"),
    ('caissier', 'Caissier'),

    # ===== Côté Clinique =====
    ('medecin', 'Médecin'),
    ('interne', 'Interne'),
    ('etudiant_medecine', 'Étudiant en médecine'),
    ('infirmier', 'Infirmier(ère)'),
    ('paramedical', 'Paramédical'),
    ('stagiaire_paramedical', 'Stagiaire paramédical'),
    ('pharmacien', 'Pharmacien(ne)'),
    ('etudiant_pharmacien', 'Étudiant en pharmacie'),
    ('responsable_service', 'Responsable de service'),

    # ===== Cas particulier =====
    ('autre', 'Autre'),
]

# --- Familles (spec §3.4) ---
PROFILS_ADMINISTRATEUR = [
    'administrateur',
    'administrateur_technique',
    'ressource_humaine',
    'secretaire',
    'agent_accueil',
    'caissier',
]

PROFILS_CLINICIEN = [
    'medecin',
    'interne',
    'etudiant_medecine',
    'infirmier',
    'paramedical',
    'stagiaire_paramedical',
    'pharmacien',
    'etudiant_pharmacien',
    'responsable_service',
]

PROFILS_SOUS_SUPERVISION = [
    'interne',
    'etudiant_medecine',
    'stagiaire_paramedical',
    'etudiant_pharmacien',
]

SPECIALITE_CHOICES = [
    ('pediatrie', 'Pédiatrie'),
    ('gynecologie', 'Gynécologie-Obstétrique'),
    ('chirurgie', 'Chirurgie'),
    ('medecine_generale', 'Médecine générale'),
    ('neonatologie', 'Néonatologie'),
    ('anesthesie', 'Anesthésie-Réanimation'),
    ('radiologie', 'Radiologie'),
    ('laboratoire', 'Laboratoire'),
    ('pharmacie', 'Pharmacie'),
    ('sante_publique', 'Santé publique'),
    ('autre', 'Autre'),
]

TITRE_CHOICES = [
    ('', '—'),
    ('pr', 'Professeur'),
    ('dr', 'Docteur'),
    ('me', 'Maître'),
    ('m', 'Monsieur'),
    ('mme', 'Madame'),
    ('autre', 'Autre'),
]


-- =====================================================================
-- GOLD — schéma en étoile des trois faits (admissions, prescriptions, occupation des lits)
-- Schéma exact de la base gold.db fournie. Le numéro de sécurité sociale, le nom, le prénom
-- et l'adresse n'apparaissent nulle part.
-- Comptages attendus : dim_patient 2 500 + 1, fait_admission 6 000, fait_prescription 27 911,
-- dim_type_prescription 147 + 1, fait_occupation_lits 9 236.
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------- Dimensions ----------

CREATE TABLE IF NOT EXISTS dim_date (
    sk_date        INTEGER PRIMARY KEY,          -- AAAAMMJJ ; -1 = date inconnue
    nk_date        TEXT NOT NULL UNIQUE,         -- AAAA-MM-JJ
    annee          INTEGER,
    trimestre      INTEGER,
    mois           INTEGER,
    libelle_mois   TEXT,
    jour           INTEGER,
    jour_semaine   INTEGER,                      -- 1 = lundi
    libelle_jour   TEXT,
    semaine_iso    INTEGER,
    est_weekend    INTEGER CHECK (est_weekend IN (0, 1)),
    est_ferie      INTEGER CHECK (est_ferie IN (0, 1)),
    libelle_ferie  TEXT,                         -- vide hors jours fériés
    est_jour_ouvre INTEGER CHECK (est_jour_ouvre IN (0, 1)),
    saison         TEXT
);

CREATE TABLE IF NOT EXISTS dim_service (
    sk_service     INTEGER PRIMARY KEY,          -- ; -1 = service inconnu
    nk_id_service  INTEGER NOT NULL UNIQUE,
    nom_service    TEXT NOT NULL,
    type_service   TEXT
);

CREATE TABLE IF NOT EXISTS dim_patient (
    sk_patient            INTEGER PRIMARY KEY,   -- ; -1 = patient inconnu
    nk_patient_pseudo     TEXT NOT NULL UNIQUE,  -- hash(id_patient + sel), sel gardé hors du livrable
    sexe                  TEXT CHECK (sexe IN ('H', 'F', 'Inconnu')),
    tranche_age           TEXT NOT NULL,         -- 0-17, 18-39, 40-59, 60-79, 80 et plus, Inconnue
    date_naissance_invalide INTEGER NOT NULL CHECK (date_naissance_invalide IN (0, 1))   -- 1 = date de naissance aberrante (mise à vide avant le chargement)
);

CREATE TABLE IF NOT EXISTS dim_motif (
    sk_motif            INTEGER PRIMARY KEY,     -- ; -1 = non renseigné ; -2 = hors référentiel
    nk_motif            TEXT NOT NULL UNIQUE,    -- libellé normalisé
    motif               TEXT NOT NULL,
    id_scenario         TEXT,
    groupe_pathologique TEXT,
    service_cible       TEXT
);

CREATE TABLE IF NOT EXISTS dim_personnel (
    sk_personnel        INTEGER PRIMARY KEY,     -- ; -1 = prescripteur inconnu
    nk_id_personnel     INTEGER NOT NULL UNIQUE,
    role                TEXT,
    specialite          TEXT,                    -- « Non applicable » si le rôle n'est pas médecin
    service_affectation TEXT
);

CREATE TABLE IF NOT EXISTS dim_type_prescription (
    sk_type_prescription    INTEGER PRIMARY KEY, -- ; -1 = type inconnu
    nk_libelle_prescription TEXT NOT NULL UNIQUE, -- TRIM, espaces multiples → 1, MAJUSCULES Unicode, calculé avant le chargement (UPPER de SQLite ne traite que l'ASCII : 195 valeurs au lieu de 147)
    libelle_prescription    TEXT NOT NULL,       -- forme la plus fréquente du libellé normalisé
    type_prescription       TEXT                 -- médicament, examen, soin
);

-- ---------- Membres inconnus (idempotent) ----------

INSERT OR IGNORE INTO dim_date VALUES (-1, 'INCONNU', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL);
INSERT OR IGNORE INTO dim_service VALUES (-1, -1, 'Service inconnu', 'Inconnu');
INSERT OR IGNORE INTO dim_patient VALUES (-1, 'INCONNU', 'Inconnu', 'Inconnue', 1);
INSERT OR IGNORE INTO dim_motif VALUES (-1, 'NON_RENSEIGNE', 'Non renseigné', NULL, NULL, NULL);
INSERT OR IGNORE INTO dim_motif VALUES (-2, 'HORS_REFERENTIEL', 'Hors référentiel', NULL, NULL, NULL);
INSERT OR IGNORE INTO dim_personnel VALUES (-1, -1, 'Inconnu', 'Non applicable', 'Inconnu');
INSERT OR IGNORE INTO dim_type_prescription VALUES (-1, 'INCONNU', 'Type inconnu', 'Inconnu');

-- ---------- Faits ----------

-- F1 : une ligne par admission
CREATE TABLE IF NOT EXISTS fait_admission (
    id_admission       INTEGER PRIMARY KEY,      -- clé du grain : unique par construction
    sk_date_admission  INTEGER NOT NULL REFERENCES dim_date (sk_date),
    sk_patient         INTEGER NOT NULL REFERENCES dim_patient (sk_patient),
    sk_service         INTEGER NOT NULL REFERENCES dim_service (sk_service),
    sk_motif           INTEGER NOT NULL REFERENCES dim_motif (sk_motif),
    nb_admissions      INTEGER NOT NULL CHECK (nb_admissions = 1),
    duree_sejour_jours INTEGER CHECK (duree_sejour_jours >= 0),   -- vide si inconnue, jamais 0 par défaut
    statut_sejour      TEXT NOT NULL CHECK (statut_sejour IN
                         ('Terminé', 'En cours', 'Sortie non renseignée', 'Incohérent'))
);

-- F2 : une ligne par prescription ; id_admission = dimension dégénérée
CREATE TABLE IF NOT EXISTS fait_prescription (
    id_prescription      INTEGER PRIMARY KEY,    -- clé du grain : unique par construction
    id_admission         INTEGER NOT NULL,       -- dimension dégénérée, pas de table dim_admission
    sk_date_prescription INTEGER NOT NULL REFERENCES dim_date (sk_date),
    sk_service           INTEGER NOT NULL REFERENCES dim_service (sk_service),   -- service de l'admission
    sk_personnel         INTEGER NOT NULL REFERENCES dim_personnel (sk_personnel),
    sk_type_prescription INTEGER NOT NULL REFERENCES dim_type_prescription (sk_type_prescription),
    nb_prescriptions     INTEGER NOT NULL CHECK (nb_prescriptions = 1),
    hors_sejour          TEXT NOT NULL CHECK (hors_sejour IN ('OUI', 'NON'))   -- OUI si la prescription est datée hors du séjour
);

-- F3 : une ligne par service et par jour observé
CREATE TABLE IF NOT EXISTS fait_occupation_lits (
    sk_date         INTEGER NOT NULL REFERENCES dim_date (sk_date),
    sk_service      INTEGER NOT NULL REFERENCES dim_service (sk_service),
    lits_installes  INTEGER NOT NULL CHECK (lits_installes >= 0),    -- semi-additive
    lits_occupes    INTEGER NOT NULL CHECK (lits_occupes >= 0),      -- semi-additive
    taux_occupation REAL NOT NULL,                                   -- non additif : recalculer SUM / SUM
    sur_occupation  TEXT NOT NULL CHECK (sur_occupation IN ('OUI', 'NON')),   -- OUI si lits_occupes > lits_installes
    PRIMARY KEY (sk_date, sk_service)                                -- clé du grain
);

-- ---------- Index (jointures du dashboard) ----------

CREATE INDEX IF NOT EXISTS ix_fait_admission_date    ON fait_admission (sk_date_admission);
CREATE INDEX IF NOT EXISTS ix_fait_admission_service ON fait_admission (sk_service);
CREATE INDEX IF NOT EXISTS ix_fait_admission_motif   ON fait_admission (sk_motif);
CREATE INDEX IF NOT EXISTS ix_fait_admission_patient ON fait_admission (sk_patient);
CREATE INDEX IF NOT EXISTS ix_fait_prescription_date      ON fait_prescription (sk_date_prescription);
CREATE INDEX IF NOT EXISTS ix_fait_prescription_service   ON fait_prescription (sk_service);
CREATE INDEX IF NOT EXISTS ix_fait_prescription_personnel ON fait_prescription (sk_personnel);
CREATE INDEX IF NOT EXISTS ix_fait_prescription_type      ON fait_prescription (sk_type_prescription);
CREATE INDEX IF NOT EXISTS ix_fait_prescription_admission ON fait_prescription (id_admission);
CREATE INDEX IF NOT EXISTS ix_fait_occupation_service ON fait_occupation_lits (sk_service);

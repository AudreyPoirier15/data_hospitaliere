-- =====================================================================
-- Requêtes du tableau de bord — une par question métier (3 faits, 9 questions)
-- Elles s'exécutent sur la base gold (schéma de ddl_gold.sql).
-- Règles de lecture communes :
--   * Les mesures additives se somment (nb_admissions, nb_prescriptions).
--   * Les taux ne se somment jamais : on recalcule SUM(lits_occupes) / SUM(lits_installes).
--   * Les durées se moyennent sur les séjours terminés seulement (statut_sejour = 'Terminé').
--   * Les membres inconnus (-1, -2) restent visibles : ils montrent ce qui manque.
--   * Aucun nom, prénom, adresse ni numéro de sécurité sociale n'existe dans le gold.
-- Chaque requête commence par une ligne « -- == identifiant ».
-- =====================================================================


-- == F1_Q1  Combien d'admissions par mois et par service ?
SELECT d.annee,
       d.mois,
       s.nom_service,
       SUM(f.nb_admissions) AS nb_admissions
FROM fait_admission f
JOIN dim_date    d ON d.sk_date    = f.sk_date_admission
JOIN dim_service s ON s.sk_service = f.sk_service
GROUP BY d.annee, d.mois, s.nom_service
ORDER BY d.annee, d.mois, s.nom_service;


-- == F1_Q2  Quels sont les motifs et les groupes pathologiques les plus fréquents ?
-- Le membre « Non renseigné » (60 admissions sans motif dans la source) apparaît dans le classement.
SELECT COALESCE(m.groupe_pathologique, 'Non renseigné') AS groupe_pathologique,
       m.motif,
       SUM(f.nb_admissions) AS nb_admissions,
       ROUND(100.0 * SUM(f.nb_admissions) / (SELECT SUM(nb_admissions) FROM fait_admission), 1) AS pct_admissions
FROM fait_admission f
JOIN dim_motif m ON m.sk_motif = f.sk_motif
GROUP BY COALESCE(m.groupe_pathologique, 'Non renseigné'), m.motif
ORDER BY nb_admissions DESC, m.motif
LIMIT 15;


-- == F1_Q2_GROUPES  Même question, au niveau du groupe pathologique
SELECT COALESCE(m.groupe_pathologique, 'Non renseigné') AS groupe_pathologique,
       SUM(f.nb_admissions) AS nb_admissions
FROM fait_admission f
JOIN dim_motif m ON m.sk_motif = f.sk_motif
GROUP BY COALESCE(m.groupe_pathologique, 'Non renseigné')
ORDER BY nb_admissions DESC;


-- == F1_Q3  Durée moyenne de séjour par service, sur les séjours terminés
-- Les séjours en cours, sans sortie renseignée ou aux dates incohérentes ont une durée vide : exclus de la moyenne.
SELECT s.nom_service,
       COUNT(f.duree_sejour_jours)                       AS nb_sejours_termines,
       ROUND(1.0 * SUM(f.duree_sejour_jours) / COUNT(f.duree_sejour_jours), 2) AS duree_moyenne_jours
FROM fait_admission f
JOIN dim_service s ON s.sk_service = f.sk_service
WHERE f.statut_sejour = 'Terminé'
  AND f.duree_sejour_jours IS NOT NULL
GROUP BY s.nom_service
ORDER BY duree_moyenne_jours DESC;


-- == F2_Q1  Répartition des prescriptions par type (médicament, examen, soin) et par mois
-- hors_sejour : nombre de prescriptions datées hors du séjour, pour les lire avec prudence.
SELECT d.annee,
       d.mois,
       t.type_prescription,
       SUM(f.nb_prescriptions) AS nb_prescriptions,
       SUM(CASE WHEN f.hors_sejour = 'OUI' THEN 1 ELSE 0 END) AS dont_hors_sejour
FROM fait_prescription f
JOIN dim_date              d ON d.sk_date              = f.sk_date_prescription
JOIN dim_type_prescription t ON t.sk_type_prescription = f.sk_type_prescription
GROUP BY d.annee, d.mois, t.type_prescription
ORDER BY d.annee, d.mois, t.type_prescription;


-- == F2_Q2  Libellés les plus prescrits, par service (top 5 de chaque service)
SELECT nom_service, libelle_prescription, type_prescription, nb_prescriptions, rang
FROM (
    SELECT s.nom_service,
           t.libelle_prescription,
           t.type_prescription,
           SUM(f.nb_prescriptions) AS nb_prescriptions,
           ROW_NUMBER() OVER (PARTITION BY s.nom_service
                              ORDER BY SUM(f.nb_prescriptions) DESC, t.libelle_prescription) AS rang
    FROM fait_prescription f
    JOIN dim_service           s ON s.sk_service           = f.sk_service
    JOIN dim_type_prescription t ON t.sk_type_prescription = f.sk_type_prescription
    GROUP BY s.nom_service, t.libelle_prescription, t.type_prescription
)
WHERE rang <= 5
ORDER BY nom_service, rang;


-- == F2_Q3  Qui prescrit : prescriptions par rôle et par spécialité du prescripteur
-- Un rôle autre que « médecin » indique un prescripteur non médecin.
SELECT p.role,
       p.specialite,
       SUM(f.nb_prescriptions) AS nb_prescriptions
FROM fait_prescription f
JOIN dim_personnel p ON p.sk_personnel = f.sk_personnel
GROUP BY p.role, p.specialite
ORDER BY nb_prescriptions DESC, p.role, p.specialite;


-- == F3_Q1  Taux d'occupation moyen de chaque service, mois par mois
-- Taux = somme des lits occupés / somme des lits installés, sur les jours observés (jamais la moyenne des taux).
SELECT d.annee,
       d.mois,
       s.nom_service,
       COUNT(*)                                                  AS nb_jours_observes,
       SUM(f.lits_occupes)                                       AS lits_occupes_cumules,
       SUM(f.lits_installes)                                     AS lits_installes_cumules,
       ROUND(1.0 * SUM(f.lits_occupes) / SUM(f.lits_installes), 3) AS taux_occupation
FROM fait_occupation_lits f
JOIN dim_date    d ON d.sk_date    = f.sk_date
JOIN dim_service s ON s.sk_service = f.sk_service
GROUP BY d.annee, d.mois, s.nom_service
ORDER BY s.nom_service, d.annee, d.mois;


-- == F3_Q2  Services et jours en surcapacité (plus de lits occupés que de lits installés)
SELECT s.nom_service,
       d.nk_date AS jour,
       f.lits_installes,
       f.lits_occupes,
       ROUND(f.taux_occupation, 3) AS taux_occupation
FROM fait_occupation_lits f
JOIN dim_date    d ON d.sk_date    = f.sk_date
JOIN dim_service s ON s.sk_service = f.sk_service
WHERE f.sur_occupation = 'OUI'
ORDER BY f.taux_occupation DESC, d.nk_date, s.nom_service;


-- == F3_Q2_SERVICES  Nombre de jours en surcapacité par service
SELECT s.nom_service,
       SUM(CASE WHEN f.sur_occupation = 'OUI' THEN 1 ELSE 0 END) AS jours_en_surcapacite,
       COUNT(*)           AS jours_observes
FROM fait_occupation_lits f
JOIN dim_service s ON s.sk_service = f.sk_service
GROUP BY s.nom_service
ORDER BY jours_en_surcapacite DESC, s.nom_service;


-- == F3_Q3  Évolution jour après jour du taux d'occupation d'un service (paramètre :id_service)
-- Les jours absents du fichier source n'ont pas de ligne : la courbe a des trous, jamais d'interpolation.
SELECT d.nk_date AS jour,
       f.lits_installes,
       f.lits_occupes,
       ROUND(f.taux_occupation, 3) AS taux_occupation
FROM fait_occupation_lits f
JOIN dim_date    d ON d.sk_date    = f.sk_date
JOIN dim_service s ON s.sk_service = f.sk_service
WHERE s.nk_id_service = :id_service
ORDER BY d.nk_date;

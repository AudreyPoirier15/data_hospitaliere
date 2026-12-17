# Tableau de bord de l'entrepôt hospitalier — dossier de départ

Ce dossier contient tout ce qu'il faut pour construire le tableau de bord (Streamlit) sans rien demander d'autre : la base prête à lire, les requêtes SQL, la définition des indicateurs, les exigences et les pièges à éviter.

## 1. Ce qu'on attend

Une **seule page Streamlit** qui lit **uniquement** la base `gold.db` et qui contient :

- au moins **un chiffre clé et un graphique pour chacun des 3 faits** (admissions, prescriptions, occupation des lits), soit au moins 3 visualisations ;
- au moins **un filtre utile** (période ou service). Il doit marcher sur les 3 faits, ou alors la page dit clairement sur quoi il agit ;
- une **série temporelle** qui montre une saisonnalité ou une tendance, avec **1 à 2 phrases d'interprétation** écrites sous le graphique ;
- des **titres, libellés d'axes et unités** explicites (« Admissions par mois », « Taux d'occupation (%) »…) ;
- des graphiques **adaptés à la question** (pas décoratifs), avec un axe qui part de zéro pour les barres ;
- **aucun nom, prénom, adresse, numéro de sécurité sociale ni date de naissance** : ils n'existent pas dans la base, et il ne faut rien reconstituer. Les pseudonymes de patients (`nk_patient_pseudo`) ne s'affichent pas non plus, même dans une infobulle.

À rendre en retour : le fichier `.py` de l'application, un `requirements.txt` à jour, des captures d'écran de la page, et un court mode d'emploi (commande de lancement, où se trouve la base, ce que fait chaque filtre).

## 2. Contenu du dossier

| Fichier | À quoi il sert |
|---|---|
| `gold.db` | La base SQLite à lire (lecture seule). 9 tables, détaillées plus bas |
| `ddl_gold.sql` | Le schéma exact de la base (clés, contraintes, commentaires sur chaque colonne) |
| `requetes_dashboard.sql` | 11 requêtes prêtes à l'emploi, une par question. Chacune commence par une ligne `-- == identifiant` |
| `app_squelette.py` | Un point de départ qui tourne : connexion en lecture seule, chargement des requêtes, un filtre et un premier graphique. À compléter et à améliorer librement |
| `requirements.txt` | Paquets nécessaires |

## 3. Les données (schéma en étoile)

Trois tables de faits, entourées de dimensions. On relie un fait à une dimension par la clé `sk_...` (clé de substitution entière).

| Table | Rôle | Lignes | Colonnes utiles |
|---|---|---|---|
| `fait_admission` | 1 ligne par admission | 6 000 | `sk_date_admission`, `sk_service`, `sk_motif`, `sk_patient`, `nb_admissions` (toujours 1), `duree_sejour_jours`, `statut_sejour` |
| `fait_prescription` | 1 ligne par prescription | 27 911 | `sk_date_prescription`, `sk_service`, `sk_personnel`, `sk_type_prescription`, `nb_prescriptions` (toujours 1), `hors_sejour` (OUI/NON), `id_admission` |
| `fait_occupation_lits` | 1 ligne par service et par jour observé | 9 236 | `sk_date`, `sk_service`, `lits_installes`, `lits_occupes`, `taux_occupation`, `sur_occupation` (OUI/NON) |
| `dim_date` | Calendrier | 1 096 + 1 | `nk_date` (AAAA-MM-JJ), `annee`, `trimestre`, `mois`, `libelle_mois`, `jour_semaine`, `libelle_jour`, `semaine_iso`, `est_weekend`, `est_ferie`, `saison` |
| `dim_service` | Services de l'hôpital | 9 + 1 | `nom_service`, `type_service` (médecine, chirurgie, soins intensifs), `nk_id_service` |
| `dim_motif` | Motif d'admission | 38 + 2 | `motif`, `groupe_pathologique`, `service_cible` |
| `dim_type_prescription` | Libellé de prescription | 147 + 1 | `libelle_prescription`, `type_prescription` (médicament, examen, soin) |
| `dim_personnel` | Prescripteur | 126 + 1 | `role`, `specialite`, `service_affectation` |
| `dim_patient` | Patient pseudonymisé | 2 500 + 1 | `sexe`, `tranche_age` (18-39, 40-59, 60-79, 80 et plus, Inconnue) |

Jointures types :

```sql
-- admissions par mois
SELECT d.annee, d.mois, SUM(f.nb_admissions)
FROM fait_admission f JOIN dim_date d ON d.sk_date = f.sk_date_admission
GROUP BY d.annee, d.mois;
```

Les clés `-1` (et `-2` pour les motifs) sont des **membres « inconnu »** : ils représentent les valeurs manquantes. Ils restent visibles dans les graphiques (par exemple « Non renseigné » dans les motifs : 60 admissions), car cacher un manque serait malhonnête.

## 4. Les six indicateurs proposés

Une fiche par indicateur, pour que deux personnes qui le calculent obtiennent le même chiffre. Les requêtes sont dans `requetes_dashboard.sql` (identifiant entre parenthèses).

| Fait | Indicateur | Définition et calcul | Périmètre / exclusions | Unité | Graphique conseillé |
|---|---|---|---|---|---|
| Admissions | **Admissions par mois** (`F1_Q1`) | Somme de `nb_admissions`, par mois et par service | Toute la période de données, tous statuts de séjour | admissions | Courbe (série temporelle), une ligne par service ou un total |
| Admissions | **Durée moyenne de séjour** (`F1_Q3`) | Somme des durées / nombre de séjours, par service | Séjours **terminés** seulement (`statut_sejour = 'Terminé'`). Les séjours en cours, sans sortie ou aux dates incohérentes ont une durée vide et sont exclus | jours | Barres horizontales triées, axe à zéro |
| Prescriptions | **Prescriptions par type et par mois** (`F2_Q1`) | Somme de `nb_prescriptions` par type (médicament, examen, soin) | Toutes les prescriptions. La colonne `dont_hors_sejour` compte celles datées hors du séjour : à lire avec prudence | prescriptions | Barres empilées ou aires par mois |
| Prescriptions | **Libellés les plus prescrits par service** (`F2_Q2`) | Top 5 des libellés par service | Libellés déjà normalisés (147 libellés distincts) | prescriptions | Barres horizontales, un service choisi par filtre |
| Occupation | **Taux d'occupation mensuel** (`F3_Q1`) | **Somme des lits occupés / somme des lits installés**, par service et par mois | Jours observés seulement. **Ne jamais faire la moyenne des taux journaliers** | % (le calcul donne une fraction : ×100) | Courbe par mois (c'est la série temporelle la plus parlante) |
| Occupation | **Jours en surcapacité** (`F3_Q2_SERVICES`) | Nombre de jours où `sur_occupation = 'OUI'` (lits occupés > lits installés), par service | Jours observés. Le taux n'est pas plafonné à 100 % | jours | Barres par service, ou chiffre clé |

D'autres requêtes sont fournies si besoin : `F1_Q2` et `F1_Q2_GROUPES` (motifs et groupes pathologiques les plus fréquents), `F2_Q3` (prescriptions par rôle et spécialité du prescripteur), `F3_Q2` (liste des jours en surcapacité), `F3_Q3` (courbe journalière d'un service ; paramètre `:id_service`).

## 5. Les pièges (à lire avant de coder)

1. **Les taux ne s'additionnent pas et ne se moyennent pas.** Pour tout regroupement (mois, service, période filtrée), on recalcule `SUM(lits_occupes) / SUM(lits_installes)`. La colonne `taux_occupation` ne sert qu'à lire une ligne isolée.
2. **Les lits ne se somment pas dans le temps comme des quantités.** `lits_occupes` et `lits_installes` sont des photos journalières : la somme sur un mois n'a de sens que pour calculer le taux (numérateur et dénominateur), pas pour dire « il y avait N lits ».
3. **La durée de séjour se moyenne sur les séjours terminés seulement** (5 898 séjours sur 6 000). Afficher le nombre de séjours à côté de la moyenne.
4. **Période des données.** Admissions et occupation vont du 01/01/2024 au 31/10/2026. Les prescriptions vont jusqu'au 04/11/2026 : novembre 2026 est un mois à 4 jours, donc à exclure des séries mensuelles ou à signaler (sinon on lit une chute qui n'existe pas). La table `dim_date` va jusqu'au 31/12/2026 : ne pas afficher de mois vides.
5. **Jours absents.** 79 lignes service-jour manquent dans les données d'occupation. Ne pas inventer de valeurs : la courbe journalière a des trous.
6. **Petits effectifs.** Ne pas commenter une tendance sur 2 ou 3 séjours (filtre par service et par mois très fin) : afficher l'effectif ou regrouper.
7. **Un filtre doit toucher les trois faits ou dire sur lesquels il agit.** Par exemple un filtre de période s'applique à `sk_date_admission`, `sk_date_prescription` et `sk_date`. Un filtre de service s'applique à `sk_service` dans les trois faits.
8. **Lecture seule.** Ouvrir la base avec `sqlite3.connect("file:gold.db?mode=ro", uri=True)` : le tableau de bord ne modifie jamais les données.

## 6. Valeurs de contrôle (sans filtre)

Si les chiffres de la page ne correspondent pas à ceux-là, il y a une erreur de jointure ou d'agrégation.

- Admissions : **6 000** au total ; 225 en janvier 2024, 124 en juillet 2024.
- Durée moyenne de séjour : **6,03 jours** sur 5 898 séjours terminés.
- Prescriptions : **27 911** au total (médicament 16 228, examen 7 255, soin 4 428).
- Taux d'occupation global : **31,0 %** (somme des lits occupés / somme des lits installés, toute la période). En moyenne mensuelle sur les trois années : janvier 37,1 %, juillet 24,7 %.
- Jours-service en surcapacité : **73**.
- Motifs : 60 admissions « Non renseigné ».

Ces chiffres montrent une saisonnalité nette (admissions et occupation plus hautes l'hiver, plus basses l'été) : c'est la matière de la série temporelle à interpréter, avec les nombres exacts lus sur le graphique, et sans conclure plus loin que ce que trois années d'historique permettent d'affirmer.

## 7. Lancer l'application

```
pip install -r requirements.txt
streamlit run app_squelette.py
```

Le squelette cherche `gold.db` à côté du fichier, ou au chemin donné dans la variable d'environnement `GOLD_DB`.

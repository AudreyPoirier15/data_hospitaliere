# Mode d'emploi — tableau de bord de l'entrepôt hospitalier

## Ouvrir le tableau de bord

**En ligne** : https://dashboard-entrepot-hospitalier.streamlit.app

**En local** (Python 3.10 ou plus) :

```
pip install -r requirements.txt
streamlit run app_squelette.py
```

La page s'ouvre dans le navigateur à l'adresse http://localhost:8501.

## Fichiers

| Fichier | Rôle |
|---|---|
| `app_squelette.py` | L'application Streamlit (une seule page) |
| `gold.db` | La couche GOLD (SQLite), seule source de données, ouverte en **lecture seule** (`mode=ro`) |
| `.streamlit/config.toml` | Thème clair du tableau de bord |
| `requirements.txt` | Paquets nécessaires |
| `captures/` | Captures d'écran des quatre onglets |

La base est cherchée à côté de `app_squelette.py`. Pour en utiliser une autre, on définit la variable d'environnement `GOLD_DB` avec son chemin.

## Les filtres (barre latérale) et les onglets

- **Période** (de janvier 2024 à octobre 2026) : elle s'applique aux trois faits, c'est-à-dire aux dates d'admission, de prescription et d'occupation. Novembre 2026 est exclu, car il ne compte que 4 jours de prescriptions et ferait croire à une chute.
- **Services** : ils s'appliquent aux trois faits (`sk_service`). Les chiffres clés, les graphiques et les taux sont recalculés selon les services choisis.
- **Onglets** (en haut de la page, sous les chiffres clés) : Vue d'ensemble, Admissions, Prescriptions et Occupation des lits. Les filtres de la barre latérale s'appliquent à tous les onglets.
- Dans l'onglet Prescriptions, une liste sert à choisir le service dont on classe les 5 libellés les plus prescrits. Dans l'onglet Occupation des lits, une liste sert à choisir le service dont on affiche la courbe journalière.

## Ce que montre chaque onglet

- **Vue d'ensemble** : les 4 chiffres clés, la série mensuelle des admissions et son interprétation, le taux d'occupation mensuel, les jours en surcapacité par service et les prescriptions mensuelles par type.
- **Admissions** : la série mensuelle, la durée moyenne de séjour par service (séjours terminés uniquement, avec l'effectif n) et les 10 motifs les plus fréquents.
- **Prescriptions** : les barres empilées par mois et par type, ainsi que les 5 libellés les plus prescrits dans le service choisi.
- **Occupation des lits** : le taux mensuel pondéré, une carte de chaleur service × mois, les jours en surcapacité et la courbe journalière (les jours non observés restent des trous).

## Règles de calcul

- Le taux d'occupation est égal à la somme des lits occupés divisée par la somme des lits installés, recalculée pour chaque regroupement. Ce n'est jamais une moyenne de taux journaliers.
- La durée moyenne de séjour ne porte que sur les séjours terminés (`statut_sejour = 'Terminé'`).
- Les membres « inconnu » et « Non renseigné » restent comptés.
- Aucune donnée nominative n'est affichée (ni nom, ni pseudonyme de patient).

## Valeurs affichées sans filtre (janvier 2024 à octobre 2026, 9 services)

6 000 admissions · 27 910 prescriptions (27 911 en comptant le 1er au 4 novembre 2026) · 31,0 % d'occupation · 73 jours-service en surcapacité · durée moyenne de séjour de 6,03 jours sur 5 898 séjours terminés.

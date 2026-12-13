# Collecte des voisins

Depuis la racine du projet, lancer **une seule** de ces commandes à chaque collecte,
en attendant le renouvellement du quota API avant le point suivant :

```bash
python scripts/download_four_neighbors.py --point nord
python scripts/download_four_neighbors.py --point sud
python scripts/download_four_neighbors.py --point est
python scripts/download_four_neighbors.py --point ouest
```

Chaque commande fait un seul appel API et crée `data/weather_<point>_daily.csv`.
Un fichier déjà présent est conservé sans appel API ; `--force` permet de le
remplacer. Une réponse HTTP 429 arrête le script sans nouvelle tentative.
Les calculs quotidiens et les unités restent ceux du script initial (jours UTC).

Par défaut, la période couvre les dates de `data/nantes_weather_daily.csv`.
Pour fixer une période plus courte, utiliser les **mêmes dates pour chaque point** :

```bash
python scripts/download_four_neighbors.py --point nord \
  --start-date 2024-01-01 --end-date 2026-09-23
```

Une longue période peut consommer le quota même pour un seul point.
`--source-file` change le CSV définissant les dates par défaut ; `--output-dir`
change le dossier de sortie et `--output` choisit un chemin exact.

Après les quatre collectes, fusionner les fichiers sans appeler l'API :

```bash
python scripts/merge_four_neighbors.py
```

Le résultat est `data/weather_four_neighbors_daily.csv`, avec une ligne par jour
et par voisin. Par défaut, la fusion refuse les fichiers manquants, périodes différentes,
jours manquants ou dupliqués, valeurs manquantes et cellules ERA5 identiques.
`--input-dir` change le dossier d'entrée ; `--output` change le chemin de sortie.
`--intersection` autorise des périodes différentes et conserve uniquement les
dates communes à tous les points.

## Réutiliser les données Nantes déjà présentes

Pour fusionner les voisins avec l'archive horaire Nantes, sans téléchargement :

```bash
python scripts/merge_four_neighbors.py \
  --nantes-hourly-file data/nantes_weather_hourly.csv \
  --nantes-utc-offset-hours 1 --intersection
```

Cette commande produit `data/weather_five_points_daily.csv`, utilisé par les
notebooks. Elle convertit les heures Nantes d'UTC+1 fixe vers UTC, exclut les
journées incomplètes, recalcule toutes les variables quotidiennes (dont les
composantes du vent), puis conserve l'intersection des dates des cinq points.
Le décalage d'une heure de cette archive a été vérifié en retrouvant les
composantes quotidiennes du vent du précédent dataset à cinq points sur toute
leur période commune. Les valeurs météo Nantes sont conservées telles quelles ;
aucune correction de température n'est estimée. La température Nantes peut donc
garder le léger écart lié aux réglages de la collecte d'origine.
Les archives horaires et les fichiers individuels restent intacts.

## Autre source quotidienne Nantes

Les notebooks existants attendent aussi Nantes dans `weather_five_points_daily.csv`.
Pour produire ce fichier, collecter Nantes séparément avec les mêmes dates, puis
l'inclure à la fusion :

```bash
python scripts/download_four_neighbors.py --point nantes
python scripts/merge_four_neighbors.py --nantes-file data/weather_nantes_daily.csv
```

`--nantes-file` peut aussi lire les lignes Nantes d'un ancien fichier à cinq points,
avec `--intersection` si les périodes diffèrent. Choisir alors un autre chemin avec `--output` pour
préserver le fichier source. Le CSV historique `nantes_weather_daily.csv` n'a pas
les composantes `u_mean`/`v_mean` attendues et ne peut pas servir directement ici.

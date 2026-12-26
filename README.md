# Ciel ouvert – FEV (Fouille, Extraction, Visualisation)

Trafic aérien mondial 2016-2026 à partir des snapshots ADS-B Exchange (`readsb-hist`, 1er de chaque mois).

## Installation
```bash
pip install -r requirements.txt     # requests (+ orjson, optionnel mais conseillé)
```

## Pipeline
| Étape | Commande | Parallélisme |
|---|---|---|
| Téléchargement | `python main.py scrape --years 2017-2026 --months 1-12 --step 900` | 48 threads (`--workers`) |
| Grilles de densité (page *Densité*) | `python main.py grid` | 1 processus/cœur, par fichier |
| Trajectoires (page *Radar*) | `python main.py tracks --stride 1` | 1 processus/cœur, par fichier |
| Statistiques (page *Analyses*) | `python main.py stats` | 1 processus/cœur, par mois |
| Site | `python main.py serve` → http://localhost:8000 | |

Le téléchargement est reprenable : relancer la commande ignore les fichiers déjà présents.

## Deux niveaux de données (important)
- **Échelle mensuelle / carte de densité** : `--step 900` (1 snapshot/15 min, ~15 à 40 Mo/mois en gzip, selon l’année) suffit largement.
- **Vue radar animée** : à 15 min d'écart, les avions « sautent ». Télécharge plutôt une **fenêtre dense** sur les mois qui t'intéressent :
  `python main.py scrape --years 2022 --months 2 --from 12:00 --to 13:00 --step 10`
  puis `python main.py tracks --only 2022-02`. Un fichier de trajectoires fait vite plusieurs dizaines de Mo : n'en génère que pour quelques dates clés.
- Le radar charge `site/tracks/index.json` ; ajoute les mois dans le menu en relançant `tracks`.

## Fond de carte
Le menu « Fond de carte » du radar propose :
- **Hors-ligne (pays)** : défaut, aucune clé, aucune connexion.
- **CARTO sombre** : depuis 2026, CARTO exige une **clé gratuite** (sans compte, https://carto.com/basemaps/apikey/ ; sans clé, les tuiles affichent « API KEY REQUIRED »). Colle ta clé dans le champ du menu : elle est mémorisée dans le navigateur.
- **OpenStreetMap** : sans clé, fond clair. À usage léger seulement (politique d'usage d'OSM).
L'attribution du fournisseur s'affiche en bas à droite quand un fond en ligne est actif.

## Positions périmées (avions « figés »)
readsb conserve la **dernière position connue** d'un avion même si elle date de plusieurs minutes (`seen_pos` jusqu'à ~2000 s observé en 2017 ; ~17 % des relevés en vol avaient `seen_pos` > 10 s). `modules/common.py::in_air` écarte maintenant tout relevé avec `seen_pos` > `MAX_SEEN_POS` (15 s), et `extract_tracks.py` supprime les trajectoires quasi immobiles (< ~3 km sur toute la fenêtre). Une trajectoire est coupée quand l'indicatif change, après un trou de plus de 30 min (`MAX_GAP`) ou sur un saut impossible (> 1000 kt). **Après modification, relance `python main.py grid` et `python main.py tracks`** pour régénérer les données.

## Analyses
`python main.py stats` parcourt tous les snapshots et produit :
- `site/stats-data.js`, lu par la page **Analyses** : courbes par région, compagnie, type, altitude ou heure, et comparaison de deux mois. L'adresse de la page garde les réglages.
- `data/stats.csv` : toutes les valeurs, pour un tableur ou pandas (`mois, heures_couvertes, region, critere, valeur, avions_moyens, part_pct`).

Le nombre affiché est la moyenne d'avions en vol au même instant. Les régions sont des rectangles qui peuvent se chevaucher (`REGIONS` dans `modules/stats.py`). Le type d'appareil est absent d'avril à octobre 2020 : il est retrouvé grâce à l'identifiant de l'avion (hex) dans les autres mois.

## Pièges pour l'interprétation
- Le nombre d'avions captés dépend du **nombre de récepteurs bénévoles** (très variable dans le temps et selon la région) : compare une même zone avant/après un événement, jamais les totaux mondiaux.
- Les données contiennent du bruit (vitesses > 1000 kt, `alt_baro` = `"ground"`, positions `mlat`) : `modules/common.py::in_air` filtre déjà le plus gros.
- Un seul instant par jour/mois = photographie, pas tendance : croise avec plusieurs jours si possible.

## Structure
```
main.py                  # CLI
modules/scrapper.py      # téléchargement (threads, retries, reprise)
modules/extract.py       # grilles de densité (multiprocessing)
modules/extract_tracks.py# trajectoires (multiprocessing)
modules/stats.py         # statistiques par mois et région (multiprocessing)
modules/common.py        # lecture, filtres
site/                    # index.html (radar), densite.html, stats.html (analyses), données générées
data/readsb/             # snapshots bruts (ignorés par git)
```
Exemples fournis : `site/data.js` et `site/tracks/` sont générés à partir des snapshots de 2016-07 à 2026-12. `site/tracks/` (plusieurs Go) est ignoré par git : régénère-le avec `python main.py tracks`. `python main.py grid --only 2022-02` met à jour ce seul mois dans `data.js`.

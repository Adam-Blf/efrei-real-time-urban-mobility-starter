# ETL

## Sources et structure réelle constatée (04/12/2026)

| Source | Flux | Constat |
|---|---|---|
| Dott GBFS Paris | `gbfs.json` puis `free_bike_status` | GBFS 2.3, environ 5 000 vélos, TTL 300 s, un seul type `dott_bicycle` (vélo à assistance électrique, `max_range_meters` 100 000) |
| Open-Meteo | `/v1/forecast?current=...` | Bloc `current` : `temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`, heure locale Paris |

Champs véhicule utilisés : `bike_id`, `vehicle_type_id`, `lat`, `lon`, `current_fuel_percent`
(fraction 0 à 1), `current_range_meters`, `is_disabled`, `is_reserved`, `last_reported` (epoch).

## Règles de transformation (`mobility/transform.py`)

| Règle | Traitement |
|---|---|
| Identifiant absent, enregistrement non objet | ligne rejetée |
| Coordonnées absentes ou hors Île-de-France (lat 48,10 à 49,25, lon 1,40 à 3,60) | ligne rejetée |
| Batterie | fraction 0 à 1 convertie en % ; valeur entre 1 et 100 conservée comme % ; négative, > 100 ou non numérique : null |
| Autonomie | mètres convertis en km ; négative ou non numérique : null |
| `last_reported` | epoch converti en UTC ; nul, négatif ou plus de 5 min dans le futur : null |
| Booléens | `true`, `"true"`, `1` acceptés |
| Doublons de `bike_id` | conservation du `last_reported` le plus récent |
| Type absent | `unknown` |
| Météo | heure locale Paris convertie en UTC, valeurs non numériques à null |

**Disponibilité estimée** = `not is_disabled and not is_reserved`. C'est une estimation fondée
sur les indicateurs du flux, pas une garantie de disponibilité commerciale ; le dashboard
l'indique explicitement.

**Niveaux de batterie** : critique < 20 % (rouge), faible de 20 à moins de 40 % (orange),
correct à partir de 40 % (vert).

## Gestion des erreurs (`mobility/ingest.py`)

| Situation | Comportement |
|---|---|
| Dott indisponible | 3 tentatives avec attente croissante, puis run `failed` journalisé ; l'état précédent reste servi |
| Open-Meteo indisponible | snapshot stocké sans météo, run `partial` |
| Cassandra indisponible | PostgreSQL alimenté quand même, run `partial` |
| Erreur inattendue dans l'API | réponse `500 {"detail": "Internal server error"}`, jamais de trace côté client |

Chaque cycle écrit une ligne dans `ingestion_runs` (statut, nombre de véhicules, durée, erreur),
exposée par `/api/v1/ingestion/latest` et par la métrique `mobility_last_ingestion_age_seconds`.

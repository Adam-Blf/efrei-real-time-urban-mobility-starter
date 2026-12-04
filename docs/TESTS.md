# Tests, couverture et Quality Gate

## Tests

| Suite | Outil | Fichier | Couvre |
|---|---|---|---|
| Transformations ETL | pytest | `tests/test_transform.py` | unités, nulls, doublons, coordonnées, dates futures, seuils de batterie, agrégats, fichier d'exemple |
| Stockage et requêtes | pytest + SQLite en mémoire | `tests/test_store_queries.py` | remplacement atomique, KPI, filtres, distributions, période, base vide |
| Ingestion et Cassandra | pytest + session factice | `tests/test_ingest_cassandra.py` | RF=3, schéma, CL, Dott/météo/Cassandra en panne, reprise après erreur |
| API | pytest + TestClient | `tests/test_api.py` | tous les endpoints, cas critique < 20 %, 404, 422, 500 sans trace, base indisponible, métriques |
| Clients du starter | pytest | `tests/test_dott_api.py`, `tests/test_weather_api.py` | découverte GBFS, erreurs |
| Dashboard | Vitest | `frontend/src/lib/lib.test.ts` | seuils et couleurs, construction des requêtes, formats, client API |

Résultat au 04/12/2026 : 69 tests pytest et 21 tests Vitest, tous verts.

Mesure SonarQube de l'analyse lancée par Jenkins (build 6, version `1.0.0-18bd730`) :

| Indicateur | Valeur |
|---|---|
| Couverture (périmètre déclaré) | 95,3 % |
| Bugs | 0 |
| Vulnérabilités | 0 |
| Code smells | 0 |
| Security hotspots | 0 |
| Duplication | 0,0 % |
| Quality Gate `Mobility Gate` | Passed |

La couverture Python est mesurée depuis la racine (`.coveragerc`, `relative_files = True`)
pour que SonarQube rattache chaque fichier sans ambiguïté.

## Périmètre de couverture

Déclaré dans `sonar-project.properties` (`sonar.coverage.exclusions`), donc visible dans SonarQube :

| Exclu | Raison |
|---|---|
| `frontend/src/components/**`, `App.tsx`, `main.tsx` | Rendu React sans logique métier ; la logique (seuils, filtres, appels API) est extraite dans `src/lib` et testée. Le rendu est vérifié par capture Playwright |
| `starter/main.py` | Démo console du starter, non utilisée par la plateforme |
| `mobility/api/schemas.py` | Modèles Pydantic purement déclaratifs |

Tout le reste (`mobility/`, `starter/api/`, `frontend/src/lib/`) entre dans le calcul.

## Quality Gate `Mobility Gate`

Créée par l'API SonarQube et assignée au projet `urban-mobility` (webhook `jenkins` vers
`/sonarqube-webhook/` pour renvoyer le verdict au pipeline) :

| Condition | Seuil bloquant |
|---|---|
| Couverture globale | < 80 % |
| Couverture du nouveau code | < 80 % |
| Note de fiabilité du nouveau code | pire que A |
| Note de sécurité du nouveau code | pire que A |
| Note de maintenabilité du nouveau code | pire que A |
| Security hotspots du nouveau code revus | < 100 % |
| Duplication du nouveau code | > 3 % |

Le stage Jenkins `Analyse qualité` attend le verdict (`waitForQualityGate abortPipeline: true`) :
un échec arrête le pipeline avant toute construction ou publication d'image.

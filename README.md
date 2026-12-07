# Real-Time Urban Mobility Intelligence

Projet individuel, module « Intégration continue et déploiement continu », Master 2 DE2, EFREI.
Auteur : Adam Beloucif. Fork du starter kit `Santoudllo/efrei-real-time-urban-mobility-starter`.

Plateforme de suivi des vélos Dott en libre-service à Paris, enrichis par la météo Open-Meteo :
collecte toutes les 5 minutes, ETL Pandas, PostgreSQL (état courant) et Cassandra RF=3
(historique), API FastAPI, dashboard React + TypeScript, livrés par Jenkins sur un cluster
K3s de 3 nœuds AWS, supervisés par Prometheus et Grafana.

| Accès | Adresse |
|---|---|
| Dashboard métier | https://mobility.13-39-201-22.sslip.io |
| API (Swagger) | https://mobility.13-39-201-22.sslip.io/docs |
| Health check | https://mobility.13-39-201-22.sslip.io/health |
| Grafana (supervision) | https://grafana.13-39-201-22.sslip.io (identifiants fournis à part) |
| Jenkins | http://51.44.125.162:8080 (identifiants fournis à part) |
| SonarQube | http://51.44.125.162:9000 (accès restreint à l'IP d'administration) |
| Pipeline vert de référence | build #8, version `1.0.0-e2c872b` ([historique](docs/evidence/jenkins-builds.txt)) |
| Images Docker Hub | [adamblf/mobility-backend](https://hub.docker.com/r/adamblf/mobility-backend), [adamblf/mobility-frontend](https://hub.docker.com/r/adamblf/mobility-frontend) |

## Architecture

```mermaid
flowchart LR
  subgraph Sources
    D[Dott GBFS Paris]
    W[Open-Meteo]
  end
  subgraph K3s["Cluster K3s, 3 nœuds EC2 m7i-flex.large"]
    E[CronJob ETL<br/>toutes les 5 min]
    P[(PostgreSQL<br/>état courant + agrégats)]
    C[(Cassandra x3<br/>StatefulSet RF=3)]
    A[API FastAPI x2]
    F[Dashboard React x2]
    I[Traefik + cert-manager]
    M[Prometheus + Grafana]
  end
  subgraph CI["Nœud CI EC2"]
    J[Jenkins]
    S[SonarQube]
  end
  GH[GitHub dev] -->|poll / webhook| J
  J --> S
  J -->|push images| DH[Docker Hub]
  J -->|kubectl apply -k| K3s
  D --> E
  W --> E
  E --> P
  E --> C
  P --> A
  A --> F
  I --> F
  I --> A
  M -. scrape .-> A
```

Détails : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Organisation du dépôt

| Chemin | Rôle |
|---|---|
| `mobility/` | Package Python : extraction, transformations, stockages, ingestion, API |
| `starter/` | Clients Dott et Open-Meteo du starter kit, réutilisés par l'ETL |
| `frontend/` | Dashboard React + TypeScript (Vite, Recharts, React Leaflet) |
| `tests/` | Tests pytest (ETL, règles métier, stockages, API, cas d'erreur) |
| `docker/` | Dockerfiles backend et frontend, configuration nginx |
| `k8s/` | Manifests Kubernetes (kustomize) et amorçage du cluster |
| `cassandra/` | Scénarios de cohérence ONE/QUORUM/ALL et résultats |
| `monitoring/` | kube-prometheus-stack (HelmChart K3s) et tableau Grafana |
| `infra/aws/` | Pile CloudFormation (3 nœuds K3s + nœud CI) |
| `infra/ci/` | Jenkins (configuration as code) et SonarQube en Docker Compose |
| `specs/` | Spécification : constitution, spec, plan, tâches |
| `Jenkinsfile` | Pipeline CI/CD |

## Démarrage local

```bash
python -m venv .venv && . .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
DATABASE_URL=sqlite:///./local.db python -m mobility.ingest     # une collecte réelle
DATABASE_URL=sqlite:///./local.db uvicorn mobility.api.app:app --port 8000
cd frontend && npm ci && npm run dev                  # http://localhost:5173
pytest --cov=mobility --cov=starter                   # tests backend
cd frontend && npm test                               # tests frontend
```

Variables d'environnement : [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Documentation

| Document | Contenu |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Composants, flux, rôle de chaque stockage, choix techniques |
| [ETL.md](docs/ETL.md) | Sources, structure réelle, règles de nettoyage et de normalisation |
| [CONFIGURATION.md](docs/CONFIGURATION.md) | Variables d'environnement, secrets, credentials Jenkins |
| [TESTS.md](docs/TESTS.md) | Tests, couverture, périmètre exclu, Quality Gate |
| [PIPELINE.md](docs/PIPELINE.md) | Étapes Jenkins, déclenchement, traçabilité des images |
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | Infrastructure AWS, K3s, déploiement, mise à jour, rollback |
| [CASSANDRA.md](docs/CASSANDRA.md) | Keyspace RF=3, topologie, RF vs CL, protocole et résultats des scénarios |
| [MONITORING.md](docs/MONITORING.md) | Prometheus, Grafana, lecture des indicateurs |
| [DEMO.md](docs/DEMO.md) | Déroulé de la vidéo de 10 minutes ([la vidéo](https://drive.google.com/file/d/13iVWvtCTowT4eCENSytXJ_SoUWAuqFe5/view?usp=sharing)) |
| [CONFORMITE.md](docs/CONFORMITE.md) | Exigence par exigence du cahier des charges, avec sa preuve |
| [evidence/](docs/evidence) | Preuves d'exécution : journal Jenkins, SonarQube, Prometheus, état du cluster, captures |

## Code externe réutilisé

- Clients `starter/api/dott_api.py` et `starter/api/weather_api.py` : starter kit du formateur, conservés et couverts par les tests.
- Chart Helm `kube-prometheus-stack` (prometheus-community) et manifest `cert-manager` : utilisés tels quels, configurés ici.
- Image `cassandra:4.1` officielle, image `jenkins/jenkins:lts-jdk21` étendue (Docker CLI, kubectl, Python, Node).

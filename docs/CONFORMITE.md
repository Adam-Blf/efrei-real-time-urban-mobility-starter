# Conformité au cahier des charges

Référence : cahier des charges « Real-Time Urban Mobility Intelligence », M2 DE2 EFREI,
version révisée du 04/12/2026. Chaque ligne renvoie à l'exigence et à sa preuve dans le dépôt.

## 1. Objectifs

| Objectif | Réalisation | Preuve |
|---|---|---|
| Git, GitHub, historique lisible | Fork personnel, branche `dev`, commits en anglais, un par fonctionnalité | `git log` sur `dev` |
| CI pilotée par Jenkins | Job `urban-mobility`, Jenkinsfile 8 étapes, configuration as code | `docs/evidence/06-jenkins-job.png` (Stage View), `07-jenkins-build-8.png`, `jenkins-builds.txt` |
| Tests et qualité SonarQube | 71 pytest, 21 Vitest, Quality Gate `Mobility Gate` Passed | `docs/evidence/08-sonarqube.png`, `docs/evidence/sonarqube.txt` |
| Images publiées sur Docker Hub | `adamblf/mobility-backend`, `adamblf/mobility-frontend` | `docs/evidence/04-dockerhub-backend.png`, `05-dockerhub-frontend.png` |
| Déploiement automatique distant | Stage `Déploiement` vers K3s sur 3 EC2 AWS | `docs/evidence/jenkins-builds.txt` |
| Orchestration Kubernetes | Deployments, StatefulSets, Services, Ingress, CronJob | `k8s/base/`, `docs/evidence/cluster-state.md` |
| Réplication Cassandra, niveaux de cohérence | RF=3 sur 3 nœuds, 5 scénarios exécutés | `docs/CASSANDRA.md`, `cassandra/results/` |
| Prometheus et Grafana | kube-prometheus-stack, tableau versionné | `docs/evidence/09-grafana.png`, `docs/evidence/prometheus.md` |
| Solution sécurisée, documentée, reproductible | Secrets hors Git, docs complètes, infra as code | `docs/CONFIGURATION.md`, `docs/DEPLOYMENT.md`, `infra/aws/stack.yaml` |

**Résultat attendu** (un push déclenche tests, qualité, images et déploiement) : obtenu.
Le build #8, vert de bout en bout, a publié `1.0.0-e2c872b` et déployé sur le cluster
(`/health` renvoyait cette version pendant la démonstration).

## 2. Sujet, périmètre et données

| Exigence | Réalisation | Preuve |
|---|---|---|
| 2.2 Dott GBFS Paris et Open-Meteo | `starter/api/*`, `mobility/ingest.py` | `docs/ETL.md` |
| Structure réelle vérifiée, erreurs, valeurs manquantes, transformations documentées | GBFS 2.3 constaté, règles par champ | `docs/ETL.md` |
| Données d'exemple seulement pour les essais | `data/sample.json` utilisé uniquement en test | `tests/test_transform.py` |
| 2.3 Collecte périodique | CronJob `*/5 * * * *` | `k8s/base/etl-cronjob.yaml` |
| ETL : nettoyage, transformation, normalisation | `mobility/transform.py` | `tests/test_transform.py` |
| PostgreSQL (courant, agrégats) et Cassandra (snapshots historiques) | `pg_store.py`, `cassandra_store.py` | `docs/ARCHITECTURE.md` |
| API FastAPI | `mobility/api/` | `docs/evidence/03-api-swagger.png` |
| Dashboard métier interactif | React + TypeScript | `docs/evidence/01-dashboard.png` |
| Conteneurisation et déploiement distant | 2 images, K3s sur AWS | `docker/`, `k8s/` |

## 3. Démarrage et dépôt

| Exigence | Réalisation |
|---|---|
| Fork personnel du dépôt de référence | `Adam-Blf/efrei-real-time-urban-mobility-starter` |
| Travail sur la branche `dev`, push réguliers | `dev` suivie par Jenkins ; branche de fonctionnalité fusionnée en avance rapide |
| Dépôt accessible au formateur | fork public |

## 4. Architecture cible

| Domaine | Technologie exigée | Retenue |
|---|---|---|
| Versionnement | Git, GitHub, `dev` | oui |
| Collecte et ETL | Python, Pandas, Dott, Open-Meteo | oui |
| Stockage | PostgreSQL et Cassandra | PostgreSQL 16, Cassandra 4.1 |
| Backend | FastAPI | oui |
| Dashboard | Streamlit ou React | React + TypeScript |
| CI/CD et qualité | Jenkins, Jenkinsfile, tests, SonarQube, Quality Gate | oui |
| Conteneurs et registre | Docker, Docker Hub | oui (Docker Compose pour la CI) |
| Orchestration | Kubernetes, StatefulSet, Services, stockage persistant | K3s, PVC `local-path` |
| Déploiement | VPS ou cloud, SSH, Kubernetes | AWS EC2 eu-west-3 |
| Supervision | Prometheus et Grafana | oui, distinct du dashboard métier |

## 5. Travaux à réaliser

### 5.1 Collecte, ETL, stockage

| Exigence | Preuve |
|---|---|
| Collecte Dott et météo, exécution périodique | `mobility/ingest.py`, CronJob |
| Types, nulls, doublons, coordonnées, dates | `transform.clean_vehicles`, `tests/test_transform.py` |
| Batterie en %, autonomie en km | `normalize_battery`, `meters_to_km` |
| Erreurs réseau, réponses invalides, indisponibilités | retries, statuts `failed` et `partial`, `tests/test_ingest_cassandra.py` |
| Rôle de chaque stockage et stratégie d'alimentation | `docs/ARCHITECTURE.md` |
| Règle de disponibilité explicitée, non présentée comme garantie | `docs/ETL.md`, mention sur le dashboard |

### 5.2 API

| Exigence | Preuve |
|---|---|
| Données des KPI, graphiques, filtres, carte | `/api/v1/kpis`, `/vehicles`, `/stats/*`, `/timeseries` |
| Endpoints documentés, réponses cohérentes, gestion des erreurs | OpenAPI `/docs`, erreurs `{"detail": ...}` sans trace, `tests/test_api.py` |
| Paramètres de filtrage | `battery_min/max`, `range_min/max`, `available`, `vehicle_type`, `start/end` |
| Health check | `/health` (base de données incluse), `/livez` |

### 5.3 Dashboard

| Exigence | Réalisation |
|---|---|
| KPI : total, disponibles, batterie moyenne, critiques < 20 %, désactivés, réservés, autonomie moyenne | 8 indicateurs : les 7 exigés plus « faibles 20 à 40 % » |
| Graphiques : répartition batterie, distribution autonomies, évolution batterie moyenne, évolution critiques, répartition statuts | 5 graphiques, plus disponibles et température |
| Carte, couleur selon la batterie, fiche au clic | Leaflet, rouge, orange, vert, popup détaillé |
| Filtres : batterie, autonomie, disponibilité, type, période | oui |
| Actualisation automatique ou manuelle, date de dernière ingestion | auto 60 s, bouton, horodatage et âge |
| Afficher rapidement les véhicules < 20 % | un bouton, `docs/evidence/02-dashboard-critiques.png` |
| Données issues de l'API, pas codées en dur | `frontend/src/lib/api.ts` |

### 5.4 Tests et SonarQube

| Exigence | Preuve |
|---|---|
| Tests ETL, règles métier, endpoints, comportements critiques | `tests/`, `frontend/src/lib/lib.test.ts` |
| Exécution dans Jenkins, rapport de couverture | stage `Tests`, JUnit, `coverage.xml`, lcov |
| Couverture ≥ 80 % visible dans SonarQube | 95,3 % (« Required ≥ 80.0% »), `docs/evidence/08-sonarqube.png` |
| Bugs, vulnérabilités, smells, duplications, couverture | 0, 0, 0, 0 %, 95,3 % |
| Quality Gate qui bloque le pipeline | contrôle explicite, builds #3 à #5 bloqués avant le build Docker |
| Rapport correspondant à la version analysée | `sonar.projectVersion` = tag, `sonar.scm.revision` = commit |
| Périmètre exclu expliqué | `docs/TESTS.md`, `sonar-project.properties` |

### 5.5 Jenkins

Les 8 étapes demandées (Checkout, Préparation, Tests, Analyse qualité, Build Docker,
Publication, Déploiement, Vérification) existent sous ces noms dans le `Jenkinsfile`.
Voir `docs/PIPELINE.md`.

### 5.6 Docker et Docker Hub

| Exigence | Preuve |
|---|---|
| Dockerfiles des composants | `docker/backend.Dockerfile`, `docker/frontend.Dockerfile` |
| Images reproductibles, éléments inutiles limités | multi-étapes, `.dockerignore`, utilisateurs non root |
| Tags explicites et traçables | `1.0.0-<sha>` et `1.0.0`, labels OCI |
| Publication sur Docker Hub | pages Docker Hub en capture |
| Récupérables et exécutables sur un environnement distinct | `docs/evidence/docker-hub-pull-run.md` (pull et exécution sur un nœud distinct du CI), les nœuds K3s tirent les images depuis Docker Hub |
| Aucun secret dans les images ni le dépôt | `.dockerignore`, Secrets K8s et fichiers CI hors Git |

### 5.7 Kubernetes sur cloud

| Exigence | Preuve |
|---|---|
| Cluster réel sur cloud | K3s sur 3 EC2, `infra/aws/stack.yaml` |
| Nœuds, réseau, accès, stockage persistant préparés | CloudFormation, security groups, PVC |
| Manifests | `k8s/base/` (kustomize) |
| Deployments stateless, Services | `api.yaml`, `frontend.yaml` |
| ConfigMaps et Secrets, rien de sensible en clair dans Git | `config.yaml`, Secret créé par `k8s/bootstrap-cluster.sh` |
| Probes, ressources, stratégie de redémarrage | readiness et liveness, requests et limits, `restartPolicy` |
| Mise à jour automatique depuis Docker Hub | stage `Déploiement` |
| Vérification pods, services, volumes, endpoints | stage `Vérification`, `docs/evidence/cluster-state.md` |
| Procédure de mise à jour et de retour arrière | `docs/DEPLOYMENT.md` sections 5 et 6 |
| URL de démonstration | https://mobility.13-39-201-22.sslip.io |

### 5.8 Cassandra

| Exigence | Preuve |
|---|---|
| StatefulSet 3 réplicas, stockage persistant par pod | `k8s/base/cassandra.yaml` |
| Service headless | `clusterIP: None` |
| Keyspace RF = 3 | `DESCRIBE KEYSPACE` dans `docs/evidence/cluster-state.md` |
| Topologie et répartition des réplicas | `nodetool status`, `nodetool getendpoints` |
| RF ou CL expliqué | `docs/CASSANDRA.md` |
| Scénarios 1 à 5 exécutés, commande, CL, état des nœuds, résultat, interprétation | `cassandra/results/scenarios-20261204T152700Z.md`, `docs/CASSANDRA.md` |
| Limite des CL face aux conflits applicatifs | section dédiée de `docs/CASSANDRA.md` |

### 5.9 Supervision

| Exigence | Preuve |
|---|---|
| Prometheus collecte des métriques pertinentes | `docs/evidence/prometheus.md` |
| Grafana avec au moins un tableau | `monitoring/grafana-dashboard.json` (12 panneaux) |
| Pod indisponible, Cassandra non joignable, dégradation des ressources | panneaux dédiés, `docs/MONITORING.md` |
| Différence entre dashboard métier et supervision | `docs/MONITORING.md` |

## 6. Exigences de qualité, sécurité, exploitation

| Exigence | État |
|---|---|
| Couverture ≥ 80 % dans SonarQube | 95,3 % sur la dernière analyse |
| Quality Gate Passed, pipeline bloqué si échec | oui |
| Automatisation par Jenkins | oui |
| Traçabilité commit ↔ image | oui |
| Déploiement distant accessible | oui |
| Aucun secret dans Git, logs, images, livrables | diffs et journaux relus, Jenkins masque les credentials |
| Résilience | retries, health checks, PVC, rolling updates, ETL qui continue sans Cassandra |
| Cassandra RF=3, tests ONE/QUORUM/ALL | oui |
| Kubernetes déclaratif | oui |
| Monitoring | oui |
| Documentation et reproductibilité | `README.md`, `docs/` |

## 7. Livrables

| Livrable | Emplacement |
|---|---|
| Dépôt GitHub | https://github.com/Adam-Blf/efrei-real-time-urban-mobility-starter (branche `dev`) |
| Pipeline Jenkins | `Jenkinsfile`, `docs/evidence/06-jenkins-job.png`, `docs/evidence/jenkins-builds.txt` |
| Tests et SonarQube | `tests/`, `docs/TESTS.md`, `docs/evidence/08-sonarqube.png` |
| Images Docker | https://hub.docker.com/r/adamblf/mobility-backend, https://hub.docker.com/r/adamblf/mobility-frontend |
| Déploiement Kubernetes | `k8s/`, `docs/DEPLOYMENT.md`, `docs/evidence/cluster-state.md` |
| Cassandra | `docs/CASSANDRA.md`, `cassandra/` |
| Dashboard métier | URL de démo, `docs/evidence/01-dashboard.png`, `02-dashboard-critiques.png`, `11-fiche-vehicule.png` |
| Monitoring | `monitoring/`, `docs/MONITORING.md`, `docs/evidence/09-grafana.png`, `docs/evidence/prometheus.md` |
| Documentation | `README.md`, `docs/` |
| Vidéo de 10 minutes | https://drive.google.com/file/d/13iVWvtCTowT4eCENSytXJ_SoUWAuqFe5/view?usp=sharing, déroulé dans `docs/DEMO.md` |

## 8. Règles de remise

| Règle | Respect |
|---|---|
| Aucun secret publié | oui ; les mots de passe Jenkins, SonarQube et Grafana sont transmis à part |
| Code externe compris, adapté, signalé | section « Code externe réutilisé » du README |
| Travail individuel | oui, aucun co-auteur |

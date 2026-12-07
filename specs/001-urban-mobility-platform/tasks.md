# Tasks: Real-Time Urban Mobility Intelligence

**Input**: [spec.md](spec.md), [plan.md](plan.md)
**État au 2026-12-04** : `[X]` fait et vérifié, `[ ]` reste à faire.

## Phase 1 : Setup

- [X] T001 Fork, clone, branche `001-urban-mobility-platform` depuis `dev`
- [X] T002 Constitution, spec clarifiée, plan
- [X] T003 `.gitattributes` (LF), `.gitignore`, `.dockerignore`, `requirements*.txt`, `VERSION`

## Phase 2 : Fondations (bloquant)

- [X] T004 `mobility/config.py` variables d'environnement
- [X] T005 `mobility/pg_store.py` schéma PostgreSQL et écritures
- [X] T006 `mobility/cassandra_store.py` keyspace RF=3, tables, écriture à CL configurable

## Phase 3 : US1 et US2, dashboard métier (P1, P2)

- [X] T007 [US1] `mobility/transform.py` nettoyage, unités, disponibilité estimée, agrégats
- [X] T008 [US1] `mobility/ingest.py` orchestration, retries, statuts `success/partial/failed`
- [X] T009 [US1] `mobility/queries.py` + `mobility/api/` endpoints filtrés, health, metrics
- [X] T010 [US1] Tests pytest ETL, stockage, ingestion, API (69 tests, 89 %)
- [X] T011 [US1] Dashboard React TS : KPI, carte, filtres, cas critique < 20 %, rafraîchissement
- [X] T012 [US2] Graphiques et séries temporelles avec filtre de période
- [X] T013 [US1] Tests Vitest de `src/lib` (21 tests, 100 % des lignes)

## Phase 4 : US3, livraison continue (P1)

- [X] T014 [US3] Dockerfiles backend et frontend, images non root, labels OCI
- [X] T015 [US3] Pile CloudFormation : 3 nœuds K3s + nœud CI (`urban-mobility-v2`)
- [X] T016 [US3] Jenkins JCasC + SonarQube en Docker Compose sur le nœud CI
- [X] T017 [US3] `Jenkinsfile` 8 étapes, `sonar-project.properties`
- [X] T018 [US3] Manifests K8s (kustomize), cert-manager, Secret PostgreSQL hors Git
- [X] T019 [US3] Tokens Docker Hub et SonarQube écrits sur le nœud CI (action d'Adam)
- [X] T020 [US3] Quality Gate `Mobility Gate` et webhook SonarQube vers Jenkins
- [X] T021 [US3] Premier pipeline vert de bout en bout (build #8, `1.0.0-e2c872b`)
- [X] T021b Captures Jenkins, SonarQube, Docker Hub, dashboard, Grafana (`docs/evidence/`)

## Phase 5 : US4, Cassandra (P1)

- [X] T022 [US4] StatefulSet 3 réplicas, anti-affinité, PVC, service headless
- [X] T023 [US4] `cassandra/scenarios.sh` exécuté, résultats consignés
- [X] T024 [US4] `docs/CASSANDRA.md` RF ou CL, interprétation des 5 scénarios

## Phase 6 : US5, supervision (P3)

- [X] T025 [US5] kube-prometheus-stack (HelmChart K3s), PodMonitor API
- [X] T026 [US5] Tableau Grafana versionné, 12 panneaux

## Phase 7 : Finition

- [X] T027 Documentation : README, architecture, ETL, configuration, tests, pipeline, déploiement, monitoring, démo
- [ ] T028 Vidéo de 10 minutes enregistrée par Adam (`docs/DEMO.md`)
- [ ] T029 Remise : lien du dépôt, liens Docker Hub, URL de démo

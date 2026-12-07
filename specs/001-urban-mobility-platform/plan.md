# Implementation Plan: Real-Time Urban Mobility Intelligence

**Branch**: `001-urban-mobility-platform` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Collecte Dott GBFS + Open-Meteo toutes les 5 min (CronJob), ETL Pandas, écriture PostgreSQL
(état courant + agrégats) et Cassandra (snapshots, RF=3), API FastAPI, dashboard React TS,
le tout livré par Jenkins (pytest + SonarQube + `docker build` amd64 + Docker Hub + kubectl)
sur un cluster K3s de 3 nœuds EC2 AWS, supervisé par Prometheus et Grafana.

## Technical Context

**Language/Version**: Python 3.12, TypeScript 5 (Node 22 pour le build)
**Primary Dependencies**: requests, pandas, SQLAlchemy 2 (Core) + psycopg 3, cassandra-driver, FastAPI, prometheus-fastapi-instrumentator ; React 19, Vite, Recharts, React Leaflet
**Storage**: PostgreSQL 16 (état courant, agrégats, météo) ; Cassandra 4.1 (snapshots véhicules)
**Testing**: pytest + pytest-cov (coverage.xml pour Sonar), SQLite en mémoire pour la couche SQL, faux session Cassandra ; Vitest pour les fonctions pures du front
**Target Platform**: K3s sur Ubuntu 24.04 amd64 (EC2 `m7i-flex.large`)
**Project Type**: web application (backend + ETL + frontend)
**Performance Goals**: `/api/v1/vehicles` filtré < 500 ms pour 5 000 véhicules ; ingestion < 60 s
**Constraints**: 4 instances `m7i-flex.large` (2 vCPU, 8 Go chacune), 3 Cassandra à 1 Go de heap ; zéro secret versionné
**Scale/Scope**: environ 5 000 véhicules par snapshot, 288 snapshots par jour

## Constitution Check

| Principe | Respect |
|---|---|
| I. Données réelles | ETL sur sources live, `sample.json` réservé aux tests |
| II. Pipeline vert | Quality Gate `waitForQualityGate abortPipeline: true` avant build |
| III. Traçabilité | tag `${VERSION}-${GIT_COMMIT[0..6]}`, `kubectl set image` sur ce tag |
| IV. Zéro secret | `withCredentials`, Secrets K8s créés par script hors Git, `.example` seuls |
| V. Résilience | `/health`, probes, limites, retry sources, `/metrics` |
| VI. Simplicité | un module par responsabilité, fichiers < 300 lignes |

## Project Structure

```text
mobility/                 # package Python unique (ETL + API)
  config.py               # variables d'environnement
  sources.py              # extraction Dott + Open-Meteo (réutilise starter/api)
  transform.py            # nettoyage, normalisation, agrégats (fonctions pures)
  pg_store.py             # schéma + lecture/écriture SQL (SQLAlchemy Core)
  cassandra_store.py      # keyspace RF=3, écriture snapshots, CL configurable
  ingest.py               # orchestration ETL (point d'entrée CronJob)
  api/app.py, routes.py, schemas.py, deps.py
frontend/                 # Vite + React + TS
docker/                   # backend.Dockerfile (API + ETL), frontend.Dockerfile, nginx.conf
k8s/                      # namespace, postgres, cassandra, api, etl-cronjob, frontend, ingress
monitoring/               # values Prometheus/Grafana, dashboard JSON
cassandra/                # scénarios de cohérence (script + résultats)
infra/                    # bootstrap VM (cloud-init, K3s, Jenkins, SonarQube)
Jenkinsfile, sonar-project.properties, docs/
```

**Structure Decision**: un seul package Python partagé par l'ETL et l'API (deux images, même
code), le frontend à part. `starter/` conservé et couvert.

## Data Model

PostgreSQL : `vehicles_current` (PK bike_id), `snapshot_aggregates` (PK snapshot_ts),
`weather_observations` (PK observed_at), `ingestion_runs` (statut, durée, erreurs).

Cassandra : `mobility.vehicle_snapshots` PRIMARY KEY ((snapshot_date), snapshot_ts, bike_id),
clustering DESC sur `snapshot_ts` : partition par jour, lecture d'une journée triée.
`mobility.vehicle_history` PRIMARY KEY ((bike_id), snapshot_ts) pour l'historique d'un vélo.

## Complexity Tracking

| Écart | Raison | Alternative rejetée |
|---|---|---|
| 3 pods Cassandra sur 3 nœuds | Anti-affinité par `kubernetes.io/hostname`, un pod par machine | 3 pods sur un seul nœud : réplication seulement théorique |
| Jenkins hors K3s (Docker) | Jenkins a besoin du moteur Docker pour construire et pousser les images | Kaniko : plus lent, plus fragile en 57 h |

# Architecture

## Composants

| Composant | Technologie | Déploiement | Rôle |
|---|---|---|---|
| ETL | Python 3.12, Pandas, requests | CronJob K8s `*/5 * * * *` | Collecte Dott + Open-Meteo, nettoyage, chargement des deux bases |
| PostgreSQL | postgres:16-alpine | StatefulSet 1 réplica, PVC 5 Gi | État courant de la flotte, agrégats par snapshot, météo, journal d'ingestion |
| Cassandra | cassandra:4.1 | StatefulSet 3 réplicas, 1 par nœud, PVC 5 Gi chacun | Historique complet des snapshots véhicule, RF=3 |
| API | FastAPI, SQLAlchemy Core | Deployment 2 réplicas | KPI, véhicules filtrés, distributions, séries temporelles, météo, `/health`, `/metrics` |
| Dashboard | React 19 + TypeScript, Vite, Recharts, React Leaflet | Deployment 2 réplicas (nginx non root) | Tableau de bord métier |
| Ingress | Traefik (K3s) + cert-manager Let's Encrypt | DaemonSet K3s | HTTPS, routage `/api` vers l'API, `/` vers le dashboard |
| Supervision | kube-prometheus-stack | HelmChart K3s | Prometheus, Grafana, kube-state-metrics, node-exporter |
| CI | Jenkins (JCasC) + SonarQube + PostgreSQL | Docker Compose sur le nœud CI | Pipeline, qualité, Quality Gate |

## Infrastructure

Pile CloudFormation `infra/aws/stack.yaml`, région `eu-west-3` (Paris), compte AWS en forfait
gratuit avec crédits : seul `m7i-flex.large` (2 vCPU, 8 Go) est autorisé, d'où 4 instances :

| Instance | Rôle |
|---|---|
| `mobility-k3s-server` | Plan de contrôle K3s + charge de travail, IP élastique |
| `mobility-k3s-agent-1`, `mobility-k3s-agent-2` | Nœuds de travail K3s |
| `mobility-ci` | Jenkins + SonarQube, IP élastique |

Chaque pod Cassandra est sur un nœud différent (anti-affinité obligatoire) : les trois réplicas
sont donc sur trois machines distinctes.

## Rôle de chaque stockage

**PostgreSQL** répond aux questions du dashboard sur l'instant présent : une ligne par véhicule
(`vehicles_current`, remplacée de façon atomique à chaque ingestion) et une ligne d'agrégats par
snapshot (`snapshot_aggregates`) pour les courbes d'évolution. Ce sont des requêtes relationnelles
avec filtres multiples, adaptées à SQL.

**Cassandra** conserve chaque observation de chaque véhicule dans le temps, un volume qui croît
d'environ 1,45 million de lignes par jour. Deux tables orientées requêtes :

| Table | Clé primaire | Requête servie |
|---|---|---|
| `vehicle_snapshots` | `((snapshot_date), snapshot_ts, bike_id)` | tous les véhicules d'une journée, triés par heure |
| `vehicle_history` | `((bike_id), snapshot_ts)` | historique d'un vélo |

**Alimentation** : il n'y a pas de réplication native PostgreSQL vers Cassandra. L'ETL écrit
explicitement dans les deux bases à chaque cycle : PostgreSQL d'abord (source de l'API), puis
Cassandra en `QUORUM`. Si Cassandra est indisponible, l'ingestion est marquée `partial` et l'état
courant reste à jour.

## Choix techniques

| Choix | Raison |
|---|---|
| Un seul package Python pour l'ETL et l'API | Une image backend, même code testé, deux points d'entrée |
| SQLAlchemy Core plutôt qu'un ORM | Requêtes explicites, tests sur SQLite en mémoire |
| React + TypeScript | Typage de bout en bout des réponses de l'API |
| K3s | Kubernetes certifié et léger, Traefik et helm-controller inclus |
| sslip.io | Nom DNS public sans dépendre d'un registrar, certificat Let's Encrypt valide |
| Jenkins hors cluster | Accès au moteur Docker pour construire les images, isolé de la production |

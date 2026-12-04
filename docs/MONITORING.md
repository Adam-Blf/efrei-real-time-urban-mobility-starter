# Supervision technique

## Dashboard métier ou supervision : deux outils distincts

| | Dashboard métier (React) | Supervision (Grafana) |
|---|---|---|
| Public | opérateur de flotte | exploitant de la plateforme |
| Question | « quels vélos recharger ? » | « la plateforme fonctionne-t-elle ? » |
| Données | véhicules, batterie, météo (PostgreSQL via l'API) | métriques techniques (Prometheus) |
| Exemple | 482 vélos sous 20 % | 1 pod Cassandra non prêt, latence p95 de l'API |

## Collecte Prometheus

| Cible | Source | Métriques clés |
|---|---|---|
| API | PodMonitor `mobility-api` sur `/metrics` | `http_requests_total`, `http_request_duration_seconds`, `mobility_last_ingestion_age_seconds`, `mobility_last_ingestion_success` |
| Kubernetes | kube-state-metrics | état des pods, réplicas prêtes des StatefulSets, redémarrages |
| Nœuds | node-exporter | CPU, mémoire, disque |
| Conteneurs | kubelet / cAdvisor | mémoire par pod |

## Tableau `Urban Mobility - supervision technique`

Versionné dans `monitoring/grafana-dashboard.json`, chargé automatiquement (ConfigMap
`grafana_dashboard=1`).

| Panneau | Lecture |
|---|---|
| Pods mobility non prêts | 0 attendu ; rouge dès qu'un pod est indisponible |
| Nœuds Cassandra prêts (sur 3) | 3 vert, 2 orange, 1 ou moins rouge : instance Cassandra non joignable |
| Âge de la dernière ingestion | orange après 10 min, rouge après 20 min : ETL bloqué |
| Dernière ingestion réussie | 1 = succès, 0 = `partial` ou `failed` |
| Requêtes, erreurs 5xx, latence p95 de l'API | trafic et dégradation du service |
| CPU, mémoire, disque par nœud | dégradation des ressources |
| Mémoire par pod, redémarrages | fuite mémoire, boucle de crash |

Accès : https://grafana.13-39-201-22.sslip.io, utilisateur `admin`, mot de passe :
`kubectl -n monitoring get secret grafana-admin -o jsonpath='{.data.admin-password}' | base64 -d`.

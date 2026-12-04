# Déroulé de la vidéo (10 minutes)

| Temps | Séquence | À l'écran | Message clé |
|---|---|---|---|
| 0:00 à 1:00 | Projet et architecture | README, schéma Mermaid | Dott + Open-Meteo, ETL, PostgreSQL + Cassandra, API, React, K3s sur AWS |
| 1:00 à 2:30 | Dashboard métier | https://mobility.13-39-201-22.sslip.io | 8 KPI, carte, 7 graphiques, date d'ingestion ; clic sur « Voir les vélos à recharger (< 20 %) » : carte en rouge, KPI recalculés ; fiche d'un vélo au clic ; filtre d'autonomie |
| 2:30 à 3:30 | API | `/docs` (Swagger), `/health` | Endpoints documentés, filtres, version déployée dans `/health` |
| 3:30 à 4:45 | Tests et qualité | SonarQube, projet `urban-mobility` | Couverture ≥ 80 %, périmètre exclu justifié, Quality Gate `Passed` |
| 4:45 à 6:15 | Jenkins en direct | petit commit poussé sur `dev`, Stage View | Déclenchement automatique, étapes, Quality Gate bloquante, tag `<version>-<sha>` |
| 6:15 à 6:45 | Docker Hub | pages `adamblf/mobility-backend` et `mobility-frontend` | Tags reliés au commit |
| 6:45 à 7:45 | Cluster distant | `kubectl get nodes,pods,svc,pvc -n mobility -o wide` | 3 nœuds EC2, rollout, probes, nouvelle image en place |
| 7:45 à 9:15 | Cassandra | `nodetool status`, `getendpoints`, `docs/CASSANDRA.md` | RF ou CL, scénarios 1 à 5, ALL tombe avec un nœud, seul ONE survit à deux |
| 9:15 à 10:00 | Supervision | Grafana, tableau `Urban Mobility` | Pods prêts, nœuds Cassandra prêts, fraîcheur de l'ingestion, ressources ; différence avec le dashboard métier |

Commandes prêtes à copier :

```bash
export KUBECONFIG=~/.mobility/kubeconfig
kubectl get nodes -o wide
kubectl -n mobility get pods,svc,pvc,endpoints -o wide
kubectl -n mobility exec cassandra-0 -- nodetool status mobility
kubectl -n mobility exec cassandra-0 -- nodetool getendpoints mobility consistency_test s1-one
kubectl -n mobility rollout history deployment/api
```

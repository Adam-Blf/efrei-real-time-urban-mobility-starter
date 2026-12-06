# Preuves d'exécution

| Fichier | Ce qu'il prouve |
|---|---|
| `01-dashboard.png` | Dashboard métier en production, données réelles Dott et Open-Meteo |
| `02-dashboard-critiques.png` | Cas d'usage : véhicules sous 20 % en un clic |
| `03-api-swagger.png` | API FastAPI documentée en OpenAPI |
| `04-dockerhub-backend.png`, `05-dockerhub-frontend.png` | Images publiées, tags `<version>-<sha>` |
| `06-jenkins-job.png` | Stage View : builds bloqués par les contrôles, puis verts |
| `07-jenkins-build-8.png` | Premier build vert de bout en bout |
| `08-sonarqube.png` | Quality Gate Passed, couverture 95,4 % (seuil 80 %) |
| `09-grafana.png` | Supervision technique : pods, Cassandra, ingestion, ressources |
| `11-fiche-vehicule.png` | Fiche de détail ouverte au clic sur un vélo de la carte |
| `docker-hub-pull-run.md` | Images Docker Hub tirées et exécutées sur un hôte distinct du CI |
| `10-jenkins-build-15-en-cours.png` | Build #15 déclenché par un push sur `dev`, capturé en cours (étape Build Docker) |
| `jenkins-builds.txt`, `jenkins-build-8.log` | Historique et journal complet d'un pipeline vert |
| `sonarqube.txt` | Statut de la Quality Gate et mesures via l'API |
| `prometheus.md` | Métriques collectées par Prometheus |
| `cluster-state.md` | Nœuds, workloads, volumes, images déployées, keyspace RF=3 |

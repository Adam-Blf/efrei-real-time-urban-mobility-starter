# Real-Time Urban Mobility Intelligence Constitution

## Core Principles

### I. Données réelles, transformations tracées

Les données affichées proviennent de la collecte réelle Dott GBFS Paris et Open-Meteo,
jamais de valeurs codées en dur. `data/sample.json` ne sert qu'aux tests. Chaque
transformation ETL (typage, nulls, doublons, coordonnées, dates, unités) est une fonction
pure, testée et documentée. La disponibilité d'un véhicule est une estimation
(`not is_disabled and not is_reserved`), jamais présentée comme une garantie commerciale.

### II. Pipeline vert ou rien (NON NÉGOCIABLE)

Aucune image n'est publiée et aucun déploiement n'est lancé si une étape Jenkins échoue :
tests, couverture d'au moins 80 % sur le périmètre déclaré dans `sonar-project.properties`,
Quality Gate SonarQube `Passed`. Le périmètre exclu de la couverture est listé et justifié.

### III. Traçabilité de bout en bout

Chaque image Docker Hub porte le SHA court du commit et la version semver. Le déploiement
Kubernetes référence un tag immuable, jamais `latest` seul. Un rollback se fait en
redéployant le tag précédent, procédure écrite dans `docs/`.

### IV. Zéro secret versionné

Aucun mot de passe, token, clé privée ni `.env` réel dans Git, les images, les logs ou les
livrables. Credentials dans Jenkins Credentials et Kubernetes Secrets créés hors dépôt ;
seuls des gabarits `*.example` sont versionnés. Le diff est relu avant chaque push.

### V. Résilience et observabilité

Chaque service expose un health check, des probes readiness et liveness, des limites
CPU et mémoire. Les erreurs réseau des sources sont capturées, journalisées et n'arrêtent
pas le service. Prometheus collecte les métriques techniques, Grafana les présente ;
c'est distinct du dashboard métier.

### VI. Simplicité et reproductibilité

Un tiers rejoue l'installation avec la documentation seule. Fichiers d'environ 300 lignes
au plus, une responsabilité par module. Pas de dépendance non justifiée.

## Contraintes techniques

- Python 3.12, Pandas, FastAPI, PostgreSQL 16, Cassandra 4.1 (StatefulSet 3 réplicas, RF=3).
- Dashboard React + TypeScript (Vite), carte Leaflet, aucune ressource CDN : tout en local.
- Images `linux/amd64` construites par `docker build` sur le nœud CI, taguées `<version>-<sha court>`.
- Cluster K3s de 3 nœuds sur AWS `eu-west-3` (`m7i-flex.large`), exposition HTTPS
  `mobility.13-39-201-22.sslip.io` via Traefik et cert-manager.
- Jenkins et SonarQube en conteneurs Docker Compose sur un nœud CI distinct du cluster.

## Flux de travail

- Branche de travail `dev` imposée par le cahier des charges ; branches de fonctionnalité
  fusionnées dans `dev`. Commits en anglais, impératif court, un commit par fonctionnalité.
- Projet individuel : aucun trailer `Co-authored-by`.
- Code externe réutilisé : compris, adapté et signalé dans le README.

## Governance

Cette constitution prime sur les autres pratiques du dépôt. Toute modification est datée,
versionnée et justifiée. Chaque plan vérifie sa conformité aux principes I à VI.

**Version**: 1.0.1 | **Ratified**: 2026-12-04 | **Last Amended**: 2026-12-07

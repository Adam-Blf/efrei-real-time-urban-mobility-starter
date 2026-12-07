# Feature Specification: Real-Time Urban Mobility Intelligence

**Feature Branch**: `001-urban-mobility-platform`

**Created**: 2026-12-04

**Status**: Clarified

**Input**: Cahier des charges CI/CD M2 DE2 EFREI (version révisée du 04/12/2026), formateur Alimou Diallo.

## Clarifications

### Session 2026-12-04

- Q: Infrastructure distante ? A: 4 instances EC2 sur AWS `eu-west-3` (`m7i-flex.large`, 2 vCPU, 8 Go, amd64) créées par CloudFormation : 3 pour K3s, une pour la CI.
- Q: Jenkins et SonarQube ? A: conteneurs Docker Compose sur le nœud CI, hors du cluster K3s.
- Q: Technologie du dashboard ? A: React + TypeScript.
- Q: Registre ? A: Docker Hub, identifiant `adamblf`.
- Q: Exposition ? A: `mobility.13-39-201-22.sslip.io` en HTTPS (Traefik K3s + cert-manager Let's Encrypt).
- Q: Co-auteur Git ? A: aucun, projet strictement individuel.
- Q: Échéance ? A: environ 57 h à compter du 04/12/2026 (remise le 06/12/2026 au soir).
- Constat sur la source réelle : GBFS 2.3, un seul type `dott_bicycle` (form factor bicycle, assistance électrique, `max_range_meters` 100 000), `current_fuel_percent` en fraction 0-1, `current_range_meters` en mètres, TTL 300 s, environ 5 000 véhicules.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Repérer les véhicules à recharger (Priority: P1)

Un opérateur de flotte ouvre le dashboard, applique le filtre « batterie < 20 % » et voit
immédiatement sur la carte et dans les indicateurs tous les véhicules critiques en rouge.

**Why this priority**: cas d'usage explicitement exigé et démontré dans la vidéo.

**Independent Test**: lancer collecte + API + dashboard, cliquer « Critiques < 20 % », vérifier
que chaque véhicule listé a une batterie < 20 % et que le compteur égale celui de l'API.

**Acceptance Scenarios**:

1. **Given** une ingestion récente, **When** l'opérateur active le filtre critique, **Then** seuls les véhicules < 20 % s'affichent, en rouge.
2. **Given** la carte affichée, **When** il clique un point, **Then** une fiche montre id, batterie, autonomie km, statut et date de remontée.
3. **Given** le dashboard ouvert, **When** il clique « Actualiser » ou attend l'intervalle, **Then** la date de dernière ingestion se met à jour.

---

### User Story 2 - Suivre l'état de la flotte dans le temps (Priority: P2)

L'opérateur consulte les KPI (total, disponibles, batterie moyenne, critiques, désactivés,
réservés, autonomie moyenne) et les graphiques (répartition batterie, distribution des
autonomies, évolution de la batterie moyenne et des critiques, répartition des statuts),
avec filtre de période sur l'historique.

**Why this priority**: valeur métier principale après le cas critique.

**Independent Test**: après au moins trois ingestions, les séries temporelles comptent trois points
et les KPI correspondent aux agrégats SQL.

**Acceptance Scenarios**:

1. **Given** plusieurs snapshots, **When** il choisit une période, **Then** les courbes se limitent à cette période.
2. **Given** des filtres batterie, autonomie, disponibilité et type, **When** il les combine, **Then** KPI, carte et graphiques restent cohérents.

---

### User Story 3 - Livrer chaque commit automatiquement (Priority: P1)

Le développeur pousse sur `dev` ; Jenkins teste, mesure la couverture, passe l'analyse
SonarQube, bloque si le Quality Gate échoue, construit et publie les images amd64 taguées
`<version>-<sha>` sur Docker Hub, met à jour le cluster K3s et vérifie les workloads.

**Why this priority**: c'est l'objet même du module.

**Independent Test**: un commit volontairement sous-couvert fait échouer le pipeline avant la publication ;
un commit propre aboutit à de nouveaux pods portant le nouveau tag.

**Acceptance Scenarios**:

1. **Given** un push sur `dev`, **When** le webhook arrive, **Then** le pipeline démarre sans action manuelle.
2. **Given** un Quality Gate en échec, **When** le pipeline l'évalue, **Then** il s'arrête et rien n'est publié.
3. **Given** un pipeline vert, **When** le déploiement se termine, **Then** `kubectl rollout status` réussit et `/health` répond 200 via l'URL publique.
4. **Given** une version défectueuse, **When** on applique la procédure de rollback, **Then** le tag précédent est restauré.

---

### User Story 4 - Démontrer la réplication Cassandra (Priority: P1)

L'évaluateur constate un cluster Cassandra de trois nœuds (StatefulSet, PVC par pod),
un keyspace RF=3, et les résultats documentés des cinq scénarios ONE/QUORUM/ALL.

**Why this priority**: exigence notée à part entière.

**Independent Test**: `nodetool status` montre trois nœuds UN ; le script de scénarios produit
un journal commande, CL, état des nœuds, résultat, interprétation.

**Acceptance Scenarios**:

1. **Given** le cluster sain, **When** on écrit puis lit en ONE, QUORUM, ALL, **Then** tout réussit.
2. **Given** un nœud arrêté, **When** on répète, **Then** ONE et QUORUM réussissent, ALL échoue.
3. **Given** deux nœuds arrêtés, **When** on répète, **Then** seul ONE réussit.
4. **Given** le nœud revenu, **When** on lance une réparation, **Then** les données convergent.

---

### User Story 5 - Superviser la plateforme (Priority: P3)

L'exploitant ouvre Grafana et voit l'état des pods, la consommation CPU/mémoire, la
disponibilité de l'API et des nœuds Cassandra, et repère un pod indisponible.

**Independent Test**: supprimer un pod Cassandra fait apparaître l'alerte visuelle dans Grafana.

---

### Edge Cases

- Source Dott ou Open-Meteo indisponible, timeout, JSON invalide : l'ingestion journalise, conserve le dernier snapshot, l'API signale l'âge des données.
- Champs absents ou nuls (`current_fuel_percent`, `current_range_meters`), coordonnées hors Paris ou nulles, `last_reported` futur ou nul : ligne rejetée ou valeur mise à null selon règle documentée.
- Doublons de `bike_id` dans un même snapshot : dédoublonnage sur le `last_reported` le plus récent.
- Batterie fournie en pourcentage (> 1) au lieu d'une fraction : normalisation défensive.
- Cassandra partiellement indisponible : l'ingestion écrit en QUORUM et journalise l'échec sans bloquer PostgreSQL.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Le système DOIT collecter Dott GBFS (`free_bike_status`, `vehicle_types`) et Open-Meteo (température, humidité, précipitations, vent) toutes les 5 minutes (CronJob Kubernetes).
- **FR-002**: L'ETL DOIT typer, dédoublonner, valider coordonnées (bbox Île-de-France) et dates, convertir la batterie en % (0-100) et l'autonomie en km.
- **FR-003**: Le système DOIT stocker l'état courant et les agrégats par snapshot dans PostgreSQL et chaque snapshot véhicule dans Cassandra (keyspace RF=3).
- **FR-004**: La disponibilité estimée DOIT être `not is_disabled and not is_reserved`, libellée « estimée ».
- **FR-005**: L'API FastAPI DOIT exposer `/health`, `/api/v1/kpis`, `/api/v1/vehicles` (filtres batterie min/max, autonomie min/max, disponibilité, type, limite), `/api/v1/vehicles/{id}`, `/api/v1/stats/battery-distribution`, `/api/v1/stats/range-distribution`, `/api/v1/stats/status`, `/api/v1/timeseries` (période), `/api/v1/weather/latest`, `/metrics`, documentés en OpenAPI.
- **FR-006**: Les erreurs API DOIVENT renvoyer un JSON `{"detail": ...}` sans stack trace.
- **FR-007**: Le dashboard React TS DOIT afficher les 8 indicateurs (les 7 exigés plus les faibles 20 à 40 %), 5 graphiques, une carte Leaflet colorée (rouge < 20, orange 20-40, vert >= 40) avec fiche au clic, les filtres demandés, le rafraîchissement automatique et manuel, la date de dernière ingestion et un raccourci « Critiques < 20 % ».
- **FR-008**: Les tests DOIVENT couvrir ETL, règles métier, endpoints et cas d'erreur, couverture >= 80 % visible dans SonarQube.
- **FR-009**: Le Jenkinsfile DOIT enchaîner Checkout, Préparation, Tests, Analyse SonarQube + Quality Gate bloquant, Build, Publication Docker Hub, Déploiement K3s, Vérification.
- **FR-010**: Les images DOIVENT être amd64, taguées `<semver>-<sha court>`, sans secret.
- **FR-011**: Les manifests DOIVENT utiliser Deployments, Services, ConfigMaps, Secrets (hors Git), probes, ressources, StatefulSet Cassandra à 3 réplicas avec service headless et PVC.
- **FR-012**: Prometheus DOIT scraper l'API, les nœuds, kube-state-metrics et Cassandra ; Grafana DOIT fournir au moins un tableau de supervision versionné.
- **FR-013**: La documentation DOIT couvrir architecture, installation, variables, pipeline, credentials (sans valeurs), Docker Hub, déploiement, rollback, Cassandra et scénarios, monitoring.

### Key Entities

- **VehicleSnapshot**: bike_id, snapshot_ts, vehicle_type_id, lat, lon, battery_pct, range_km, is_disabled, is_reserved, is_available_est, last_reported.
- **SnapshotAggregate**: snapshot_ts, total, available, disabled, reserved, critical, avg_battery, avg_range_km, temperature, humidity, precipitation, wind_speed.
- **WeatherObservation**: observed_at, temperature_c, humidity_pct, precipitation_mm, wind_kmh.

## Success Criteria *(mandatory)*

- **SC-001**: Un push sur `dev` aboutit à une version accessible sur `https://mobility.13-39-201-22.sslip.io` en moins de 15 minutes sans action manuelle.
- **SC-002**: Couverture >= 80 % et Quality Gate `Passed` dans SonarQube pour le commit déployé.
- **SC-003**: Afficher tous les véhicules < 20 % demande un seul clic et moins de 3 secondes.
- **SC-004**: Les cinq scénarios Cassandra sont exécutés et consignés avec leur interprétation.
- **SC-005**: Aucun secret détecté dans le dépôt, les images ni les journaux du pipeline.

## Assumptions

- Le formateur accède au dépôt public `Adam-Blf/efrei-real-time-urban-mobility-starter` et à l'URL de démo ; Jenkins, SonarQube et Grafana sont protégés par mot de passe, captures fournies.
- Le nom `13-39-201-22.sslip.io` résout vers l'IP élastique du serveur K3s, sans registrar ni zone DNS à gérer.
- Les 3 pods Cassandra occupent 3 instances EC2 distinctes (anti-affinité), dans une seule zone `eu-west-3` : la réplication est réelle, la tolérance à la panne d'une zone est une limite documentée.
- La vidéo de 10 minutes est enregistrée par Adam à partir du script de démonstration fourni.

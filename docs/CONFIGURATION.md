# Configuration et secrets

## Variables d'environnement de l'application

| Variable | Défaut | Rôle |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./mobility.db` | URL SQLAlchemy (en cluster : `postgresql+psycopg://...`, depuis le Secret) |
| `CASSANDRA_HOSTS` | vide (Cassandra désactivé) | Liste de contact, séparée par des virgules |
| `CASSANDRA_KEYSPACE` | `mobility` | Keyspace |
| `CASSANDRA_RF` | `3` | Facteur de réplication à la création du keyspace |
| `CASSANDRA_WRITE_CL` | `QUORUM` | Niveau de cohérence des écritures ETL |
| `WEATHER_LATITUDE`, `WEATHER_LONGITUDE` | `48.8566`, `2.3522` | Point météo (Paris) |
| `CORS_ORIGINS` | `http://localhost:5173` | Origines autorisées (GET seulement) |
| `APP_VERSION` | `dev` | Version exposée par `/health` (tag de l'image en cluster) |

Valeurs non sensibles : ConfigMap `k8s/base/config.yaml`. `.env.example` sert de modèle local.

## Secrets (jamais dans Git)

| Secret | Où | Créé par |
|---|---|---|
| `postgres-credentials` (username, password, database-url) | namespace `mobility` | `k8s/bootstrap-cluster.sh`, mot de passe aléatoire |
| `grafana-admin` | namespace `monitoring` | `monitoring/install.sh`, mot de passe aléatoire |
| Jeton K3s | `~/.mobility/k3s-token` sur le poste d'administration | `python -c "import secrets;print(secrets.token_hex(32))"` |
| kubeconfig | `~/.mobility/kubeconfig` (poste) et `/opt/ci/secrets/kubeconfig` (CI) | copié depuis le serveur K3s |
| `/opt/ci/.env`, `/opt/ci/secrets/*` | nœud CI, droits 600/640 | `infra/ci/bootstrap.sh` puis l'opérateur |

## Credentials Jenkins (configuration as code)

| ID | Type | Contenu | Fichier source sur le nœud CI |
|---|---|---|---|
| `dockerhub` | utilisateur + token | compte `adamblf`, access token Docker Hub Read & Write | `/opt/ci/secrets/dockerhub-token` |
| `sonar-token` | texte secret | token d'analyse SonarQube | `/opt/ci/secrets/sonar-token` |
| `kubeconfig` | fichier | kubeconfig vers l'IP privée du serveur K3s | `/opt/ci/secrets/kubeconfig` |

Mise à jour d'un token : `sudo tee /opt/ci/secrets/<nom>` puis
`sudo docker compose -f /opt/ci/docker-compose.yml restart jenkins`.

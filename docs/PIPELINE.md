# Pipeline Jenkins

Job `urban-mobility` créé par configuration as code (`infra/ci/jenkins/casc.yaml`), branche `dev`
du fork, `Jenkinsfile` à la racine. Déclenchement : webhook GitHub (`githubPush`) et, en
secours, scrutation du dépôt toutes les 2 minutes.

| Étape | Commandes | Bloque la suite si |
|---|---|---|
| Checkout | `checkout scm`, lecture de `VERSION`, tag `<version>-<sha court>` | dépôt inaccessible |
| Préparation | venv Python + `requirements-dev.txt`, `npm ci` | dépendance introuvable |
| Tests | `pytest` (JUnit + `coverage.xml`), `tsc -b`, `vitest --coverage` (lcov) | un test échoue |
| Analyse qualité | `sonar-scanner` (conteneur frère), `waitForQualityGate abortPipeline: true` | Quality Gate en échec |
| Build Docker | images `adamblf/mobility-backend` et `adamblf/mobility-frontend` | build en échec |
| Publication | `docker login` par token, push des tags `<version>-<sha>` et `<version>` | push refusé |
| Déploiement | réécriture de `newTag` dans `k8s/base/kustomization.yaml`, `kubectl apply -k`, `rollout status` | rollout non terminé en 5 min |
| Vérification | pods, services, PVC, endpoints, image déployée = tag, 3 nœuds Cassandra `UN`, `/health` public = `database: up`, dashboard 200 | un contrôle échoue |

## Traçabilité

Le tag `1.0.0-9dff831` relie l'image au commit `9dff831`. Les labels OCI
`org.opencontainers.image.revision` et `version` sont aussi posés dans l'image, et la version
est exposée par `/health`. SonarQube reçoit `sonar.projectVersion` = tag et
`sonar.scm.revision` = commit : l'analyse correspond exactement à la version déployée.

## Exemple de lecture

```
Checkout  ->  #12 1.0.0-9dff831
Tests     ->  69 passed (89 %), 21 passed (vitest)
Quality   ->  Quality Gate status: OK
Publish   ->  adamblf/mobility-backend:1.0.0-9dff831 pushed
Deploy    ->  deployment "api" successfully rolled out
Verify    ->  {"status":"ok","version":"1.0.0-9dff831","database":"up"}
```

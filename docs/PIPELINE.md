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

Le tag `1.0.0-9dff831` relie l'image au commit `b0254ac`. Les labels OCI
`org.opencontainers.image.revision` et `version` sont aussi posés dans l'image, et la version
est exposée par `/health`. SonarQube reçoit `sonar.projectVersion` = tag et
`sonar.scm.revision` = commit : l'analyse correspond exactement à la version déployée.

## Premier pipeline vert : build #8 (04/12/2026, 17:16 UTC)

Déclenché par la scrutation du dépôt après le push du commit `c33517e` sur `dev`.

```
Checkout     ->  #8 1.0.0-e2c872b
Tests        ->  69 passed (pytest), 21 passed (vitest)
Analyse      ->  coverage 95.3 (OK, seuil LT 80) ... Quality Gate status: OK
Build        ->  adamblf/mobility-backend:1.0.0-e2c872b, adamblf/mobility-frontend:1.0.0-e2c872b
Publication  ->  push des tags 1.0.0-e2c872b et 1.0.0 sur Docker Hub
Déploiement  ->  kubectl apply -k k8s/base, deployments "api" et "frontend" successfully rolled out
Vérification ->  {"status":"ok","version":"1.0.0-e2c872b","database":"up"}
```

## Historique des échecs corrigés

| Build | Étape | Cause | Correctif |
|---|---|---|---|
| #1 | Checkout | lecture légère du Jenkinsfile incompatible avec `*/dev` | `lightweight(false)` |
| #2 | Build | client `docker` absent de l'image Jenkins (Debian trixie) | CLI et buildx copiés depuis `docker:cli` |
| #3 | Analyse | `waitForQualityGate` sans identifiant de tâche (scanner conteneurisé) | contrôle explicite par l'API SonarQube |
| #4, #5 | Analyse | `report-task.txt` hors du workspace, continuation de ligne | `sonar.working.directory` fixé |
| #6 | Publication | token Docker Hub sans droit d'écriture | nouveau token Read, Write, Delete |
| #7 | Déploiement | label de version dans les `volumeClaimTemplates`, immuables | version déplacée dans la ConfigMap |
| #11, #12 | Vérification | route Traefik `Exact` obsolète sur `/health`, l'URL publique servait encore l'ancienne version | chemins `Prefix`, vérification stricte de la version publique |

Builds verts suivants : #9, #10, #13, #14, #15 (le #15, commit `5281661`, est capturé en cours dans
`docs/evidence/10-jenkins-build-15-en-cours.png`). Historique complet : `docs/evidence/jenkins-builds.txt`.

Chaque échec a bloqué la suite du pipeline : rien n'a été publié ni déployé tant que l'étape
précédente n'était pas verte.

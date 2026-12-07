# Déroulé de la vidéo (10 minutes)

La vidéo livrée (`urban-mobility-demo.mp4`, 9 min 46 s, 1920x1080, H.264) alterne des séquences filmées
en direct sur l'infrastructure en production (dashboard, API, SonarQube, Jenkins, Docker Hub, Grafana),
des captures réelles et des sorties de commandes réellement exécutées (tests, kubectl, Cassandra),
avec sous-titres en français. Elle n'est pas versionnée dans Git (fichier binaire de 12 Mo) : elle est
consultable sur https://drive.google.com/file/d/13iVWvtCTowT4eCENSytXJ_SoUWAuqFe5/view?usp=sharing. Le build Jenkins #15 (commit `5281661`) a été déclenché pendant sa
préparation et apparaît en cours dans la séquence Jenkins (`docs/evidence/10-jenkins-build-15-en-cours.png`).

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
| 9:15 à 10:00 | Supervision | Grafana, tableau `Urban Mobility - supervision technique` | Pods prêts, nœuds Cassandra prêts, fraîcheur de l'ingestion, ressources ; différence avec le dashboard métier |

Commandes prêtes à copier :

```bash
export KUBECONFIG=~/.mobility/kubeconfig
kubectl get nodes -o wide
kubectl -n mobility get pods,svc,pvc,endpoints -o wide
kubectl -n mobility exec cassandra-0 -- nodetool status mobility
kubectl -n mobility exec cassandra-0 -- nodetool getendpoints mobility consistency_test s1-one
kubectl -n mobility rollout history deployment/api
```

## Texte à dire (environ 1 300 mots, 10 minutes)

**0:00, introduction.** « Bonjour, je suis Adam Beloucif, M2 DE2. Je présente Real-Time Urban
Mobility Intelligence : une plateforme qui suit en temps réel les vélos Dott en libre-service à
Paris, enrichis par la météo d'Open-Meteo, et surtout la chaîne qui la livre automatiquement, du
commit jusqu'à un cluster Kubernetes sur AWS. »

**0:20, architecture (README, schéma).** « Toutes les cinq minutes, un CronJob Kubernetes collecte
le flux GBFS de Dott et la météo. L'ETL en Pandas nettoie et normalise : batterie en pourcentage,
autonomie en kilomètres, coordonnées hors Île-de-France rejetées, doublons supprimés. L'état
courant et les agrégats vont dans PostgreSQL, qui sert le dashboard ; chaque observation de chaque
vélo va dans Cassandra, répliquée trois fois, pour l'historique. Une API FastAPI expose les
données, un dashboard React en TypeScript les affiche. Le tout tourne sur un cluster K3s de trois
machines EC2, et un quatrième serveur porte Jenkins et SonarQube. »

**1:00, dashboard.** « Voici le dashboard en production. En haut, la date de la dernière ingestion
et la météo. Huit indicateurs : environ cinq mille vélos, la batterie moyenne, les véhicules
critiques sous vingt pour cent, les faibles, désactivés, réservés, l'autonomie moyenne. La
disponibilité est une estimation, un vélo ni désactivé ni réservé, je ne la présente pas comme une
garantie. Le cas d'usage demandé : je clique sur "Voir les vélos à recharger", la carte ne garde que
les vélos critiques, en rouge, et les indicateurs se recalculent. Je clique sur un vélo : sa
batterie, son autonomie, son statut, sa dernière remontée. Je peux filtrer par autonomie, par
disponibilité, par type, et choisir une période pour les courbes. »

**2:30, API.** « L'API est documentée en OpenAPI. Le health check vérifie la base et renvoie la
version déployée, ici le tag de l'image, relié au commit. Les erreurs renvoient un message propre,
jamais de trace technique. »

**3:30, tests et SonarQube.** « Soixante-et-onze tests pytest couvrent l'ETL, les règles métier,
les stockages, l'ingestion avec ses pannes et tous les endpoints ; vingt-et-un tests Vitest couvrent
la logique du dashboard. Dans SonarQube, la couverture est à 95,3 %, zéro bug, zéro vulnérabilité,
zéro duplication. La Quality Gate "Mobility Gate" impose au moins 80 % et des notes A ; le périmètre
exclu, les composants d'affichage React et la démo console du starter, est déclaré et justifié. »

**4:45, Jenkins en direct.** « Je modifie une ligne, je commite, je pousse sur dev. Jenkins détecte
le changement et lance les huit étapes : checkout, préparation, tests, analyse qualité, build
Docker, publication, déploiement, vérification. L'analyse attend le verdict de SonarQube : si la
Quality Gate échoue, le pipeline s'arrête et rien n'est publié. L'historique montre d'ailleurs des
builds rouges que la chaîne a bien arrêtés avant toute publication. »

**6:15, Docker Hub.** « Les deux images sont publiées sur Docker Hub avec un tag version plus SHA
du commit : on sait exactement quel code tourne. »

**6:45, cluster.** « kubectl get nodes : trois nœuds. Dans le namespace mobility : l'API et le
dashboard en Deployments de deux réplicas, avec probes et limites de ressources, PostgreSQL et
Cassandra en StatefulSets avec volumes persistants, le CronJob, l'ingress HTTPS. Le rollout history
permet un retour arrière en une commande, la procédure est dans DEPLOYMENT.md. »

**7:45, Cassandra.** « Trois pods Cassandra, un par machine. Le keyspace a un facteur de
réplication de 3 : chaque donnée existe en trois copies. Le niveau de cohérence, lui, se choisit à
chaque requête : ONE attend un réplica, QUORUM deux, ALL trois. J'ai joué les cinq scénarios sur le
vrai cluster : sain, tout passe ; un nœud arrêté, ALL échoue mais ONE et QUORUM passent ; au retour
du nœud, réparation et convergence des données ; deux nœuds arrêtés, seul ONE répond ; et QUORUM en
écriture plus QUORUM en lecture garantit de relire sa dernière écriture, car deux plus deux dépasse
trois. »

**9:15, supervision.** « Grafana, alimenté par Prometheus, supervise la technique : pods non prêts,
nœuds Cassandra prêts, fraîcheur de l'ingestion, trafic, erreurs et latence de l'API, CPU, mémoire,
disque. C'est distinct du dashboard métier, qui répond à "quels vélos recharger", quand Grafana
répond à "est-ce que la plateforme fonctionne". Merci. »

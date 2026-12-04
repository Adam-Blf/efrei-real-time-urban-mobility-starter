# Cassandra : réplication RF=3 et niveaux de cohérence

## Déploiement

| Élément | Valeur |
|---|---|
| Manifest | `k8s/base/cassandra.yaml` |
| Workload | StatefulSet `cassandra`, 3 réplicas, `podManagementPolicy: OrderedReady` |
| Placement | anti-affinité obligatoire sur `kubernetes.io/hostname` : un pod par nœud K3s, donc 3 machines EC2 distinctes |
| Stockage | `volumeClaimTemplates` : un PVC `local-path` de 5 Gi par pod (`data-cassandra-0..2`) |
| Découverte | Service headless `cassandra` (`clusterIP: None`, `publishNotReadyAddresses`), graine `cassandra-0.cassandra.mobility.svc.cluster.local` |
| Snitch | `GossipingPropertyFileSnitch`, datacenter `datacenter1`, rack `rack1` |
| Protection | PodDisruptionBudget `maxUnavailable: 1`, `nodetool drain` avant arrêt |
| Mémoire | heap 1 Go, limite conteneur 2,5 Gi |

## Keyspace

```sql
CREATE KEYSPACE mobility WITH replication =
  {'class': 'NetworkTopologyStrategy', 'datacenter1': 3};
```

`NetworkTopologyStrategy` est la stratégie recommandée même avec un seul datacenter : elle
permet d'ajouter un second DC sans réécrire le keyspace. Avec 3 nœuds et RF=3, chaque nœud
possède 100 % des données (`Owns (effective) 100.0%`), et `nodetool getendpoints` renvoie bien
trois adresses distinctes pour une même clé.

## RF ou CL : la différence

- **Facteur de réplication (RF)** : propriété du keyspace, fixée à la création. Il dit
  **combien de copies** de chaque ligne existent dans le cluster (ici 3, une par nœud).
- **Niveau de cohérence (CL)** : choisi **à chaque requête** par le client. Il dit **combien de
  réplicas doivent répondre** pour que le coordinateur déclare l'opération réussie.

Le RF fixe la durabilité et le plafond de tolérance aux pannes ; le CL arbitre, requête par
requête, entre disponibilité, latence et fraîcheur de la lecture.

| CL | Réponses requises avec RF=3 | Pannes tolérées |
|---|---|---|
| ONE | 1 | 2 |
| QUORUM | 2 (majorité : floor(3/2)+1) | 1 |
| ALL | 3 | 0 |

Règle de lecture de sa propre écriture : si `R + W > RF`, une lecture recoupe forcément au
moins un réplica ayant reçu l'écriture. QUORUM + QUORUM (2 + 2 > 3) la garantit ; ONE + ONE
(1 + 1 = 2) ne la garantit pas.

## Protocole

Script `cassandra/scenarios.sh`, exécuté le 04/12/2026 de 15:27 à 15:31 UTC sur le cluster
AWS réel. Toutes les requêtes passent par `cqlsh` dans `cassandra-0`, qui reste le
coordinateur. Une panne est simulée en réduisant le StatefulSet (`replicas=2` arrête
`cassandra-2`, `replicas=1` arrête aussi `cassandra-1`) ; les PVC sont conservés. Pour chaque
opération sont consignés : la commande, le CL, l'état des nœuds (`nodetool status`), le
résultat et la sortie. Journal complet : `cassandra/results/scenarios-20261204T152700Z.md`.

## Résultats et interprétation

### Scénario 1, cluster sain (3 nœuds UN)

| Opération | ONE | QUORUM | ALL |
|---|---|---|---|
| INSERT | OK | OK | OK |
| SELECT | OK, ligne lue | OK, ligne lue | OK, ligne lue |

Les trois réplicas répondent : tous les niveaux réussissent. ALL est le plus lent car il attend
le réplica le plus lent.

### Scénario 2, un nœud indisponible (cassandra-2 DN)

| Opération | ONE | QUORUM | ALL |
|---|---|---|---|
| INSERT | OK | OK | **ÉCHEC** `NoHostAvailable` (Unavailable) |
| SELECT | OK | OK | **ÉCHEC** |

Deux réplicas vivants suffisent pour ONE (1) et QUORUM (2), pas pour ALL (3). Le coordinateur
refuse ALL avant même d'écrire, car il sait par le gossip qu'un réplica est DN. Une mise à jour
QUORUM de `s1-one` (`v2-updated`) est écrite pendant la panne : seuls deux réplicas la
reçoivent, le coordinateur garde un *hint* pour le troisième.

### Scénario 3, retour du nœud

`cassandra-2` redémarre avec son PVC : même Host ID (`a7191953...`), nouvelle IP de pod, il
rejoint l'anneau en UN. `nodetool repair mobility` est lancé, puis une lecture **ALL** renvoie
`s1-one = v2-updated` et `s2-quorum = v2` : le nœud revenu a convergé (hinted handoff au
retour, réparation anti-entropie, et read repair puisque ALL compare les trois réplicas).

### Scénario 4, deux nœuds indisponibles (cassandra-1 et cassandra-2 DN)

| Opération | ONE | QUORUM | ALL |
|---|---|---|---|
| INSERT | OK | **ÉCHEC** | **ÉCHEC** |
| SELECT | OK, `v2-updated` | **ÉCHEC** | **ÉCHEC** |

Un seul réplica vivant : seul ONE reste disponible. C'est la limite haute de disponibilité,
au prix de la cohérence : une écriture ONE faite ici n'existe que sur un nœud jusqu'au retour
des autres. Conséquence pour la plateforme : l'ETL, qui écrit en QUORUM, voit ses écritures
d'historique échouer (run `partial`) mais continue d'alimenter PostgreSQL.

### Scénario 5, cohérence des lectures après écriture (3 nœuds UN)

| Étape | Résultat |
|---|---|
| INSERT `s5 = w-one` en ONE, puis SELECT en ONE | `w-one` |
| UPDATE `s5 = w-quorum` en QUORUM, puis SELECT en QUORUM | `w-quorum` |
| SELECT en ALL | `w-quorum` |
| SELECT en ONE de `s4-one`, écrit en ONE pendant le scénario 4 | `v4` : la donnée a été propagée après le retour des nœuds |

QUORUM en écriture et en lecture garantit de lire sa dernière écriture (2 + 2 > 3). Les lectures
ONE après écriture ONE ont aussi renvoyé la bonne valeur ici, parce que le cluster était sain et
que le coordinateur détenait lui-même un réplica ; ce n'est pas une garantie : si la lecture ONE
était servie par un réplica pas encore atteint par l'écriture, elle renverrait l'ancienne valeur.

## Ce que les niveaux de cohérence ne règlent pas

Cassandra résout les écritures concurrentes sur une même cellule par **le dernier timestamp
gagne**, sans fusion. Les niveaux de cohérence ne remplacent donc pas une stratégie applicative
de gestion des conflits. Ici, le risque est faible par construction : les tables d'historique
sont en ajout seul, chaque ligne étant identifiée par `(snapshot_ts, bike_id)`, et un seul
CronJob écrit à la fois (`concurrencyPolicy: Forbid`).

## Limite connue

Les trois nœuds Cassandra sont trois instances EC2 distinctes, mais dans une même zone de
disponibilité (`eu-west-3`). En production, il faudrait répartir les nœuds sur trois zones et
déclarer chaque zone comme un rack.

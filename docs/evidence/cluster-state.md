# Preuves d'exécution, cluster K3s AWS (2026-12-06T15:37Z)

## Nœuds
```
NAME          STATUS   ROLES           AGE   VERSION        INTERNAL-IP    EXTERNAL-IP   OS-IMAGE             KERNEL-VERSION           CONTAINER-RUNTIME
k3s-agent-1   Ready    <none>          2d    v1.37.3+k3s1   172.31.0.246   <none>        Ubuntu 24.04.5 LTS   7.0.0-1018-aws (amd64)   containerd://2.3.7-k3s1
k3s-agent-2   Ready    <none>          2d    v1.37.3+k3s1   172.31.7.213   <none>        Ubuntu 24.04.5 LTS   7.0.0-1018-aws (amd64)   containerd://2.3.7-k3s1
k3s-server    Ready    control-plane   2d    v1.37.3+k3s1   172.31.8.145   <none>        Ubuntu 24.04.5 LTS   7.0.0-1018-aws (amd64)   containerd://2.3.7-k3s1
```

## Workloads, services, volumes, endpoints (namespace mobility)
```
Warning: v1 Endpoints is deprecated in v1.33+; use discovery.k8s.io/v1 EndpointSlice
NAME                       READY   UP-TO-DATE   AVAILABLE   AGE   CONTAINERS   IMAGES                                    SELECTOR
deployment.apps/api        2/2     2            2           46h   api          adamblf/mobility-backend:1.0.0-27ea3c2    app=api
deployment.apps/frontend   2/2     2            2           46h   frontend     adamblf/mobility-frontend:1.0.0-27ea3c2   app=frontend

NAME                         READY   AGE   CONTAINERS   IMAGES
statefulset.apps/cassandra   3/3     2d    cassandra    cassandra:4.1
statefulset.apps/postgres    1/1     46h   postgres     postgres:16-alpine

NAME                SCHEDULE      TIMEZONE   SUSPEND   ACTIVE   LAST SCHEDULE   AGE   CONTAINERS   IMAGES                                   SELECTOR
cronjob.batch/etl   */5 * * * *   <none>     False     0        2m58s           46h   etl          adamblf/mobility-backend:1.0.0-27ea3c2   <none>

NAME                TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)                      AGE   SELECTOR
service/api         ClusterIP   10.43.143.229   <none>        8000/TCP                     46h   app=api
service/cassandra   ClusterIP   None            <none>        9042/TCP,7000/TCP,7070/TCP   2d    app=cassandra
service/frontend    ClusterIP   10.43.23.220    <none>        80/TCP                       46h   app=frontend
service/postgres    ClusterIP   None            <none>        5432/TCP                     46h   app=postgres

NAME                                     STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS   VOLUMEATTRIBUTESCLASS   AGE   VOLUMEMODE
persistentvolumeclaim/data-cassandra-0   Bound    pvc-afbef14a-8dd2-42e4-9881-13ca4e9f613e   5Gi        RWO            local-path     <unset>                 2d    Filesystem
persistentvolumeclaim/data-cassandra-1   Bound    pvc-db418a49-6757-44a8-a89a-127e196d3587   5Gi        RWO            local-path     <unset>                 2d    Filesystem
persistentvolumeclaim/data-cassandra-2   Bound    pvc-a57c9b4d-f0cd-4271-82b8-921dc1d6ad75   5Gi        RWO            local-path     <unset>                 2d    Filesystem
persistentvolumeclaim/data-postgres-0    Bound    pvc-13da13b8-a432-46e5-9e8a-644c82712484   5Gi        RWO            local-path     <unset>                 46h   Filesystem

NAME                  ENDPOINTS                                                     AGE
endpoints/api         10.42.1.28:8000,10.42.2.29:8000                               46h
endpoints/cassandra   10.42.0.16:9042,10.42.1.20:9042,10.42.2.24:9042 + 6 more...   2d
endpoints/frontend    10.42.1.27:8080,10.42.2.30:8080                               46h
endpoints/postgres    10.42.0.18:5432                                               46h

NAME                                 CLASS     HOSTS                            ADDRESS                                  PORTS     AGE
ingress.networking.k8s.io/mobility   traefik   mobility.13-39-201-22.sslip.io   172.31.0.246,172.31.7.213,172.31.8.145   80, 443   46h
```

## Pods
```
NAME                        READY   STATUS    RESTARTS        AGE    IP           NODE          NOMINATED NODE   READINESS GATES
api-78f4778bf7-rjfcv        1/1     Running   0               111s   10.42.2.29   k3s-agent-1   <none>           <none>
api-78f4778bf7-wtdgq        1/1     Running   0               92s    10.42.1.28   k3s-server    <none>           <none>
cassandra-0                 1/1     Running   1 (4m31s ago)   2d     10.42.2.24   k3s-agent-1   <none>           <none>
cassandra-1                 1/1     Running   2 (4m22s ago)   2d     10.42.1.20   k3s-server    <none>           <none>
cassandra-2                 1/1     Running   1 (4m37s ago)   2d     10.42.0.16   k3s-agent-2   <none>           <none>
frontend-68f7cd57b4-6t7gp   1/1     Running   0               107s   10.42.1.27   k3s-server    <none>           <none>
frontend-68f7cd57b4-xkmf6   1/1     Running   0               111s   10.42.2.30   k3s-agent-1   <none>           <none>
postgres-0                  1/1     Running   1 (4m37s ago)   46h    10.42.0.18   k3s-agent-2   <none>           <none>
```

## Images déployées
```
api  adamblf/mobility-backend:1.0.0-27ea3c2
frontend  adamblf/mobility-frontend:1.0.0-27ea3c2
```

## Historique des rollouts (rollback possible)
```
deployment.apps/api 
REVISION  CHANGE-CAUSE
1         <none>
2         <none>
3         <none>

```

## Anneau Cassandra (keyspace mobility, RF=3)
```
Datacenter: datacenter1
=======================
Status=Up/Down
|/ State=Normal/Leaving/Joining/Moving
--  Address     Load      Tokens  Owns (effective)  Host ID                               Rack 
UN  10.42.0.16  1.11 MiB  16      100.0%            a7191953-8585-44f7-8536-7eea06d5f7a6  rack1
UN  10.42.2.24  1.06 MiB  16      100.0%            f2cbf70a-67f7-47f8-9196-0990014865e5  rack1
UN  10.42.1.20  1.12 MiB  16      100.0%            2ef08fd6-17e1-4390-a27a-1e2fc894a491  rack1


CREATE KEYSPACE mobility WITH replication = {'class': 'NetworkTopologyStrategy', 'datacenter1': '3'}  AND durable_writes = true;

vehicle_history rows:   9759
```

## API publique
```
{"status":"ok","version":"1.0.0-27ea3c2","database":"up"}
{"total": 4989, "available": 4989, "disabled": 0, "reserved": 0, "critical": 497, "low": 1308, "avg_battery": 52.87, "avg_range_km": 38.71, "snapshot_ts": "2026-12-06T15:35:01Z"}
{"snapshot_ts":"2026-12-06T15:35:01Z","status":"success","vehicles":4989,"duration_s":22.417,"error":null}
```

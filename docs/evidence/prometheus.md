# Preuves de supervision (Prometheus, 2026-12-06T15:40Z)

### Cibles scrapées actives par job
```
count by (job) (up == 1)
  {'job': 'kubelet'} => 9
  {'job': 'kube-prometheus-stack-grafana'} => 1
  {'job': 'kube-prometheus-stack-prometheus'} => 2
  {'job': 'coredns'} => 1
  {'job': 'kube-prometheus-stack-operator'} => 1
  {'job': 'apiserver'} => 1
  {'job': 'node-exporter'} => 3
  {'job': 'kube-state-metrics'} => 1
```

### Nœuds Cassandra prêts (sur 3)
```
kube_statefulset_status_replicas_ready{namespace="mobility",statefulset="cassandra"}
  {'instance': '10.42.0.21:8080', 'job': 'kube-state-metrics', 'pod': 'kube-prometheus-stack-kube-state-metrics-6744764d97-bsmjn', 'statefulset': 'cassandra'} => 3
```

### Pods mobility non prêts
```
sum(running pods ready=false) - les jobs ETL terminés sont exclus
   => 0 (après correction du panneau ; 5 avant, pods de jobs ETL terminés comptés à tort)
```

### Âge de la dernière ingestion (s)
```
max(mobility_last_ingestion_age_seconds)
   => 308.373144
```

### Requêtes API par handler (15 min)
```
sum by (handler) (increase(http_requests_total[15m]))
  {'handler': '/health'} => 82.50003333333333
  {'handler': '/api/v1/ingestion/latest'} => 0
  {'handler': '/api/v1/kpis'} => 0
  {'handler': '/api/v1/stats/battery-distribution'} => 0
  {'handler': '/api/v1/weather/latest'} => 0
  {'handler': '/api/v1/stats/status'} => 0
  {'handler': '/api/v1/vehicles'} => 0
  {'handler': '/api/v1/vehicle-types'} => 0
```

### Mémoire utilisée par nœud
```
1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes
  {'instance': '172.31.0.246:9100', 'job': 'node-exporter', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-n4xkn'} => 0.28632376018984196
  {'instance': '172.31.8.145:9100', 'job': 'node-exporter', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-twcnw'} => 0.4135940579934375
  {'instance': '172.31.7.213:9100', 'job': 'node-exporter', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-mwhgp'} => 0.3264674412646744
```


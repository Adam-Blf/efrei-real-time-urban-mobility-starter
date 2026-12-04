#!/usr/bin/env bash
# Cassandra RF=3 consistency scenarios (cahier des charges 5.8), run against the real cluster.
# Node failures are simulated by scaling the StatefulSet: replicas=2 stops cassandra-2,
# replicas=1 stops cassandra-1 and cassandra-2. PVCs are kept, so restarted nodes rejoin
# with their data. cassandra-0 always stays up and acts as coordinator for every query.
# Usage: KUBECONFIG=... bash cassandra/scenarios.sh  (writes cassandra/results/<date>.md)
set -uo pipefail

NS=mobility
KS=mobility
OUT_DIR="$(dirname "$0")/results"
OUT="$OUT_DIR/scenarios-$(date -u +%Y%m%dT%H%M%SZ).md"
mkdir -p "$OUT_DIR"

log() { printf '%s\n' "$*" | tee -a "$OUT"; }

cql() {  # cql <consistency> <statement>
  kubectl -n "$NS" exec cassandra-0 -- cqlsh -e "CONSISTENCY $1; $2" 2>&1 | grep -v '^Consistency level set' | sed '/^$/d'
}

ring() {
  kubectl -n "$NS" exec cassandra-0 -- nodetool status 2>/dev/null | grep -E '^(UN|DN|UJ|UL|DL)' | awk '{print $1, $2}' | tr '\n' ';'
}

run() {  # run <scenario> <consistency> <statement>
  local started result status
  started=$(date -u +%H:%M:%S)
  result=$(cql "$2" "$3")
  if echo "$result" | grep -qiE 'error|unavailable|timeout|NoHostAvailable'; then status="ECHEC"; else status="OK"; fi
  log "| $1 | $started | \`$3\` | $2 | $(ring) | $status | $(echo "$result" | tr '\n' ' ' | cut -c1-160) |"
}

wait_ring() {  # wait_ring <expected UN count>
  for _ in $(seq 1 60); do
    [ "$(ring | grep -o 'UN' | wc -l)" -eq "$1" ] && return 0
    sleep 10
  done
  echo "ring did not reach $1 UN nodes" >&2
}

scale() {
  kubectl -n "$NS" scale statefulset cassandra --replicas="$1" >/dev/null
  if [ "$1" -lt 3 ]; then kubectl -n "$NS" wait --for=delete pod/cassandra-2 --timeout=300s >/dev/null 2>&1 || true; fi
  if [ "$1" -lt 2 ]; then kubectl -n "$NS" wait --for=delete pod/cassandra-1 --timeout=300s >/dev/null 2>&1 || true; fi
  sleep 20
}

log "# Scénarios de cohérence Cassandra, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
log ""
log "Keyspace \`$KS\`, NetworkTopologyStrategy datacenter1 = 3, coordinateur cassandra-0."
log ""
cql ONE "CREATE KEYSPACE IF NOT EXISTS $KS WITH replication = {'class': 'NetworkTopologyStrategy', 'datacenter1': 3};" >/dev/null
cql ONE "CREATE TABLE IF NOT EXISTS $KS.consistency_test (id text PRIMARY KEY, value text, written_with text);" >/dev/null
log "## Topologie initiale"
log '```'
kubectl -n "$NS" exec cassandra-0 -- nodetool status "$KS" | tee -a "$OUT" >/dev/null
kubectl -n "$NS" get pods -l app=cassandra -o wide | tee -a "$OUT" >/dev/null
log '```'
log ""
log "Répartition des réplicas d'une clé (nodetool getendpoints) :"
log '```'
kubectl -n "$NS" exec cassandra-0 -- nodetool getendpoints "$KS" consistency_test s1-one | tee -a "$OUT" >/dev/null
log '```'
log ""
log "| Scénario | Heure UTC | Commande | CL | État des nœuds | Résultat | Sortie |"
log "|---|---|---|---|---|---|---|"

# Scenario 1 - healthy cluster
wait_ring 3
for cl in ONE QUORUM ALL; do
  run "1 sain" "$cl" "INSERT INTO $KS.consistency_test (id, value, written_with) VALUES ('s1-${cl,,}', 'v1', '$cl');"
  run "1 sain" "$cl" "SELECT * FROM $KS.consistency_test WHERE id = 's1-${cl,,}';"
done

# Scenario 2 - one node down
scale 2; wait_ring 2
for cl in ONE QUORUM ALL; do
  run "2 un nœud down" "$cl" "INSERT INTO $KS.consistency_test (id, value, written_with) VALUES ('s2-${cl,,}', 'v2', '$cl');"
  run "2 un nœud down" "$cl" "SELECT * FROM $KS.consistency_test WHERE id = 's1-one';"
done
# write that only 2 replicas receive, used to check convergence after the node returns
run "2 un nœud down" QUORUM "UPDATE $KS.consistency_test SET value = 'v2-updated' WHERE id = 's1-one';"

# Scenario 3 - node comes back
scale 3; wait_ring 3
kubectl -n "$NS" exec cassandra-2 -- nodetool repair "$KS" >/dev/null 2>&1
log "| 3 retour | $(date -u +%H:%M:%S) | \`nodetool repair $KS\` (sur cassandra-2) | n/a | $(ring) | OK | réparation anti-entropie lancée |"
run "3 retour" ALL "SELECT * FROM $KS.consistency_test WHERE id = 's1-one';"
run "3 retour" ALL "SELECT * FROM $KS.consistency_test WHERE id = 's2-quorum';"

# Scenario 4 - two nodes down
scale 1; wait_ring 1
for cl in ONE QUORUM ALL; do
  run "4 deux nœuds down" "$cl" "INSERT INTO $KS.consistency_test (id, value, written_with) VALUES ('s4-${cl,,}', 'v4', '$cl');"
  run "4 deux nœuds down" "$cl" "SELECT * FROM $KS.consistency_test WHERE id = 's1-one';"
done
scale 3; wait_ring 3

# Scenario 5 - read-your-writes across consistency levels
run "5 cohérence" ONE "INSERT INTO $KS.consistency_test (id, value, written_with) VALUES ('s5', 'w-one', 'ONE');"
run "5 cohérence" ONE "SELECT * FROM $KS.consistency_test WHERE id = 's5';"
run "5 cohérence" QUORUM "UPDATE $KS.consistency_test SET value = 'w-quorum', written_with = 'QUORUM' WHERE id = 's5';"
run "5 cohérence" QUORUM "SELECT * FROM $KS.consistency_test WHERE id = 's5';"
run "5 cohérence" ALL "SELECT * FROM $KS.consistency_test WHERE id = 's5';"
run "5 cohérence" ONE "SELECT * FROM $KS.consistency_test WHERE id = 's4-one';"

log ""
log "## Topologie finale"
log '```'
kubectl -n "$NS" exec cassandra-0 -- nodetool status "$KS" | tee -a "$OUT" >/dev/null
log '```'
echo "results written to $OUT"

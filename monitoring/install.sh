#!/usr/bin/env bash
# Install the monitoring stack. Run from an admin workstation with KUBECONFIG set.
set -euo pipefail
DIR="$(dirname "$0")"
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
YAML
if ! kubectl -n monitoring get secret grafana-admin >/dev/null 2>&1; then
  kubectl -n monitoring create secret generic grafana-admin \
    --from-literal=admin-user=admin \
    --from-literal=admin-password="$(openssl rand -hex 16)"
fi
# HelmChart first (it installs the PodMonitor CRD), then the rest once CRDs exist.
kubectl apply -f "$DIR/kube-prometheus-stack.yaml" 2>/dev/null || true
until kubectl get crd podmonitors.monitoring.coreos.com >/dev/null 2>&1; do sleep 10; done
kubectl apply -f "$DIR/kube-prometheus-stack.yaml"
kubectl -n monitoring create configmap mobility-dashboard \
  --from-file=mobility.json="$DIR/grafana-dashboard.json" --dry-run=client -o yaml \
  | kubectl label --local -f - grafana_dashboard=1 -o yaml | kubectl apply -f -
echo "Grafana admin password: kubectl -n monitoring get secret grafana-admin -o jsonpath='{.data.admin-password}' | base64 -d"

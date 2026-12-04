#!/usr/bin/env bash
# One-time cluster preparation (run from an admin workstation with KUBECONFIG set):
# - cert-manager + Let's Encrypt ClusterIssuer (HTTP-01 through Traefik)
# - PostgreSQL credentials Secret generated locally, never written to Git
set -euo pipefail
CERT_MANAGER_VERSION="${CERT_MANAGER_VERSION:-v1.21.3}"

kubectl apply -f "https://github.com/cert-manager/cert-manager/releases/download/${CERT_MANAGER_VERSION}/cert-manager.yaml"
kubectl -n cert-manager rollout status deploy/cert-manager-webhook --timeout=180s

kubectl apply -f - <<'YAML'
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    privateKeySecretRef:
      name: letsencrypt-account-key
    solvers:
      - http01:
          ingress:
            ingressClassName: traefik
YAML

kubectl apply -f "$(dirname "$0")/base/namespace.yaml"
if ! kubectl -n mobility get secret postgres-credentials >/dev/null 2>&1; then
  PG_PASSWORD="$(openssl rand -hex 24)"
  kubectl -n mobility create secret generic postgres-credentials \
    --from-literal=username=mobility \
    --from-literal=password="${PG_PASSWORD}" \
    --from-literal=database-url="postgresql+psycopg://mobility:${PG_PASSWORD}@postgres-0.postgres:5432/mobility"
  unset PG_PASSWORD
fi
echo "cluster bootstrap done"

#!/usr/bin/env bash
# Write one CI secret on the CI node without echoing it, then restart Jenkins.
# Run in an interactive terminal (Git Bash):  bash infra/ci/set-secret.sh dockerhub-token
set -euo pipefail
NAME="${1:?usage: set-secret.sh <dockerhub-token|sonar-token>}"
case "$NAME" in dockerhub-token|sonar-token) ;; *) echo "unknown secret $NAME" >&2; exit 1 ;; esac
CI_HOST="${CI_HOST:-51.44.125.162}"
KEY="${KEY:-$HOME/.ssh/mobility_oracle}"
read -rsp "Colle la valeur de $NAME puis Entrée : " VALUE; echo
[ -n "$VALUE" ] || { echo "valeur vide, rien n'est écrit" >&2; exit 1; }
printf '%s' "$VALUE" | ssh -i "$KEY" "ubuntu@$CI_HOST" \
  "sudo tee /opt/ci/secrets/$NAME >/dev/null && sudo chown 1000:1000 /opt/ci/secrets/$NAME && sudo chmod 640 /opt/ci/secrets/$NAME && sudo wc -c < /opt/ci/secrets/$NAME"
unset VALUE
echo "octets écrits ci-dessus ; redémarrage de Jenkins"
ssh -i "$KEY" "ubuntu@$CI_HOST" "sudo docker compose -f /opt/ci/docker-compose.yml restart jenkins >/dev/null && echo jenkins redémarré"

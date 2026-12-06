#!/usr/bin/env bash
# Start or stop the 4 project instances (tag Project=urban-mobility) to control AWS cost.
# Stopping keeps volumes, data and Elastic IPs; K3s, Cassandra and the CI restart on their own.
# Usage: bash infra/aws/power.sh start|stop|status   (AWS_PROFILE defaults to "mobility")
set -euo pipefail
PROFILE="${AWS_PROFILE:-mobility}"
ACTION="${1:-status}"
ids() {
  aws ec2 describe-instances --profile "$PROFILE" \
    --filters "Name=tag:Project,Values=urban-mobility" "Name=instance-state-name,Values=$1" \
    --query 'Reservations[].Instances[].InstanceId' --output text
}
case "$ACTION" in
  start)
    IDS=$(ids stopped); [ -n "$IDS" ] || { echo "nothing to start"; exit 0; }
    aws ec2 start-instances --profile "$PROFILE" --instance-ids $IDS >/dev/null
    aws ec2 wait instance-running --profile "$PROFILE" --instance-ids $IDS
    echo "started: $IDS (allow ~3 min for K3s and Cassandra to be Ready)" ;;
  stop)
    IDS=$(ids running); [ -n "$IDS" ] || { echo "nothing to stop"; exit 0; }
    aws ec2 stop-instances --profile "$PROFILE" --instance-ids $IDS >/dev/null
    aws ec2 wait instance-stopped --profile "$PROFILE" --instance-ids $IDS
    echo "stopped: $IDS" ;;
  status)
    aws ec2 describe-instances --profile "$PROFILE" --filters "Name=tag:Project,Values=urban-mobility" \
      --query 'Reservations[].Instances[].[Tags[?Key==`Name`]|[0].Value,State.Name,PublicIpAddress]' --output table ;;
  *) echo "usage: $0 start|stop|status" >&2; exit 1 ;;
esac

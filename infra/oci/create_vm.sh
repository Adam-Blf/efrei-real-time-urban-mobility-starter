#!/usr/bin/env bash
# Provision the Oracle Cloud Ampere A1 VM hosting the K3s cluster.
# Prerequisites: OCI CLI configured (~/.oci/config), an SSH public key.
# Usage: ADMIN_CIDR=1.2.3.4/32 SSH_PUB=~/.ssh/mobility_oracle.pub ./infra/oci/create_vm.sh
set -euo pipefail
export SUPPRESS_LABEL_WARNING=True

COMPARTMENT="${COMPARTMENT:-$(grep -m1 '^tenancy' ~/.oci/config | cut -d= -f2 | tr -d ' ')}"
ADMIN_CIDR="${ADMIN_CIDR:?set ADMIN_CIDR to your public IP /32}"
SSH_PUB="${SSH_PUB:-$HOME/.ssh/mobility_oracle.pub}"
NAME="${NAME:-mobility}"
OCPUS="${OCPUS:-2}"
MEMORY_GB="${MEMORY_GB:-12}"
BOOT_GB="${BOOT_GB:-150}"

q() { oci "$@" --raw-output; }

AD=$(q iam availability-domain list -c "$COMPARTMENT" --query 'data[0].name')

VCN=$(q network vcn list -c "$COMPARTMENT" --display-name "$NAME-vcn" --query 'data[0].id' 2>/dev/null || true)
if [ -z "$VCN" ] || [ "$VCN" = "null" ]; then
  VCN=$(q network vcn create -c "$COMPARTMENT" --display-name "$NAME-vcn" \
        --cidr-block 10.60.0.0/16 --dns-label "${NAME}vcn" --wait-for-state AVAILABLE --query 'data.id')
fi

IGW=$(q network internet-gateway list -c "$COMPARTMENT" --vcn-id "$VCN" --query 'data[0].id' 2>/dev/null || true)
if [ -z "$IGW" ] || [ "$IGW" = "null" ]; then
  IGW=$(q network internet-gateway create -c "$COMPARTMENT" --vcn-id "$VCN" --is-enabled true \
        --display-name "$NAME-igw" --wait-for-state AVAILABLE --query 'data.id')
fi

RT=$(q network vcn get --vcn-id "$VCN" --query 'data."default-route-table-id"')
oci network route-table update --rt-id "$RT" --force \
  --route-rules "[{\"destination\":\"0.0.0.0/0\",\"networkEntityId\":\"$IGW\"}]" >/dev/null

SL=$(q network vcn get --vcn-id "$VCN" --query 'data."default-security-list-id"')
INGRESS=$(cat <<JSON
[
 {"source":"$ADMIN_CIDR","protocol":"6","tcpOptions":{"destinationPortRange":{"min":22,"max":22}}},
 {"source":"$ADMIN_CIDR","protocol":"6","tcpOptions":{"destinationPortRange":{"min":6443,"max":6443}}},
 {"source":"0.0.0.0/0","protocol":"6","tcpOptions":{"destinationPortRange":{"min":80,"max":80}}},
 {"source":"0.0.0.0/0","protocol":"6","tcpOptions":{"destinationPortRange":{"min":443,"max":443}}},
 {"source":"10.60.0.0/16","protocol":"all"}
]
JSON
)
oci network security-list update --security-list-id "$SL" --force --ingress-security-rules "$INGRESS" \
  --egress-security-rules '[{"destination":"0.0.0.0/0","protocol":"all"}]' >/dev/null

SUBNET=$(q network subnet list -c "$COMPARTMENT" --vcn-id "$VCN" --query 'data[0].id' 2>/dev/null || true)
if [ -z "$SUBNET" ] || [ "$SUBNET" = "null" ]; then
  SUBNET=$(q network subnet create -c "$COMPARTMENT" --vcn-id "$VCN" --cidr-block 10.60.1.0/24 \
           --display-name "$NAME-public" --dns-label public --wait-for-state AVAILABLE --query 'data.id')
fi

IMAGE=$(q compute image list -c "$COMPARTMENT" --operating-system "Canonical Ubuntu" \
        --operating-system-version "24.04" --shape VM.Standard.A1.Flex \
        --sort-by TIMECREATED --limit 1 --query 'data[0].id')

INSTANCE=$(q compute instance launch -c "$COMPARTMENT" --availability-domain "$AD" \
  --display-name "$NAME-k3s" --shape VM.Standard.A1.Flex \
  --shape-config "{\"ocpus\":$OCPUS,\"memoryInGBs\":$MEMORY_GB}" \
  --image-id "$IMAGE" --subnet-id "$SUBNET" --assign-public-ip true \
  --boot-volume-size-in-gbs "$BOOT_GB" --ssh-authorized-keys-file "$SSH_PUB" \
  --freeform-tags '{"Project":"urban-mobility","Cours":"CICD"}' \
  --wait-for-state RUNNING --max-wait-seconds 900 --query 'data.id')

IP=$(q compute instance list-vnics --instance-id "$INSTANCE" --query 'data[0]."public-ip"')
echo "INSTANCE=$INSTANCE"
echo "PUBLIC_IP=$IP"

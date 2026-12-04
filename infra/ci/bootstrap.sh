#!/usr/bin/env bash
# Run ON the CI node (Ubuntu, Docker installed by the CloudFormation user data):
#   sudo bash /opt/ci/bootstrap.sh
# Creates the secret files (random values, readable by root and the Jenkins uid only)
# and starts Jenkins + SonarQube. Real tokens (Docker Hub, SonarQube) are written by the
# operator afterwards with: sudo tee /opt/ci/secrets/<name> and docker compose restart jenkins
set -euo pipefail
cd /opt/ci
mkdir -p secrets
chmod 750 secrets

rand() { openssl rand -base64 24 | tr -d '/+=' | head -c 24; }

[ -s secrets/jenkins-admin-password ] || rand > secrets/jenkins-admin-password
[ -s secrets/dockerhub-token ] || echo "CHANGE_ME" > secrets/dockerhub-token
[ -s secrets/sonar-token ] || echo "CHANGE_ME" > secrets/sonar-token
[ -s secrets/kubeconfig ] || { echo "missing secrets/kubeconfig (copy it from the K3s server)"; exit 1; }
chown -R 1000:1000 secrets
chmod 640 secrets/*

if [ ! -s .env ]; then
  {
    echo "SONAR_DB_PASSWORD=$(rand)"
    echo "DOCKER_GID=$(getent group docker | cut -d: -f3)"
    echo "JENKINS_URL=http://$(curl -s https://checkip.amazonaws.com):8080/"
  } > .env
  chmod 600 .env
fi

docker compose up -d --build
echo "Jenkins admin password: sudo cat /opt/ci/secrets/jenkins-admin-password"

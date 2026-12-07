# Déploiement

## 1. Infrastructure AWS

Prérequis : AWS CLI connecté (`aws login --profile mobility`), une paire de clés EC2 `mobility`.

```bash
python -c "import secrets;print(secrets.token_hex(32))" > ~/.mobility/k3s-token
aws cloudformation deploy --profile mobility --stack-name urban-mobility-v2 \
  --template-file infra/aws/stack.yaml \
  --parameter-overrides AdminCidr=<ip publique>/32 K3sToken=$(cat ~/.mobility/k3s-token)
aws cloudformation describe-stacks --profile mobility --stack-name urban-mobility-v2 \
  --query 'Stacks[0].Outputs'
```

Le user data installe K3s (serveur avec `--tls-san` sur l'IP élastique, agents par `K3S_URL`
et `K3S_TOKEN`), crée 4 Go de swap et installe Docker sur le nœud CI.

## 2. Accès au cluster

```bash
ssh -i ~/.ssh/mobility ubuntu@<ServerPublicIp> "sudo cat /etc/rancher/k3s/k3s.yaml" \
  | sed "s/127.0.0.1/<ServerPublicIp>/" > ~/.mobility/kubeconfig
export KUBECONFIG=~/.mobility/kubeconfig
kubectl get nodes          # k3s-server, k3s-agent-1, k3s-agent-2 en Ready
```

## 3. Amorçage (une fois)

```bash
bash k8s/bootstrap-cluster.sh     # cert-manager, ClusterIssuer Let's Encrypt, Secret PostgreSQL
bash monitoring/install.sh        # Prometheus, Grafana, tableau de supervision
```

## 4. CI

```bash
scp -r infra/ci/* ubuntu@<CiPublicIp>:/opt/ci/      # puis le kubeconfig interne dans /opt/ci/secrets
ssh ubuntu@<CiPublicIp> "sudo bash /opt/ci/bootstrap.sh"
```

Écrire ensuite les tokens Docker Hub et SonarQube (voir CONFIGURATION.md).

## 5. Déploiement applicatif

Automatique à chaque push sur `dev` (stage `Déploiement`). Équivalent manuel :

```bash
sed -i "s/newTag: .*/newTag: <version>-<sha court>/" k8s/base/kustomization.yaml
kubectl apply -k k8s/base
kubectl -n mobility rollout status deployment/api
kubectl -n mobility get pods,svc,pvc,endpoints -o wide
```

Les Deployments utilisent `RollingUpdate` avec `maxUnavailable: 0` : la nouvelle version ne
remplace l'ancienne qu'une fois ses probes `readiness` vertes.

## 6. Retour à une version précédente

Option A, la plus rapide (historique Kubernetes, `revisionHistoryLimit: 5`) :

```bash
kubectl -n mobility rollout history deployment/api
kubectl -n mobility rollout undo deployment/api            # ou --to-revision=<n>
kubectl -n mobility rollout undo deployment/frontend
```

Option B, traçable dans Git : relancer le déploiement avec le tag précédent publié sur Docker Hub.

```bash
sed -i "s/newTag: .*/newTag: <tag précédent>/" k8s/base/kustomization.yaml
kubectl apply -k k8s/base
```

Pour un retour durable, faire `git revert` du commit fautif sur `dev` : le pipeline reconstruit
et redéploie une version saine, testée et analysée.

## 7. Arrêt, redémarrage et coûts

4 instances `m7i-flex.large` (environ 0,10 $/h chacune) sur crédits AWS.

```bash
bash infra/aws/power.sh status
bash infra/aws/power.sh stop     # volumes, données et IP élastiques conservés
bash infra/aws/power.sh start    # K3s, Cassandra et la CI repartent seuls en 3 minutes environ
```

Suppression définitive : `aws cloudformation delete-stack --stack-name urban-mobility-v2`.

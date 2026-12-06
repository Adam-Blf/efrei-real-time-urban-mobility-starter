# Images Docker Hub récupérées et exécutées sur un hôte distinct

Exécuté le 06/12/2026 sur le nœud K3s `ip-172-31-8-145`, distinct du nœud CI qui a construit les images.
Runtime containerd de K3s, sans le cache Docker du nœud CI.

```
$ hostname
ip-172-31-8-145
$ sudo k3s ctr images pull docker.io/adamblf/mobility-backend:1.0.0-22b2112
pulled
$ sudo k3s ctr run --rm docker.io/adamblf/mobility-backend:1.0.0-22b2112 check-backend python -c "import mobility, fastapi; print(...)"
backend image OK, fastapi 0.165.1 pandas 2.3.3
$ sudo k3s ctr images pull docker.io/adamblf/mobility-frontend:1.0.0-22b2112
pulled
$ sudo k3s ctr run --rm docker.io/adamblf/mobility-frontend:1.0.0-22b2112 check-frontend nginx -t
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

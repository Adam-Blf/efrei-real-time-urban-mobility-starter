# Stockage des données

Deux technologies sont attendues dans le projet :
- PostgreSQL : données courantes, référentiels et/ou données relationnelles ;
- Cassandra : historisation des snapshots et requêtes temporelles adaptées au modèle NoSQL.

L'étudiant doit proposer les schémas, expliquer les clés de partition/clustering Cassandra et documenter le mécanisme d'alimentation des deux bases.

Il ne s'agit pas d'une réplication native PostgreSQL-Cassandra : la synchronisation doit être gérée explicitement par le pipeline ou par un mécanisme applicatif.

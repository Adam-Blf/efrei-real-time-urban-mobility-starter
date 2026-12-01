# Data Pipeline

Cette partie est à développer par l'étudiant à partir des clients API du dossier `starter/`.

Pistes de travail :
1. extraction des véhicules Dott et des données météo ;
2. validation et nettoyage des données ;
3. transformation des unités et calcul des indicateurs ;
4. horodatage de chaque collecte (snapshot) ;
5. chargement dans PostgreSQL et Cassandra ;
6. gestion des erreurs, logs et répétition des collectes.

Attention : `current_fuel_percent` est le nom du champ GBFS. Pour les vélos électriques Dott, il est exploité comme indicateur de charge/énergie, après validation des valeurs.

# Documentation du projet

Le fichier `architecture.png` présente une vue conceptuelle de l'architecture cible.

L'architecture commune comprend :

- Les sources de données Dott GBFS et Open-Meteo ;
- Le pipeline Data Engineering avec Python et Pandas ;
- Le stockage PostgreSQL et Cassandra ;
- Le backend FastAPI ;
- Les tests et la qualité logicielle ;
- La chaîne CI/CD ;
- Docker et Kubernetes ;
- Prometheus et Grafana.

## Choix du dashboard

Deux technologies sont autorisées :

1. Python : Streamlit, Pandas, Plotly et Folium ou PyDeck.
2. JavaScript : React, JavaScript, Recharts et React Leaflet.

Les étudiants choisissent une seule option.

Les deux interfaces consomment le même backend FastAPI et doivent respecter les mêmes exigences fonctionnelles.

L'architecture est indicative. Les étudiants doivent documenter les choix techniques et les flux de données réellement implémentés.

# TelecomPulse Morocco — Dockerisation du Backend FastAPI (Lot 5.1)

Ce guide décrit comment construire, démarrer, superviser et arrêter le conteneur Docker du backend FastAPI **TelecomPulse Morocco** sous Windows PowerShell.

---

## 1. Prérequis et sécurité

- Docker Desktop démarré (backend Linux containers).
- Fichier `.env` local créé à partir de [`.env.example`](../.env.example) (ne jamais commiter `.env`, et ne jamais le copier dans l'image Docker — exclu via [`.dockerignore`](../.dockerignore)).
- Dossiers persistants présents à la racine du projet :
  - `mlruns/` (Base SQLite `mlflow.db` + artefacts MLflow Tracking & Model Registry)
  - `mlartifacts/` (racine d'artefacts configurée)
  - `data/` (données ANRT `raw/`, `interim/`, `processed/` et rapports `reports/explanations/` SHAP/LIME)

---

## 2. Construction de l'image (PowerShell)

Depuis la racine du projet (`<racine-du-depot>`) :

```powershell
docker build -f infrastructure/docker/Dockerfile.api -t telecompulse-api:latest .
```

Vérifier la taille de l'image construite :

```powershell
docker images telecompulse-api
```

---

## 3. Démarrage du conteneur avec persistance (PowerShell)

Le conteneur exécute Uvicorn sur le port `8000` sous l'utilisateur non-root `appuser` (`uid=1000`) et monte les répertoires persistants en volumes :

```powershell
docker run -d `
  --name telecompulse-api `
  -p 8000:8000 `
  --env-file .env `
  -v "${PWD}/mlruns:/app/mlruns" `
  -v "${PWD}/mlartifacts:/app/mlartifacts" `
  -v "${PWD}/data:/app/data" `
  --restart unless-stopped `
  telecompulse-api:latest
```

---

## 4. Consultation des logs (PowerShell)

Afficher les logs complets :

```powershell
docker logs telecompulse-api
```

Suivre les logs en temps réel :

```powershell
docker logs -f telecompulse-api
```

---

## 5. Vérification du healthcheck (PowerShell)

### État du healthcheck Docker

```powershell
docker inspect --format "{{.State.Status}} | health={{.State.Health.Status}}" telecompulse-api
```

Voir l'historique détaillé des sondes `HEALTHCHECK` :

```powershell
docker inspect --format "{{json .State.Health}}" telecompulse-api | ConvertFrom-Json | ConvertTo-Json -Depth 4
```

### Appel HTTP direct sur `/health`

```powershell
Invoke-RestMethod -Uri http://localhost:8000/health | ConvertTo-Json
```

---

## 6. Tests rapides de l'API (PowerShell)

```powershell
# Datasets ANRT disponibles
Invoke-RestMethod -Uri http://localhost:8000/api/v1/datasets | ConvertTo-Json -Depth 3

# Modèles enregistrés dans le Registry MLflow
Invoke-RestMethod -Uri http://localhost:8000/api/v1/models | ConvertTo-Json -Depth 3

# Prévision réelle multi-horizon
Invoke-RestMethod -Method Post `
  -Uri http://localhost:8000/api/v1/forecast `
  -ContentType "application/json" `
  -Body '{"target":"parc_internet","horizons":[1,2,4,8]}' | ConvertTo-Json -Depth 4
```

---

## 7. Arrêt et remplacement du conteneur (PowerShell)

Arrêter le conteneur :

```powershell
docker stop telecompulse-api
```

Redémarrer le conteneur arrêté :

```powershell
docker start telecompulse-api
```

Supprimer le conteneur (les données dans `mlruns/`, `mlartifacts/` et `data/` restent intactes sur l'hôte grâce aux volumes) :

```powershell
docker rm -f telecompulse-api
```

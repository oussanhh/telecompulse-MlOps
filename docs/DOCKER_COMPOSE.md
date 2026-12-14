# TelecomPulse Morocco — Déploiement Frontend + Backend avec Docker Compose (Lot 5.2)

Ce guide explique comment construire, démarrer, superviser et arrêter l’application complète **TelecomPulse Morocco** (Backend FastAPI + Frontend Web React/Vite servi par Nginx) via Docker Compose sous Windows PowerShell.

---

## 1. Architecture des services

- **`api`** (`telecompulse-api`, port `8000`) : backend FastAPI construit avec [Dockerfile.api](../infrastructure/docker/Dockerfile.api), exécuté sous l’utilisateur non-root `appuser`, avec persistance sur `./mlruns`, `./mlartifacts` et `./data`.
- **`frontend`** (`telecompulse-frontend`, port `3000` → `80`) : interface Web React/Vite compilée en production et servie par Nginx ([Dockerfile](../frontend/web/Dockerfile), [nginx.conf](../frontend/web/nginx.conf)). Nginx sert le fallback SPA (`try_files $uri $uri/ /index.html;`) et agit comme reverse proxy pour `/api/`, `/health`, `/docs`, `/redoc` et `/openapi.json` vers `http://api:8000` sur le réseau interne `telecompulse-net`.

---

## 2. URLs d’accès et de diagnostic

- **Application Web (Frontend)** : http://localhost:3000
- **Healthcheck via Nginx** : http://localhost:3000/health
- **Documentation OpenAPI / Swagger via Nginx** : http://localhost:3000/docs
- **API Backend directe** : http://localhost:8000/health et http://localhost:8000/docs

---

## 3. Commandes PowerShell Docker Compose

Depuis la racine du projet (`<racine-du-depot>`) :

### Construction des images

```powershell
docker compose build
```

### Démarrage complet en arrière-plan

```powershell
docker compose up -d
```

### Vérification de l’état et des healthchecks

```powershell
docker compose ps
```

### Consultation des logs en temps réel

```powershell
docker compose logs -f
```

### Arrêt des services (données et volumes hôtes conservés)

```powershell
docker compose down
```

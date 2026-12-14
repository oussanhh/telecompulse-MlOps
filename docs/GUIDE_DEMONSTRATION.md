# TelecomPulse Morocco — Guide de Démonstration Académique (Windows)

Ce guide permet de lancer, vérifier et arrêter toutes les interfaces utiles à la soutenance de **15 minutes** (+ 5 minutes de questions) en une seule commande PowerShell, **sans réentraîner de modèles et sans modifier les données**.

---

## 1. Prérequis

- **Windows PowerShell** (`5.1` ou `7+`) depuis la racine du dépôt (`<racine-du-depot>`).
- **Docker Desktop** démarré (moteur Linux) avec les images locales construites (`telecompulse-api:latest` et `telecompulse-frontend:latest`).
- **Environnement Python local (`venv/`)** avec `prefect 3.1.15` et `mlflow 2.16.2`.
- **Données et registre MLflow locaux présents :** `data/` et `mlruns/mlflow.db`.

---

## 2. Commandes de démarrage, vérification et arrêt

### Démarrage complet (avec ouverture automatique du navigateur)
```powershell
.\scripts\start_demo.ps1
```
Options disponibles :
- `-NoBrowser` : démarre et vérifie tous les services sans ouvrir d’onglets navigateur.
- `-SkipPrefect` : démarre uniquement Docker Compose (`:3000`) et MLflow UI (`:5000`).

### Vérification d’état à tout moment
```powershell
.\scripts\status_demo.ps1
```

### Arrêt propre après la soutenance (préserve données et volumes)
```powershell
.\scripts\stop_demo.ps1
```
> **Garantie :** `stop_demo.ps1` utilise `docker compose down` (jamais `-v`). Les données ANRT, `mlruns/mlflow.db`, `mlartifacts/` et un éventuel cluster Kind restent intacts.

---

## 3. URLs des interfaces de démonstration

| Interface | URL | Rôle pendant la soutenance | Remarque technique |
|---|---|---|---|
| **Application Web React/Vite** | http://localhost:3000 | Parcours principal (Dashboard, ANRT, QoS, Prévisions, Modèles) | Servie par Nginx + proxy vers `api:8000` |
| **API Swagger / OpenAPI** | http://localhost:3000/docs *(ou `:8000/docs`)* | Contrôle de schéma, garde-fou HTTP `404` sur `plaintes h8` | Backend FastAPI non-root (`appuser`) |
| **MLflow Tracking & Registry UI** | http://localhost:5000 | `502` runs (`telecompulse-morocco`) & `11` modèles enregistrés | Exécuté dans `telecompulse-mlflow-ui` (`protobuf 5.29.6`) |
| **Prefect Server UI** | http://localhost:4200 | Orchestration des flows `telecompulse-*-pipeline` | Base locale `~/.prefect/prefect.db` |
| **Kubernetes Kind (si actif)** | http://localhost:30080 | Preuve d’orchestration Kubernetes et persistance PVC | Détecté s’il tourne déjà ; non lancé en parallèle sans besoin |

---

## 4. Vérifications rapides avant d’entrer en salle

```powershell
# 1. État global des ports et services
.\scripts\status_demo.ps1

# 2. Contrôle rapide API, prévision Internet et MLflow Registry
Invoke-RestMethod http://localhost:3000/health | ConvertTo-Json
(Invoke-RestMethod http://localhost:3000/api/v1/models).Count
(Invoke-RestMethod http://localhost:5000/api/2.0/mlflow/registered-models/search).registered_models.Count
Invoke-RestMethod http://localhost:4200/api/health
```
Résultats attendus : `status: ok`, `mlflow_registry: reachable`, `11` modèles sur `:3000` et `:5000`, `true` sur `:4200`.

---

## 5. Scénario de démonstration guidé (15 minutes)

> **Règle absolue :** ne lancer **aucun réentraînement** en direct. S’appuyer uniquement sur les `11` modèles déjà enregistrés et validés.

1. **[0:00 – 1:30] Présenter le Dashboard (`http://localhost:3000`) :**
   - Vérifier les pastilles vertes de la barre latérale (`API : En ligne`, `Registry : Connecté`).
   - Présenter l’inventaire des `9` jeux de données open data ANRT (`data.gov.ma`) et l’objectif décisionnel.
2. **[1:30 – 3:00] Explorer les indicateurs ANRT (`Indicateurs ANRT` → `/indicators`) :**
   - Afficher les `8` familles trimestrielles (séries normalisées issues des classeurs XLSX transposés).
3. **[3:00 – 4:30] Présenter les données historiques et QoS (`Qualité de service` → `/qos`) :**
   - Comparer la profondeur trimestrielle (`parc_internet`, `parc_mobile` : `83` trimestres `T1-2006 → T3-2026`) avec la série annuelle `indicateurs_qos` (`9` observations `2017–2025`), maintenue **strictement descriptive**.
4. **[4:30 – 6:30] Lancer une prévision Internet (`Prévisions & SHAP/LIME` → `/forecast`) :**
   - Sélectionner `parc_internet` aux horizons `h1, h2, h4, h8` (ancrage `T3-2026`, `44 306` milliers).
   - Montrer les prédictions réelles (`h1 ≈ 45 819.76` via `ridge v7`, `h8 ≈ 52 359.77` via `linear_trend v7`) et l’avertissement de fiabilité sur `h=8` (`3` points de test).
5. **[6:30 – 8:00] Montrer une prévision Mobile (et garde-fou Plaintes) :**
   - Sélectionner `parc_mobile` (`h1 ≈ 59 287.39` via `ridge v7`) puis évoquer `plaintes_particuliers` limité à `h1, h2, h4` (refus HTTP `404` démontrable sur `/docs` pour `h=8`).
6. **[8:00 – 9:45] Afficher les explications SHAP et LIME :**
   - Sur la même page `/forecast` (section prédiction manuelle/explication), montrer les `12` importances globales SHAP (`y_lag_1..4`, `t`, `annee`) et les `6` poids locaux LIME avec le rappel : *association statistique ≠ causalité*.
7. **[9:45 – 11:30] Montrer les modèles et métriques dans MLflow (`http://localhost:5000`) :**
   - Ouvrir l’expérience **`telecompulse-morocco`** (`502` runs) et l’onglet **Models** (`11` modèles enregistrés).
   - Montrer l’onglet **Modèles & MLOps** (`/models`) dans l’app Web comparant `val_mae` vs `test_mae` (`77` évaluations) et expliquer pourquoi `Ridge`/`LinearTrend` surpassent `XGBoost`/`FLAML` sur séries courtes.
8. **[11:30 – 13:00] Présenter le pipeline Prefect (`http://localhost:4200`) :**
   - Montrer le dashboard Prefect (flows `telecompulse-data-pipeline`, `telecompulse-ml-pipeline`, `telecompulse-full-pipeline` définis dans `pipelines/prefect/flows.py` et l’historique d’exécutions).
9. **[13:00 – 15:00] Montrer le déploiement Docker et Kubernetes :**
   - Dans un terminal : `docker compose ps` (architecture `api` non-root + `frontend` Nginx) et, si Kind tourne (`:30080`), `kubectl get pods,svc,pvc -n telecompulse` (parité stricte Compose/Kind, PVCs `Retain`, backup transactionnel SHA-256).

---

## 6. Solutions aux erreurs courantes

| Symptôme | Cause probable | Solution immédiate |
|---|---|---|
| `[ERREUR] Docker Desktop ne répond pas` | Docker Desktop arrêté ou en cours de démarrage | Lancer Docker Desktop, attendre l’icône verte, relancer `.\scripts\start_demo.ps1`. |
| `Le port 3000/8000/5000/4200 est déjà occupé` | Ancienne instance restée active | Exécuter `.\scripts\stop_demo.ps1` ou identifier le PID via `Get-NetTCPConnection -LocalPort <PORT> -State Listen`. |
| `mlflow ui` local dans `venv` renvoie `HTTP 500` (`FieldDescriptor ... label`) | `venv` contient `protobuf 7.37.0` (conflit avec `mlflow 2.16.2`) | `start_demo.ps1` contourne automatiquement ce problème via le conteneur `telecompulse-mlflow-ui` (`protobuf 5.29.6`). Ne pas forcer `venv\Scripts\python.exe -m mlflow ui` tant que `protobuf >= 6` est dans `venv`. |
| `prefect server start --help` échoue (`TypeError: make_metavar`) | Conflit d’affichage Rich/Typer avec `click 8.5.1` dans `venv` | Affecte uniquement `--help` ; le démarrage réel `.\venv\Scripts\python.exe -m prefect server start --host 127.0.0.1 --port 4200` fonctionne normalement. |
| Le navigateur ne s’ouvre pas tout seul | Politique Windows ou onglets bloqués | Copier manuellement les URLs affichées par `.\scripts\status_demo.ps1`. |

---

## 7. Commandes de secours manuelles (si `start_demo.ps1` échoue)

Exécuter dans des terminaux PowerShell séparés depuis `<racine-du-depot>` :

```powershell
# Terminal 1 — Application Web + API Backend (Docker Compose)
docker compose up -d
Start-Process "http://localhost:3000"

# Terminal 2 — MLflow UI (:5000) via l'image API (protobuf 5.29.6 compatible)
$repoPosix = (Get-Location).Path -replace "\\", "/"
docker run --rm -p 127.0.0.1:5000:5000 `
  -v "${repoPosix}/mlruns:/app/mlruns" `
  -v "${repoPosix}/mlartifacts:/app/mlartifacts" `
  telecompulse-api:latest `
  mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --default-artifact-root ./mlartifacts --host 0.0.0.0 --port 5000

# Terminal 3 — Prefect Server UI (:4200)
$env:PREFECT_API_URL = "http://127.0.0.1:4200/api"
.\venv\Scripts\python.exe -m prefect server start --host 127.0.0.1 --port 4200

# Arrêt manuel de secours (sans -v)
docker compose down
```

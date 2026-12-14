# TelecomPulse Morocco

**Plateforme d’analyse, de suivi et de prévision du marché des télécommunications au Maroc**, construite à partir des données ouvertes publiées par l’**ANRT** (*Agence Nationale de Réglementation des Télécommunications*) sur `data.gov.ma`.

> **Avertissement :** TelecomPulse Morocco est un projet indépendant d’ingénierie des données, de Machine Learning et de MLOps. Il exploite des données publiques ANRT mais **n’est pas une plateforme officielle de l’ANRT**. Les prévisions sont fournies à titre indicatif et comportent une incertitude croissante selon l’horizon.

---

## Table des matières

1. [Présentation du projet](#1-présentation-du-projet)
2. [Données ANRT et suivi DVC](#2-données-anrt-et-suivi-dvc)
3. [Pipeline Machine Learning et évaluation](#3-pipeline-machine-learning-et-évaluation)
4. [Architecture technique](#4-architecture-technique)
5. [Technologies utilisées](#5-technologies-utilisées)
6. [Installation et démarrage](#6-installation-et-démarrage)
7. [API REST FastAPI](#7-api-rest-fastapi)
8. [Explicabilité (SHAP / LIME) et Model Cards](#8-explicabilité-shap--lime-et-model-cards)
9. [Tests, qualité et CI/CD](#9-tests-qualité-et-cicd)
10. [Sauvegarde et restauration](#10-sauvegarde-et-restauration)
11. [Limites connues](#11-limites-connues)
12. [Structure du projet](#12-structure-du-projet)

---

## 1. Présentation du projet

### Problématique et objectifs
Le secteur marocain des télécommunications évolue rapidement (croissance du parc Internet mobile, saturation/renouvellement du parc mobile, évolution des usages voix/SMS et des réclamations consommateurs). Les données statistiques publiées par l’ANRT sont disponibles au format tableur (`XLSX`) avec une structure transposée (légendes de codes en en-tête et périodes en colonnes/lignes), ce qui complique leur exploitation directe dans des tableaux de bord ou des modèles prédictifs.

**TelecomPulse Morocco** automatise l’ensemble du cycle :
- **Ingestion et normalisation** des jeux de données ANRT sans altérer les fichiers bruts.
- **Modélisation prédictive multi-horizons** reproductible avec comparaison rigoureuse entre baselines statistiques et modèles ML/AutoML.
- **Traçabilité et gouvernance MLOps** (MLflow Tracking & Model Registry, Prefect, Model Cards, SHAP/LIME).
- **Mise à disposition** via une API FastAPI, une interface Web React/Vite servie par Nginx, Docker Compose et Kubernetes (Kind).

### Utilisateurs cibles et fonctionnalités
- **Analystes télécoms & décideurs** : consultation des séries historiques ANRT, analyse descriptive de la QoS et prévisions multi-horizons.
- **Data Scientists & ingénieurs MLOps** : inspection du Model Registry MLflow, comparaison des métriques validation/test, explications SHAP/LIME et sauvegardes transactionnelles.
- **Fonctionnalités disponibles** :
  - Tableau de bord KPIs et inventaire des 9 jeux de données ANRT.
  - Explorateur de séries trimestrielles historiques (8 familles d’indicateurs) et vue QoS annuelle descriptive.
  - Prévisions directes ancrées sur la dernière observation (`T3-2026`) aux horizons `h1`, `h2`, `h4`, `h8` selon la cible.
  - Prédictions manuelles avec explications globales SHAP et locales LIME associées.
  - Consultation des versions enregistrées dans MLflow, des métriques comparatives et des runs d’expérimentation.

---

## 2. Données ANRT et suivi DVC

Les données proviennent du portail Open Data du Maroc (`data.gov.ma`, producteur : ANRT) au format **XLSX**. Elles couvrent **9 familles distinctes** ayant des **fréquences et profondeurs différentes** :

| Clé dataset | Fichier brut | Granularité | Période couverte (audit) | Observations | Usage principal |
|---|---|---|---|---:|---|
| `parc_internet` | `parc_internet.xlsx` | Trimestrielle | `T1-2006 → T3-2026` | 83 | Prévision ML (`parc_internet_global`) & séries historiques |
| `parc_mobile` | `parc_mobile.xlsx` | Trimestrielle | `T1-2006 → T3-2026` | 83 | Prévision ML (`parc_mobile_global`) & séries historiques |
| `telephonie_fixe` | `telephonie_fixe.xlsx` | Trimestrielle | `T1-2006 → T3-2026` | 83 | Séries historiques |
| `trafic_voix_sms` | `trafic_voix_sms.xlsx` | Trimestrielle | `T1-2006 → T3-2026` | 83 | Séries historiques |
| `usage_moyen` | `usage_moyen.xlsx` | Trimestrielle | `T2-2010 → T3-2026` | 66 | Séries historiques |
| `arpm_facture` | `arpm_facture.xlsx` | Trimestrielle | `T2-2010 → T3-2026` | 66 | Séries historiques |
| `portabilite_mobile` | `portabilite_mobile.xlsx` | Trimestrielle | `T1-2016 → T3-2026` | 43 | Séries historiques |
| `plaintes` | `plaintes.xlsx` | Trimestrielle | `T1-2019 → T3-2026` | 31 | Prévision ML (`plaintes_particuliers`) & séries historiques |
| `indicateurs_qos` | `indicateurs_qos.xlsx` | **Annuelle** | `2017 → 2025` | 9 | **Descriptif uniquement** (aucun modèle prédictif) |

> **Important :** Toutes les séries n’ont pas la même fréquence — 8 jeux sont trimestriels tandis que `indicateurs_qos` est annuel (`9` points). En raison de ce faible volume, la QoS est volontairement limitée à une analyse descriptive.

### Préparation et séparation des données
1. **Données brutes (`data/raw/*.xlsx`)** : conservées en lecture seule, exclues de Git via [.gitignore](.gitignore) et suivies par **DVC** via les 9 pointeurs `data/raw/*.xlsx.dvc`.
2. **Données intermédiaires (`data/interim/*_tidy.csv`)** : produites par [anrt_parser.py](ml/preprocessing/anrt_parser.py) (extraction des légendes, normalisation des périodes `Tq-YYYY`).
3. **Données transformées (`data/processed/{target}_h{horizon}_{train,val,test,full}.csv`)** : produites par [data_pipeline.py](ml/preprocessing/data_pipeline.py) avec ingénierie de caractéristiques temporelles et découpage chronologique strict sans fuite de données.
4. **Rapports (`data/reports/`)** : audit qualité ([DATA_AUDIT.md](data/reports/DATA_AUDIT.md), `audit_report.json`), résumé de pipeline (`pipeline_summary.json`), comparaisons (`model_comparison.csv`) et explications (`explanations/*.json`).

---

## 3. Pipeline Machine Learning et évaluation

### Cibles et horizons retenus (`11` modèles enregistrés)
- **`parc_internet`** (`parc_internet_global`, milliers d’abonnés) : horizons **`h1, h2, h4, h8`** (`74` à `67` échantillons utilisables après lags ; `train: T1-2008 → T4-2021`, `val: T1-2022 → T4-2023`, `test` selon horizon jusqu’à `T2-2026`).
- **`parc_mobile`** (`parc_mobile_global`, milliers d’abonnés) : horizons **`h1, h2, h4, h8`** (mêmes découpages temporels).
- **`plaintes_particuliers`** (nombre de plaintes) : horizons **`h1, h2, h4`** uniquement (`22` à `19` échantillons utilisables ; `train: T1-2021 → T4-2022`, `val: T1-2023 → T4-2024`, `test` à partir de `T1-2025`). L’horizon `h8` n’est pas modélisé et est refusé par l’API (`HTTP 404`).

### Features et méthodologie
- **Approche directe par horizon** : un modèle dédié est entraîné pour prédire $y_{t+h}$ à partir de l’état observé en $t$.
- **Variables explicatives (`FULL_FEATURES`)** :
  - Lags de la cible : `y_lag_1`, `y_lag_2`, `y_lag_3`, `y_lag_4`, `y_lag_8`.
  - Variables temporelles et saisonnières : `t` (trimestres depuis `2000Q1`), `t_norm`, indicatrices trimestrielles `q2`, `q3`, `q4`, `annee`, `trimestre`.
- **Modèles évalués** (`7` candidats par cible × horizon, soit `77` évaluations) :
  - Baselines : `NaiveLast`, `NaiveSeasonal`, `LinearTrend` (régression linéaire sur `t` uniquement).
  - ML / AutoML : `Ridge` (`Pipeline(StandardScaler + Ridge)`), `RandomForest`, `XGBoost`, `FLAML` AutoML.
- **Sélection stricte** : le meilleur modèle par `(cible, horizon)` est sélectionné **uniquement sur la MAE de validation** (`val_mae`), puis évalué sur le jeu de test (`MAE`, `RMSE`, `sMAPE`, `R²`, MAE relative en `%` via `test_mae_pct`).

> **Constat réel :** Sur les séries tendancielles de long terme (`parc_internet h4/h8`, `parc_mobile h4`), `LinearTrend` ou `Ridge` surpassent régulièrement des modèles ensemblistes plus complexes sur la fenêtre de validation — la complexité n’implique pas une meilleure généralisation sur séries courtes.

### Modèles actuellement enregistrés dans MLflow Model Registry
- `telecompulse-parc_internet-h1` (`v7` — `ridge`), `h2` (`v7` — `ridge`), `h4` (`v7` — `linear_trend`), `h8` (`v7` — `linear_trend`).
- `telecompulse-parc_mobile-h1` (`v7` — `ridge`), `h2` (`v6` — `ridge`), `h4` (`v6` — `linear_trend`), `h8` (`v6` — `ridge`).
- `telecompulse-plaintes_particuliers-h1` (`v6` — `flaml`), `h2` (`v6` — `random_forest`), `h4` (`v6` — `xgboost`).

---

## 4. Architecture technique

1. **Ingestion et préparation** : [anrt_parser.py](ml/preprocessing/anrt_parser.py), [data_audit.py](ml/preprocessing/data_audit.py) et [data_pipeline.py](ml/preprocessing/data_pipeline.py).
2. **Pipeline ML** : [baselines.py](ml/training/baselines.py), [train.py](ml/training/train.py), [metrics.py](ml/evaluation/metrics.py) et [model_comparison.py](ml/evaluation/model_comparison.py).
3. **Expérimentation & Registre MLflow** : store SQLite local `mlruns/mlflow.db` et artefacts dans `mlruns/1/` (`mlartifacts/` en racine configurée).
4. **Orchestration Prefect** : flows [flows.py](pipelines/prefect/flows.py) et tâches [tasks.py](pipelines/prefect/tasks.py) (`telecompulse-data-pipeline`, `telecompulse-ml-pipeline`, `telecompulse-full-pipeline`).
5. **Explicabilité SHAP & LIME** : [explainer.py](ml/explainability/explainer.py) et [run_explanations.py](pipelines/scripts/run_explanations.py).
6. **Model Cards** : [model_card.py](ml/explainability/model_card.py) générant les 11 fiches `docs/MODEL_CARD_*.md`.
7. **API FastAPI** : [main.py](backend/app/main.py), [routes.py](backend/app/api/v1/routes.py), [model_loader.py](backend/app/ml/model_loader.py) (warm-up des 11 modèles au démarrage, fallback cross-OS pour URIs MLflow Windows→Linux).
8. **Frontend React / Vite** : application Web SPA dans [frontend/web/](frontend/web/) servie par Nginx avec reverse proxy interne `/api/`, `/health`, `/docs`, `/redoc`, `/openapi.json` vers `http://api:8000`.
9. **Docker & Docker Compose** : [Dockerfile.api](infrastructure/docker/Dockerfile.api) (multi-stage non-root `appuser`), [frontend/web/Dockerfile](frontend/web/Dockerfile) et [docker-compose.yml](docker-compose.yml).
10. **Kubernetes avec Kind** : manifestes Kustomize dans [infrastructure/kubernetes/](infrastructure/kubernetes/) avec `PersistentVolume` / `PersistentVolumeClaim` (`Retain`).
11. **Sauvegarde & Restauration** : [backup.py](scripts/backup/backup.py) (API transactionnelle SQLite + SHA-256) et [restore.py](scripts/backup/restore.py).

```mermaid
flowchart LR
    ANRT["Données ANRT (data/raw/*.xlsx + .dvc)"] --> Prep["Pipeline Données (anrt_parser & data_pipeline)"]
    Prep --> Proc["Données préparées (data/processed/*.csv)"]
    Proc --> Train["Entraînement ML (Baselines, Ridge, RF, XGBoost, FLAML)"]
    Prefect["Orchestration Prefect (flows.py)"] -.-> Prep
    Prefect -.-> Train
    Train --> MLflow["MLflow Tracking & Registry (mlruns/mlflow.db)"]
    Train --> Expl["SHAP / LIME & Model Cards (data/reports/explanations & docs/)"]
    MLflow --> API["Backend FastAPI (uvicorn :8000, appuser)"]
    Proc --> API
    Expl --> API
    API <--> Proxy["Frontend React/Vite + Reverse Proxy Nginx (:3000 Compose / :30080 Kind)"]
    Proxy --> Browser["Navigateur Utilisateur"]
    MLflow --> Backup["Backup / Restore (sqlite3.backup + .tar.gz + SHA-256)"]
    Proc --> Backup
```

---

## 5. Technologies utilisées

| Domaine | Technologies réellement utilisées |
|---|---|
| **Data Engineering** | Python 3.12, `pandas 2.2.3`, `numpy 1.26.4`, `openpyxl`, `xlrd`, `pyyaml`, `DVC 3.55.2` |
| **Machine Learning** | `scikit-learn 1.5.2` (Ridge, RandomForest), `xgboost 2.1.4`, `flaml 2.3.4`, `scipy 1.13.1`, `statsmodels 0.14.4` |
| **MLOps** | `MLflow 2.16.2`, `SQLite` (`sqlalchemy 2.0.36`, `alembic`), `Prefect 3.1.15` |
| **Explainable AI** | `SHAP 0.46.0` (`LinearExplainer`, `TreeExplainer`, `KernelExplainer`), `LIME 0.2.0.1` |
| **Backend** | `FastAPI 0.112.4`, `Uvicorn 0.30.6`, `Pydantic 2.14.4`, `pydantic-settings 2.3.4` |
| **Frontend** | `React 18.3`, `React Router 6`, `Vite 5.4`, `Nginx 1.27-alpine` |
| **Conteneurisation** | `Docker` (builds multi-stage), `Docker Compose` |
| **Orchestration** | `Kubernetes` (`v1.37.0`), `Kind` (`v0.33.0`), `Kustomize`, `kubectl` |
| **Tests & CI/CD** | `pytest 8.3.3`, `httpx 0.27.2`, `Vitest 2.1.8`, `@testing-library/react`, `GitHub Actions` |

---

## 6. Installation et démarrage

> **Note sur les données :** Le remote DVC privé `gdrive-storage` (`gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`) est configuré dans [.dvc/config](.dvc/config), mais l’authentification OAuth et le premier `dvc push` restent à finaliser. Vérifiez que `data/raw/*.xlsx`, `data/interim/`, `data/processed/`, `data/reports/` et `mlruns/mlflow.db` sont présents localement avant le démarrage des services.

### DVC et données brutes ANRT

Les 9 fichiers XLSX sont versionnés par **DVC** (non par Git). Un remote privé Google Drive (`gdrive-storage`, Folder ID `1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`) est déclaré dans `.dvc/config` (authentification OAuth et transfert initial `dvc push` non encore finalisés).

#### Prérequis
```powershell
# dvc==3.55.2 est inclus dans requirements.txt.
# dvc-gdrive==3.0.1 est installé dans le venv local du projet, mais n'est pas déclaré dans requirements.txt :
.\venv\Scripts\python.exe -m pip install dvc-gdrive==3.0.1
```

#### Configuration du remote
Le remote `gdrive-storage` est déjà déclaré dans `.dvc/config` avec le Folder ID `1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`. Sur un nouveau poste (ou en cas de reconfiguration), vérifier ou réappliquer sans secret :
```powershell
.\venv\Scripts\python.exe -m dvc remote list
# Si besoin de redéclarer :
.\venv\Scripts\python.exe -m dvc remote add --default gdrive-storage `
    gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S
.\venv\Scripts\python.exe -m dvc remote modify gdrive-storage `
    gdrive_use_service_account false
```

> **Sécurité :** ne jamais stocker de jetons OAuth ni d’identifiants `client_id` / `client_secret` dans `.dvc/config` ou Git (utiliser `--local` vers `.dvc/config.local`, ignoré par Git) et ne jamais rendre le dossier Drive public.

#### Authentification OAuth et test de connectivité (lecture seule)
```powershell
# Teste l'accès au remote sans téléchargement et déclenche le flux OAuth dans le navigateur
# (Note : DVC 3.55.2 ne supporte pas `dvc pull --dry-run` ; utiliser `dvc status -c`)
.\venv\Scripts\python.exe -m dvc status -c
```

#### Récupérer les données depuis Drive (après configuration)
```powershell
.\venv\Scripts\python.exe -m dvc pull
# → Télécharge data/raw/*.xlsx depuis le dossier Drive privé
```

#### Envoyer les données vers Drive (réservé aux membres autorisés)
```powershell
# NE PAS exécuter sans autorisation explicite du responsable du projet
.\venv\Scripts\python.exe -m dvc push
```

#### Vérifier l'état des données locales
```powershell
.\venv\Scripts\python.exe -m dvc status
# → "Data and pipelines are up to date." si tout est synchronisé
```

**Prérequis :** Windows PowerShell, Docker Desktop (moteur Linux), Git (et Python 3.12 si vous exécutez les scripts/tests locaux).

```powershell
# 1. Cloner le dépôt et se placer à la racine
git clone <url-du-depot>
cd telecom

# 2. (Optionnel pour tests/scripts locaux) Créer l'environnement Python
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Configurer les variables d'environnement locales (ne jamais commiter .env)
Copy-Item .env.example .env

# 4. Construire et démarrer Frontend + Backend en arrière-plan
docker compose build
docker compose up -d

# 5. Vérifier l'état et les healthchecks
docker compose ps
Invoke-RestMethod -Uri http://localhost:3000/health | ConvertTo-Json
```

- **Frontend Web :** http://localhost:3000
- **Healthcheck (via Nginx) :** http://localhost:3000/health
- **Swagger UI (via Nginx) :** http://localhost:3000/docs
- **API Backend directe :** http://localhost:8000/docs
- **Logs et arrêt :**
  ```powershell
  docker compose logs -f
  docker compose down   # Conserve les données hôtes (ne pas utiliser -v sans nécessité)
  ```

Documentation détaillée : [DOCKER_COMPOSE.md](docs/DOCKER_COMPOSE.md) et [DOCKER_BACKEND.md](docs/DOCKER_BACKEND.md).

---

### B. Parcours Kubernetes avec Kind (`http://localhost:30080`)

**Prérequis :** Docker Desktop, `kubectl`, `kind` (`winget install -e --id Kubernetes.kind --accept-package-agreements --accept-source-agreements`).

Les images `telecompulse-api:latest` et `telecompulse-frontend:latest` doivent être construites localement (ex. via `docker compose build`) avant leur chargement dans Kind.

```powershell
# Option 1 : Déploiement automatisé tout-en-un
.\infrastructure\kubernetes\deploy_kind.ps1
```

Ou étape par étape :

```powershell
# 1. Générer la configuration Kind avec les chemins locaux du dépôt
.\infrastructure\kubernetes\deploy_kind.ps1 -GenerateConfigOnly

# 2. Créer le cluster Kind et vérifier les nœuds
kind create cluster --name telecompulse-cluster --config infrastructure/kubernetes/.kind-config.generated.yaml
kubectl cluster-info
kubectl get nodes

# 3. Charger les images locales dans Kind
kind load docker-image telecompulse-api:latest --name telecompulse-cluster
kind load docker-image telecompulse-frontend:latest --name telecompulse-cluster

# 4. Déployer les manifestes Kustomize
kubectl apply -k infrastructure/kubernetes

# 5. Vérifier les Pods et les PVC
kubectl get all,pvc,pv -n telecompulse
kubectl wait --for=condition=available --timeout=300s deployment/telecompulse-api -n telecompulse
kubectl wait --for=condition=available --timeout=300s deployment/telecompulse-frontend -n telecompulse
```

- **Frontend Web (Kind) :** http://localhost:30080
- **Healthcheck (via Nginx) :** http://localhost:30080/health
- **Swagger UI (via Nginx) :** http://localhost:30080/docs

Documentation détaillée (incl. Secret optionnel et nettoyage) : [KUBERNETES_DEPLOYMENT.md](docs/KUBERNETES_DEPLOYMENT.md).

---

## 7. API REST FastAPI

Documentation interactive OpenAPI / Swagger : `/docs` (et ReDoc : `/redoc`).

| Catégorie | Méthode | Chemin exact | Description |
|---|---|---|---|
| **Health** | `GET` | `/health` *(aussi `/api/v1/health`)* | État de l’API et accessibilité du Model Registry MLflow |
| **Datasets** | `GET` | `/api/v1/datasets` | Inventaire et provenance ANRT des 9 jeux de données |
| **Indicators** | `GET` | `/api/v1/indicators` | Catalogue des 8 jeux d’indicateurs trimestriels |
| **Indicators** | `GET` | `/api/v1/indicators/{dataset}` | Séries historiques trimestrielles d’un dataset |
| **QoS** | `GET` | `/api/v1/indicators/qos` | Indicateurs QoS annuels (`2017–2025`, usage descriptif uniquement) |
| **Models** | `GET` | `/api/v1/models` | Liste des modèles enregistrés dans MLflow Registry |
| **Models** | `GET` | `/api/v1/models/{name}/versions/{version}` | Détails, métriques, paramètres et tags d’une version |
| **Experiments** | `GET` | `/api/v1/experiments` | Métadonnées de l’expérience MLflow et liste des runs |
| **Metrics** | `GET` | `/api/v1/metrics` | Tableau comparatif validation/test issu de `model_comparison.csv` |
| **Forecast** | `POST` | `/api/v1/forecast` | Prévision ancrée multi-horizons (`parc_internet`, `parc_mobile`, `plaintes_particuliers`) |
| **Predictions** | `POST` | `/api/v1/predictions` | Prédiction unitaire à partir de features explicites (sans défauts silencieux) |
| **Explanations** | `GET` | `/api/v1/predictions/{prediction_id}/explanation` | Bundle SHAP global/local + LIME local + avertissement non-causal |

---

## 8. Explicabilité (SHAP / LIME) et Model Cards

- **SHAP global et local** : [explainer.py](ml/explainability/explainer.py) sélectionne automatiquement l’explainer adapté (`LinearExplainer` pour `Ridge`/`LinearTrend`, `TreeExplainer` pour `RandomForest`/`XGBoost`, `KernelExplainer` échantillonné pour `FLAML`) et calcule l’importance moyenne absolue ainsi que les contributions par observation.
- **LIME local** : fournit des poids de substitution locaux (`lime_weights`) autour du dernier point de test pour contextualiser une prédiction individuelle.
- **Avertissement causal obligatoire** : les attributions SHAP/LIME mesurent sur quelles variables d’entrée le modèle s’est appuyé (**associations statistiques, pas des relations de causalité**). Sur des séries temporelles à tendance, la prédominance des lags (`y_lag_*`) et de l’index temporel (`t`) est attendue.
- **Model Cards** : 11 fiches générées dans `docs/MODEL_CARD_*.md` (ex. [MODEL_CARD_parc_internet_h1.md](docs/MODEL_CARD_parc_internet_h1.md)) détaillant usage prévu, hors-périmètre, splits, métriques validation/test et limites.

---

## 9. Tests, qualité et CI/CD

### Commandes d’exécution locales
```powershell
# Tests backend (155 tests)
.\venv\Scripts\python.exe -m pytest backend/tests/ -v --tb=short -rs

# Tests frontend (5 tests Vitest + build Vite)
Set-Location frontend\web
npm test -- --run
npm run build
```

### Derniers résultats vérifiés (état de référence actuel)
- **Backend (`pytest`) :** **155/155 tests passés** (`test_api.py` : 46, `test_parser.py` : 28, `test_pipeline.py` : 25, `test_metrics.py` : 16, `test_model_cards.py` : 14, `test_explainability.py` : 12, `test_baselines.py` : 8, `test_backup_restore.py` : 6).
- **Frontend (`vitest`) :** **5/5 tests passés** (`App.test.jsx` avec appels `fetch` mockés) ; build de production Vite réussi.
- **Intégration continue ([ci.yml](.github/workflows/ci.yml)) :** définit deux jobs indépendants à chaque push/PR sur `master`/`main` :
  - `backend-tests` (`windows-latest`, Python 3.12) : exécute `pytest backend/tests/ -v --tb=short -rs`.
  - `frontend-tests` (`ubuntu-latest`, Node 20) : exécute `npm ci`, `npm test` et `npm run build` dans `frontend/web`.
  - **Limite CI connue :** tant que les données ne sont pas poussées et accessibles sans OAuth interactif depuis le remote DVC, les tests dépendant des fichiers bruts, traités ou de `mlruns/mlflow.db` (`test_parser.py`, `test_pipeline.py`, `test_api.py`) sont explicitement ignorés (`-rs`) en CI distante ; ce workflow n’a pas encore été observé à distance faute de `git push`.

---

## 10. Sauvegarde et restauration

La procédure complète PowerShell est documentée dans [BACKUP_RESTORE.md](docs/BACKUP_RESTORE.md).

- **Éléments sauvegardés** (`scripts/backup/backup.py`) : base SQLite `mlruns/mlflow.db` via l’API transactionnelle **`sqlite3.Connection.backup()`**, artefacts MLflow (`mlruns/`, `mlartifacts/`), données ANRT et rapports SHAP/LIME (`data/`), ainsi que les configurations non secrètes (`params.yaml`, `.env.example`, `docker-compose.yml`, `Dockerfiles`, `nginx.conf`). Les fichiers `.env` et secrets sont systématiquement exclus.
- **Intégrité et traçabilité** : chaque archive `.tar.gz` est accompagnée d’un manifeste JSON et d’un fichier `.sha256`, avec vérification post-création (`PRAGMA integrity_check == ok`, contrôle SHA-256 et vérification d’absence de `.env`).
- **Restauration isolée et protégée** (`scripts/backup/restore.py`) :
  - Restauration vers un dossier isolé via `--target-dir <dossier_temporaire>`.
  - Restauration en production protégée par `--production` **et** confirmation explicite (`RESTAURER-PRODUCTION`).
- **Limites** : les archives sont stockées localement dans `backups/` (exclu de Git et des contextes Docker).

---

## 11. Limites connues

- **SQLite mono-instance (`mlruns/mlflow.db`)** : conçu pour `1` réplique backend ; une montée en charge multi-répliques nécessiterait un serveur MLflow et un SGBD client/serveur (ex. PostgreSQL).
- **Stockage mémoire des `prediction_id`** (`PredictionService._store`) : les identifiants issus de `POST /api/v1/predictions` sont conservés en RAM et réinitialisés au redémarrage du backend (n’affecte ni `/api/v1/forecast` ni les explications JSON persistées sur disque).
- **Stockage Kind basé sur `hostPath`** (`extraMounts` + `ReadWriteOnce`) : adapté au développement local mono-nœud sous Docker Desktop, non adapté à un cluster multi-nœuds en production.
- **Remote DVC Google Drive non encore peuplé** : `data/raw/*.xlsx` est suivi localement par `.dvc`, et le remote privé `gdrive-storage` (`gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`) est déclaré dans `.dvc/config`, mais l’authentification OAuth et le premier `dvc push` restent à finaliser — voir [docs/PHASE_5_7_LOT2_REPORT.md](docs/PHASE_5_7_LOT2_REPORT.md).
- **Sauvegardes locales uniquement** : pas de réplication automatique vers un stockage objet distant (S3/NAS).
- **Aucun déploiement public en production** : application exécutée localement (Docker Compose `:3000`, Kind `:30080`).
- **QoS descriptive uniquement** : `9` observations annuelles (`2017–2025`), exclue de toute modélisation prédictive.
- **Horizons longs et séries courtes** : `h=8` repose sur `3` points de test ; `plaintes_particuliers` compte `22` observations utilisables (`h=8` refusé).

---

## 12. Structure du projet

```text
telecom/
├── .dockerignore
├── .env.example
├── .gitignore
├── README.md
├── docker-compose.yml
├── params.yaml
├── pytest.ini
├── requirements.txt
├── setup.py
├── backend/
│   ├── app/
│   │   ├── api/v1/routes.py
│   │   ├── core/config.py
│   │   ├── ml/model_loader.py
│   │   ├── schemas/
│   │   └── services/
│   └── tests/
├── data/
│   ├── raw/                  # Fichiers ANRT bruts + pointeurs .dvc
│   ├── interim/              # Séries trimestrielles et QoS normalisées (*_tidy.csv)
│   ├── processed/            # Jeux train/val/test/full par cible × horizon
│   └── reports/              # DATA_AUDIT.md, model_comparison.csv, explanations/
├── docs/
│   ├── BACKUP_RESTORE.md
│   ├── DOCKER_BACKEND.md
│   ├── DOCKER_COMPOSE.md
│   ├── KUBERNETES_DEPLOYMENT.md
│   ├── MODEL_CARD_*.md       # 11 Model Cards générées
│   └── PHASE_5_*_REPORT.md   # Rapports d'audit et de lots
├── frontend/
│   ├── web/                  # Frontend React/Vite + Nginx + tests Vitest
│   └── application-expo/     # Squelette mobile Phase 1 (hors périmètre Phase 5)
├── infrastructure/
│   ├── docker/Dockerfile.api
│   └── kubernetes/           # kind-config.yaml, deploy_kind.ps1, kustomization.yaml, manifests
├── ml/
│   ├── evaluation/
│   ├── explainability/
│   ├── preprocessing/
│   └── training/
├── pipelines/
│   ├── prefect/
│   └── scripts/run_explanations.py
└── scripts/
    └── backup/               # backup.py & restore.py
```

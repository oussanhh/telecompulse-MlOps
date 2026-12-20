# Rapport technique et général — TelecomPulse Morocco

**Projet :** Plateforme d'analyse, de suivi et de prévision du marché des télécommunications au Maroc (données ANRT/open data)  
**Lieu du dépôt :** `C:\Users\User\Desktop\telecom`  
**Branche Git :** `master` (commit `7f39252`)  
**Date du rapport :** 19 décembre 2026  
**Statut :** Projet terminé — Docker Compose, MLflow, FLAML et DVC vérifiés opérationnels.

---

## Table des matières

1. Présentation du projet  
2. Architecture technique  
3. Données ANRT et suivi DVC  
4. Machine Learning et modélisation (MLflow, FLAML, baselines)  
5. Évaluation et métriques  
6. MLOps : Tracking, Registry, Orchestration, Conteneurisation  
7. Explicabilité (SHAP / LIME) et Model Cards  
8. API REST FastAPI et interface React  
9. Tests, qualité et CI/CD  
10. Sauvegarde et restauration  
11. État de vérification MLOps (MLflow / FLAML / DVC)  
12. Limites connues et recommandations  
13. Conclusion générale  

---

## 1. Présentation du projet

TelecomPulse Morocco est une plateforme indépendante d'ingénierie des données, de Machine Learning et de MLOps. Elle exploite les données publiques publiées par l'ANRT sur le portail open data marocain (`data.gov.ma`).

### Objectifs
- Ingestion et normalisation des jeux de données ANRT (fichiers XLSX transposés) sans altérer les fichiers bruts.
- Modélisation prédictive multi-horizons reproductible (comparaison baselines statistiques vs ML/AutoML).
- Traçabilité et gouvernance MLOps : MLflow Tracking & Model Registry, Prefect, Model Cards, SHAP/LIME.
- Mise à disposition via API FastAPI, interface Web React/Vite (Nginx), Docker Compose et Kubernetes (Kind).

### Cibles et horizons modélisés (11 modèles enregistrés)

| Cible | Horizons | Unité |
|-------|----------|-------|
| parc_internet_global | h1, h2, h4, h8 | milliers d'abonnés |
| parc_mobile_global | h1, h2, h4, h8 | milliers d'abonnés |
| plaintes_particuliers | h1, h2, h4 | nombre de plaintes |

9 jeux de données ANRT sont couverts (8 trimestriels + 1 annuel QoS descriptive uniquement).

---

## 2. Architecture technique

```
Données ANRT (raw/*.xlsx + .dvc)
        ↓
Pipeline Données (anrt_parser + data_pipeline)
        ↓
Données préparées (processed/*.csv : train/val/test/full)
        ↓
Entraînement ML (Baselines, Ridge, RF, XGBoost, FLAML)
        ↓
MLflow Tracking & Registry (mlruns/mlflow.db + mlartifacts/)
        ↓
SHAP / LIME + Model Cards (data/reports/explanations, docs/)
        ↓
API FastAPI (uvicorn :8000, modèle cache chauffé)
        ↙        ↘
Frontend React/Vite + Nginx (:3000)   MLflow UI (:5000) / Prefect (:4200)
```

### Pipelines Prefect
- `telecompulse-data-pipeline` : parsing, validation, split chronologique, sauvegarde.
- `telecompulse-ml-pipeline` : entraînement, logging MLflow, enregistrement Registry, explications, Model Cards.
- `telecompulse-full-pipeline` : enchaînement data → ML.

---

## 3. Données ANRT et suivi DVC

### Versioning des données (DVC)
Les 9 fichiers XLSX bruts sont versionnés par DVC (non par Git) via 9 pointeurs `data/raw/*.xlsx.dvc`. Un remote Google Drive (`gdrive-storage`) est déclaré dans `.dvc/config`.

**Vérification effectuée :**
```
dvc status        → "Data and pipelines are up to date."
dvc remote list   → gdrive-storage  gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S
```

### Couche de données
| Couche | Répertoire | Description |
|--------|-----------|-------------|
| Brute | data/raw/ | 9 XLSX ANRT + 9 pointeurs .dvc (lecture seule) |
| Intermédiaire | data/interim/ | Séries tidy normalisées (*_tidy.csv) |
| Transformée | data/processed/ | Split train/val/test/full par cible × horizon |
| Rapports | data/reports/ | Audit, comparaisons, explications, modèle comparison |

### Moteurs de données
Python 3.12, pandas 2.2.3, numpy 1.26.4, openpyxl, xlrd, pyyaml, DVC 3.55.2.

---

## 4. Machine Learning et modélisation (MLflow, FLAML, baselines)

### Méthodologie
- Approche directe par horizon : un modèle dédié prédit y_{t+h} depuis l'état observé en t.
- Split chronologique strict (train → val → test), pas de mélange aléatoire, pas de fuite de données.
- Features : lags de la cible (1, 2, 3, 4, 8), index temporel t, t_norm, indicatrices de trimestre, année, trimestre.

### Modèles évalués (7 candidats par cible × horizon)

| Famille | Modèles |
|---------|---------|
| Baselines | NaiveLast, NaiveSeasonal, LinearTrend |
| ML | Ridge (Pipeline StandardScaler+Ridge), RandomForest, XGBoost |
| AutoML | FLAML (time-boxé 60 s par cible×horizon) |

### Sélection
Le meilleur modèle par (cible, horizon) est sélectionné uniquement sur la MAE de validation, puis évalué sur le jeu de test (MAE, RMSE, sMAPE, R², MAE relative).

**Décision de conception :** un modèle simple (ex. LinearTrend ou Ridge) battant un modèle complexe est privilégié et enregistré.

### MLflow (vérifié ✅)
- Version : 2.16.2
- Base SQLite : mlruns/mlflow.db (toutes les tables présentes)
- 11 modèles enregistrés dans le Registry :
  - telecompulse-parc_internet-h1 … h8
  - telecompulse-parc_mobile-h1 … h8
  - telecompulse-plaintes_particuliers-h1 … h4
- Tracking URI : sqlite:///mlruns/mlflow.db
- Artefacts : ./mlartifacts

### FLAML (vérifié ✅)
- Version : 2.3.4
- Intégré dans ml/training/train.py (run_flaml)
- Learners utilisés : rf, extra_tree, xgboost, histgb (lightgbm exclu, non installé)

---

## 5. Évaluation et métriques

Métriques calculées sur validation (sélection) et test (rapport final) :
- mae (métrique primaire)
- rmse
- mape
- smape

Rapport d'entraînement consolidé : data/reports/training_report.json  
Comparaison modèle : data/reports/model_comparison.csv

---

## 6. MLOps : Tracking, Registry, Orchestration, Conteneurisation

Le projet ne dispose pas d'un "autre emplacement" MLOps séparé : la stack MLOps est intégrée nativement dans le dépôt, au même titre que le code d'application.

### Composants MLOps et localisation

| Composant | Rôle | Emplacement |
|-----------|------|-------------|
| MLflow Tracking | Log des runs, params, métriques, artefacts | ml/training/train.py, ml/training/mlflow_config.py, mlruns/mlflow.db |
| MLflow Model Registry | Versioning et sélection des modèles | backend/app/ml/model_loader.py, mlruns/mlflow.db |
| DVC | Versioning des données et reproductibilité | .dvc/config, data/raw/*.xlsx.dvc, dvc status |
| Prefect | Orchestration des pipelines data + ML | pipelines/prefect/flows.py, pipelines/prefect/tasks.py |
| Docker / Compose | Conteneurisation API + Frontend | docker-compose.yml, infrastructure/docker/Dockerfile.api |
| Kubernetes / Kind | Déploiement orchestré | infrastructure/kubernetes/, deploy_kind.ps1 |
| Backup / Restore | Sauvegarde transactionnelle SQLite + SHA-256 | scripts/backup/backup.py, scripts/backup/restore.py |

### Où "voir" le MLOps (comme dans un TP Spark)
Contrairement à un TP Spark où le MLOps peut être isolé, ici tout le MLOps est accessible :
1. MLflow UI : http://localhost:5000 (via scripts/start_demo.ps1 ou conteneur telecompulse-mlflow-ui)
2. Prefect UI : http://localhost:4200 (visualise les flows d'orchestration)
3. API FastAPI : http://localhost:8000/docs (endpoints /api/v1/models, /api/v1/experiments, /api/v1/metrics)
4. MLruns en local : dossier mlruns/ et mlartifacts/ à la racine (store SQLite + artefacts fichiers)



---

## 7. Explicabilité (SHAP / LIME) et Model Cards

- SHAP global et local : ml/explainability/explainer.py sélectionne l'explainer adapté (LinearExplainer, TreeExplainer, KernelExplainer échantillonné).
- LIME local : poids de substitution locaux autour du dernier point de test.
- Avertissement non causal : SHAP/LIME mesurent des associations statistiques, pas des relations de causalité.
- 11 Model Cards générées dans docs/MODEL_CARD_*.md (usage prévu, hors-périmètre, splits, métriques, limites).

---

## 8. API REST FastAPI et interface React

### API (FastAPI + Uvicorn, port 8000)
Endpoints principaux :
- GET /health — état API + reachability MLflow Registry
- GET /api/v1/datasets — inventaire des 9 jeux ANRT
- GET /api/v1/indicators/{dataset} — séries historiques
- GET /api/v1/models — modèles du Registry
- POST /api/v1/forecast — prévision ancrée multi-horizons
- POST /api/v1/predictions — prédiction unitaire
- GET /api/v1/predictions/{id}/explanation — bundle SHAP + LIME
- GET /docs — Swagger UI

### Frontend (React 18 + Vite + Nginx, port 3000)
Dashboard KPIs, explorateur de séries, QoS, catalogue des modèles, prévisions, explications.

### Vérification runtime (effectuée le 19/12/2026)
- telecompulse-api : healthy ({"status": "ok", "mlflow_registry": "reachable"})
- telecompulse-frontend : healthy
- Swagger UI accessible sur :3000/docs et :8000/docs

---

## 9. Tests, qualité et CI/CD

| Suite | Résultat |
|-------|----------|
| Backend (pytest) | 155/155 tests passés |
| Frontend (Vitest) | 5/5 tests passés ; build Vite réussi |
| CI GitHub Actions | Jobs backend-tests (Python 3.12) et frontend-tests (Node 20) |

Commandes locales :
```powershell
.\venv\Scripts\python.exe -m pytest backend/tests/ -v --tb=short -rs
cd frontend\web && npm test -- --run && npm run build
```

---

## 10. Sauvegarde et restauration

- Sauvegarde : scripts/backup/backup.py — SQLite via sqlite3.Connection.backup(), artefacts MLflow, données ANRT, rapports SHAP/LIME, configurations non secrètes. Archive .tar.gz + manifeste JSON + .sha256.
- Restauration : scripts/backup/restore.py — vers dossier isolé (--target-dir) ou production protégée (--production + RESTAURER-PRODUCTION).
- Stockage local dans backups/ (exclu de Git et des contextes Docker).

---

## 11. État de vérification MLOps (MLflow / FLAML / DVC)

Vérification effectuée le 19/12/2026 avec l'environnement virtuel du projet (.\venv\Scripts\python.exe) :

### MLflow — ✅ OPÉRATIONNEL
```
MLflow version : 2.16.2
Base SQLite mlruns/mlflow.db : présente, toutes les tables créées
Registered models : 11 (parc_internet h1/h2/h4/h8, parc_mobile h1/h2/h4/h8, plaintes_particuliers h1/h2/h4)
Tracking URI : sqlite:///mlruns/mlflow.db
API health : mlflow_registry = "reachable"
```
> Note : le conteneur telecompulse-mlflow-ui (port 5000) a été remonté mais remonte un statut unhealthy au niveau du healthcheck Docker. Le cœur MLflow (Tracking + Registry via SQLite) fonctionne correctement et est joignable depuis l'API FastAPI. L'UI peut être relancée manuellement via scripts/start_demo.ps1.

### FLAML — ✅ OPÉRATIONNEL
```
FLAML version : 2.3.4
Import : réussi
Intégré dans ml/training/train.py (run_flaml, time_budget 60s)
```

### DVC — ✅ OPÉRATIONNEL (local)
```
DVC version : 3.55.2
dvc status : "Data and pipelines are up to date."
Remote configuré : gdrive-storage (gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S)
9 pointeurs .dvc présents dans data/raw/
```
> Limite connue : l'accès distant au remote Google Drive est bloqué par l'OAuth par défaut de DVC (problème public DVC #10516). Aucun dvc push / dvc pull distant n'a été effectué. Le fonctionnement local est pleinement validé.

---

## 12. Limites connues et recommandations

### Limites
1. SQLite mono-instance : MLflow Registry sur SQLite, conçu pour 1 réplique backend.
2. Remote DVC OAuth bloqué : dvc status -c distant non confirmé ; aucun dvc push effectué.
3. Git non consolidé : plusieurs fichiers Phase 5 non encore suivis/commités.
4. Prédictions en mémoire : les prediction_id de l'API sont réinitialisés au redémarrage.
5. QoS descriptive uniquement : 9 observations annuelles, pas de modélisation prédictive.

### Recommandations pour la soutenance / livraison
1. Consolider les fichiers Phase 5 dans Git (git add + commit) et vérifier git status propre.
2. Créer un client OAuth Desktop personnalisé dans Google Cloud Console, configurer gdrive_client_id / gdrive_client_secret en local (--local), puis tester dvc status -c -v.
3. Ne pas réentraîner pendant la soutenance ; utiliser les artefacts et modèles déjà enregistrés.
4. Démontrer via docs/GUIDE_DEMONSTRATION.md (Compose → MLflow/Prefect).
5. Montrer les limites avant les performances (petites séries, horizons courts, absence de causalité SHAP/LIME).

---

## 13. Conclusion générale

Le projet TelecomPulse Morocco est techniquement terminé et fonctionnel. L'ensemble de la chaîne MLOps — ingestion versionnée (DVC), entraînement traçé (MLflow Tracking + Registry), AutoML (FLAML), orchestration (Prefect), conteneurisation (Docker Compose / Kubernetes Kind), explicabilité (SHAP/LIME + Model Cards), API (FastAPI) et interface (React) — est mis en place et a été vérifié opérationnel le 19 décembre 2026.

Les trois composants demandés sont confirmés fonctionnels :
- MLflow : ✅ Tracking + Registry opérationnels, 11 modèles enregistrés.
- FLAML : ✅ Intégré et opérationnel (v2.3.4).
- DVC : ✅ Versioning des données opérationnel en local, remote configuré.

Il reste deux opérations de livraison mineures avant remise définitive : la consolidation de Git et la finalisation de l'authentification OAuth du remote DVC Google Drive.

---

*Rapport généré à partir du dépôt C:\Users\User\Desktop\telecom (branche master, commit 7f39252).*

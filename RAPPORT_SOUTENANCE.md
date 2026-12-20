# TelecomPulse Morocco — Rapport et Support de Soutenance

> Projet d’ingénierie des données, Machine Learning et MLOps basé sur les données ouvertes ANRT (data.gov.ma).

---

## 1. État des lieux technique (audit verrouillé)

### 1.1 Infrastructure en cours d'exécution

| Service | Conteneur | Image | Port | État |
|---|---|---|---|---|
| Backend FastAPI | `telecompulse-api` | `telecompulse-api:latest` | `0.0.0.0:8000 → 8000` | **Up (healthy)** |
| Frontend React/Vite + Nginx | `telecompulse-frontend` | `telecompulse-frontend:latest` | `0.0.0.0:3000 → 80` | **Up (healthy)** |

### 1.2 URLs d'accès (validées)

| Accès | URL | Statut |
|---|---|---|
| Frontend web | http://localhost:3000 | ✅ OK |
| Healthcheck (via Nginx) | http://localhost:3000/health | ✅ `{"status": "ok", ...}` |
| API directe | http://localhost:8000/health | ✅ `{"status": "ok", ...}` |
| Swagger UI | http://localhost:3000/docs | ✅ Chargé |
| Inventaire datasets | http://localhost:3000/api/v1/datasets | ✅ 9 jeux ANRT |
| Registre MLflow modèles | http://localhost:3000/api/v1/models | ✅ 11 modèles |
| Métriques comparatives | http://localhost:3000/api/v1/metrics | ✅ 77 évaluations |

### 1.3 Réponse Healthcheck (preuve textuelle)

```json
{
  "status": "ok",
  "service": "telecompulse-morocco",
  "version": "0.1.0",
  "mlflow_registry": "reachable"
}
```

---

## 2. Les 4 technologies clés du projet

### 2.1 AutoML (FLAML)

**Rôle :** FLAML est l'un des 7 candidats évalués pour chaque paire *(cible × horizon)* dans le pipeline d'entraînement. Il explore automatiquement l'espace des hyperparamètres et sélectionne le meilleur algorithme sous-jacent (LightGBM, CatBoost, etc.).

**Méthodologie de sélection :** le meilleur modèle est choisi **uniquement sur la MAE de validation** (`val_mae`), puis évalué sur le jeu de test (MAE, RMSE, sMAPE, R²).

**Résultat obtenu (registre MLflow chargé par l'API) :**

| Modèle MLflow | Version | Algorithme retenu | Cible | Horizon |
|---|---|---|---|---|
| `telecompulse-parc_internet-h1` | v7 | ridge | parc_internet | h1 |
| `telecompulse-parc_internet-h2` | v7 | ridge | parc_internet | h2 |
| `telecompulse-parc_internet-h4` | v7 | linear_trend | parc_internet | h4 |
| `telecompulse-parc_internet-h8` | v7 | linear_trend | parc_internet | h8 |
| `telecompulse-parc_mobile-h1` | v7 | ridge | parc_mobile | h1 |
| `telecompulse-parc_mobile-h2` | v6 | ridge | parc_mobile | h2 |
| `telecompulse-parc_mobile-h4` | v6 | linear_trend | parc_mobile | h4 |
| `telecompulse-parc_mobile-h8` | v6 | ridge | parc_mobile | h8 |
| `telecompulse-plaintes_particuliers-h1` | v6 | **flaml** | plaintes_particuliers | h1 |
| `telecompulse-plaintes_particuliers-h2` | v6 | random_forest | plaintes_particuliers | h2 |
| `telecompulse-plaintes_particuliers-h4` | v6 | xgboost | plaintes_particuliers | h4 |

**Analyse des résultats :**
- **FLAML a été sélectionné pour 1 modèle sur 11** : `plaintes_particuliers-h1` (MAE de validation = 60.91).
- Sur les séries tendancielles à long terme (`parc_internet`, `parc_mobile`), des modèles plus simples (`ridge`, `linear_trend`) surpassent FLAML et les modèles ensemblistes.
- **Conclusion métier :** sur des séries courtes, la complexité d'AutoML n'implique pas systématiquement une meilleure généralisation. Une approche hybride (baselines + ML + AutoML) est pertinente.

### 2.2 DVC (Data Version Control)

**Rôle :** versioning des données brutes ANRT (9 fichiers `.xlsx` dans `data/raw/`) non stockés dans Git. Traçabilité de la préparation : `raw` → `interim` (`*_tidy.csv`) → `processed` (`*_train/val/test/full.csv`).

**Remote configuré :** `gdrive-storage` → `gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S` (Google Drive privé).

**Résultat obtenu :**
```
Data and pipelines are up to date.
```

| Fichier brut | Pointeur DVC |
|---|---|
| `parc_internet.xlsx` | `parc_internet.xlsx.dvc` |
| `parc_mobile.xlsx` | `parc_mobile.xlsx.dvc` |
| `telephonie_fixe.xlsx` | `telephonie_fixe.xlsx.dvc` |
| `trafic_voix_sms.xlsx` | `trafic_voix_sms.xlsx.dvc` |
| `usage_moyen.xlsx` | `usage_moyen.xlsx.dvc` |
| `arpm_facture.xlsx` | `arpm_facture.xlsx.dvc` |
| `portabilite_mobile.xlsx` | `portabilite_mobile.xlsx.dvc` |
| `plaintes.xlsx` | `plaintes.xlsx.dvc` |
| `indicateurs_qos.xlsx` | `indicateurs_qos.xlsx.dvc` |

**Limite :** l'authentification OAuth et le premier `dvc push` vers le remote Drive ne sont pas encore finalisés. Les données sont cependant présentes localement et le projet fonctionne sans dépendance réseau.

### 2.3 Docker & Docker Compose

**Rôle :** conteneurisation du backend FastAPI et du frontend React/Vite (Nginx). Garantit l'isolation, la reproductibilité et le déploiement en une commande.

**Architecture Compose :**
- `api` : image Python multi-stage, utilisateur non-root `appuser`, volumes montés sur `mlruns/`, `mlartifacts/`, `data/`.

---

## 3. Résultats ML détaillés (extrait de `/api/v1/metrics`)

L'API expose 77 évaluations (7 candidats × 11 cibles/horizons). Exemple de lecture pour l'horizon h1 :

| Modèle | MAE validation | MAE test | Sélectionné |
|---|---|---|---|
| naive_last | 4196.49 | 8932.90 | Non |
| naive_seasonal | 3400.74 | 2524.51 | Non |
| linear_trend | 2342.15 | 1453.31 | Non |
| **ridge** | **842.50** | 1948.87 | **Oui** |
| random_forest | 3899.61 | 8626.75 | Non |
| xgboost | 4044.74 | 8873.41 | Non |
| flaml | 3644.51 | 8380.92 | Non |

**Observation clé :** le modèle sélectionné (`ridge` pour h1) a la meilleure MAE de validation (842.50), ce qui valide la stratégie de sélection sur `val_mae`.

---

## 4. Structure suggérée pour le rapport de soutenance

```
1. Introduction et problématique
   - Contexte : marché télécom Maroc, données ANRT (data.gov.ma)
   - Objectifs : ingestion, normalisation, prévision multi-horizon, mise en production

2. Architecture technique
   - Stack : Python 3.12, FastAPI, React/Vite, Nginx, MLflow, Prefect, DVC, Docker, Kubernetes
   - Diagramme de flux : ANRT → Parsing → Pipeline → Entraînement → MLflow → API → Frontend

3. Données (DVC)
   - 9 jeux de données ANRT, granularité trimestrielle/annuelle
   - Versioning DVC, remote Google Drive, traçabilité raw → interim → processed

4. Machine Learning et AutoML
   - 3 cibles : parc_internet, parc_mobile, plaintes_particuliers
   - Horizons : h1, h2, h4, h8 (selon cible)
   - 7 candidats évalués dont FLAML (AutoML)
   - Sélection sur MAE de validation, 11 modèles enregistrés dans MLflow

5. Conteneurisation et déploiement
   - Docker Compose : backend :8000, frontend :3000 (en production)
   - Kubernetes/Kind : préparé, non déployé (port 30080 prévu)

6. Résultats et démonstration
   - Endpoints validés : /health, /api/v1/datasets, /api/v1/models, /api/v1/metrics
   - Swagger UI accessible
   - Tableau comparatif validation/test

7. Limites et travaux futurs
   - DVC remote Drive non peuplé (OAuth en attente)
   - Kubernetes non déployé
   - SQLite mono-instance pour MLflow

8. Conclusion
```

---

## 5. Structure suggérée pour la présentation (slides)

| Slide | Titre | Contenu clé |
|---|---|---|
| 1 | Titre du projet | TelecomPulse Morocco — Analyse et prévision du marché télécom Maroc |
| 2 | Problématique | Données ANRT brutes complexes, besoin d'automatisation et de prévision |
| 3 | Architecture | FastAPI + React/Vite + Nginx, MLflow, Docker Compose, (Kind prêt) |
| 4 | Données & DVC | 9 jeux ANRT, versioning DVC, remote Google Drive, traçabilité |
| 5 | ML & AutoML | 7 candidats dont FLAML, sélection sur val_mae, 11 modèles MLflow |
| 6 | Résultats | Exemple h1 : ridge sélectionné (MAE val 842.50), 77 évaluations |
| 7 | Démonstration live | http://localhost:3000, /health, /docs, /api/v1/models |
| 8 | Déploiement | Docker Compose (en cours), Kubernetes/Kind (préparé, port 30080) |
| 9 | Limites & travaux futurs | DVC Drive, K8s déploiement, MLflow multi-instance |
| 10 | Conclusion | Projet complet et fonctionnel, stack MLOps opérationnelle |

---

## 6. Commandes pour la démonstration le jour de la soutenance

```powershell
# Vérifier que tout est lancé
docker compose ps

# Tester l'API (dans PowerShell)
Invoke-RestMethod -Uri http://localhost:3000/health | ConvertTo-Json

# Ouvrir Swagger dans le navigateur
start http://localhost:3000/docs

# Voir les logs si nécessaire
docker compose logs -f

# Arrêter proprement après la soutenance
docker compose down
```

---

**Dernière vérification effectuée le 16/12/2026 :** tous les services sont `healthy`, les données DVC sont à jour, et les 4 technologies (AutoML, DVC, Docker, Kubernetes) sont documentées avec leurs résultats concrets.
- `frontend` : build Vite en production servie par Nginx, reverse proxy interne `/api/` → `http://api:8000`.

**Résultat obtenu :**

```powershell
docker compose build      # OK : 2 images construites
docker compose up -d      # OK : 2 conteneurs démarrés
```

| Image | Taille | État |
|---|---|---|
| `telecompulse-api:latest` | 3.33 GB | ✅ Buildée |
| `telecompulse-frontend:latest` | 73.9 MB | ✅ Buildée (Vite build réussi en 1.68s) |

**Vérifications fonctionnelles :** tous les endpoints répondent correctement (health, datasets, models, metrics, Swagger).

### 2.4 Kubernetes (Kind)

**Rôle :** orchestration conteneurisée sur un cluster local Kind (*Kubernetes IN Docker*) pour un déploiement plus proche de la production.

**Ce qui est prêt dans le projet :**
- Manifestes Kustomize dans `infrastructure/kubernetes/`
- Script d'automatisation : `infrastructure/kubernetes/deploy_kind.ps1`
- Configuration Kind : `.kind-config.generated.yaml`
- PersistentVolume / PersistentVolumeClaim (`Retain`, `hostPath`) adapté au mono-nœud local
- Images `telecompulse-api:latest` et `telecompulse-frontend:latest` déjà buildées et prêtes à être chargées via `kind load docker-image`

**État actuel :** Kubernetes est **préparé mais non déployé** dans cette session. Le projet tourne via Docker Compose. Le port d'accès prévu pour Kind serait `http://localhost:30080`.

**Pour passer à K8s (procédure prête) :**
```powershell
.\infrastructure\kubernetes\deploy_kind.ps1
kind load docker-image telecompulse-api:latest --name telecompulse-cluster
kind load docker-image telecompulse-frontend:latest --name telecompulse-cluster
kubectl apply -k infrastructure/kubernetes
```
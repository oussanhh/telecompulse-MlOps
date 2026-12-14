# PHASE 5.6 — LOT 3 : RAPPORT DE NETTOYAGE ET HYGIÈNE DU DÉPÔT

**Date :** 2026-12-08  
**Branche :** `master` (aucun commit réalisé, aucune opération destructive sur Git, Docker, Kind, données ou modèles)

---

## 1. Inventaire initial

| Élément | Suivi Git | Références dans le dépôt | Usage actuel | Statut retenu |
|---|---|---|---|---|
| `backend/mlruns/` (`0/meta.yaml`, `.trash/`, `models/`) | Non suivi | Uniquement `.dockerignore` (prévention) | Vide (`0` run, `0` modèle, `0` artefact) | **Supprimé** |
| `requirements-phase1.txt` | Suivi | Aucune référence trouvée | 100 % couvert à versions identiques par `requirements.txt` | **Supprimé** |
| `infrastructure/docker/Dockerfile.mlflow` | Non suivi | Aucune dans `docker-compose.yml` actif | Base future pour serveur MLflow distant | **Conservé (legacy documenté)** |
| `infrastructure/docker/Dockerfile.prefect` | Non suivi | Aucune dans `docker-compose.yml` actif | Base future pour serveur/worker Prefect | **Conservé (legacy documenté)** |
| `infrastructure/kubernetes/mlflow-{deployment,service}.yml` | Non suivi | Exclu de `kustomization.yaml` | Base future K8s MLflow (`emptyDir`, image non construite) | **Conservé (legacy annoté + exclu)** |
| `infrastructure/kubernetes/prefect-{deployment,service}.yml` | Non suivi | Exclu de `kustomization.yaml` | Base future K8s Prefect (`emptyDir`, image non construite) | **Conservé (legacy annoté + exclu)** |
| `mlartifacts/`, `notebooks/`, `ml/features/` | Mixte | `mlartifacts/` monté par Compose & Kind | Répertoire d’artefacts MLflow + scaffolds Phase 1 | **Conservés** |

---

## 2. Fichiers conservés et raisons

- [Dockerfile.mlflow](file:///c:/Users/User/Desktop/telecom/infrastructure/docker/Dockerfile.mlflow) et [Dockerfile.prefect](file:///c:/Users/User/Desktop/telecom/infrastructure/docker/Dockerfile.prefect) : conservés pour un éventuel déploiement futur de services MLflow/Prefect dédiés.
- [mlflow-deployment.yml](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/mlflow-deployment.yml), [mlflow-service.yml](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/mlflow-service.yml), [prefect-deployment.yml](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/prefect-deployment.yml), [prefect-service.yml](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/prefect-service.yml) : conservés comme référence hors déploiement actif.
- `mlartifacts/` : conservé car monté comme volume persistant dans Docker Compose et Kind (`MLFLOW_ARTIFACT_ROOT`).
- `notebooks/`, `ml/features/`, `frontend/application-expo/` : conservés conformément aux règles du projet.

---

## 3. Fichiers supprimés et justifications

1. **`backend/mlruns/`** : répertoire résiduel non suivi contenant uniquement un espace par défaut vide (`0/meta.yaml`, `0` run, `0` modèle, `0` artefact) créé par erreur avant centralisation sur `./mlruns/mlflow.db`. La règle `backend/mlruns/` est conservée dans [.dockerignore](file:///c:/Users/User/Desktop/telecom/.dockerignore) par sécurité si quelqu’un relance Uvicorn depuis `backend/`.
2. **`requirements-phase1.txt`** : zéro référence dans les scripts, Dockerfiles, CI ou documentations ; ses 11 dépendances épinglées figurent déjà à l’identique dans [requirements.txt](file:///c:/Users/User/Desktop/telecom/requirements.txt).

---

## 4. Fichiers legacy documentés

- Ajout d’un en-tête explicite `# LEGACY / FUTURE USE` ou `# LEGACY / NON ACTIF — Exclu de infrastructure/kubernetes/kustomization.yaml` dans les 6 fichiers Docker/Kubernetes MLflow et Prefect.
- Création de [LEGACY_COMPONENTS.md](file:///c:/Users/User/Desktop/telecom/infrastructure/LEGACY_COMPONENTS.md) expliquant leur statut, leur raison d’être conservés et la consigne d’utiliser exclusivement `kubectl apply -k infrastructure/kubernetes`.

---

## 5. Correction du `SyntaxWarning`

- **Fichier :** [main.py](file:///c:/Users/User/Desktop/telecom/backend/app/main.py#L1-L10).
- **Correction :** passage du docstring d’en-tête en raw string (`r"""..."""`) afin d’éliminer `SyntaxWarning: invalid escape sequence '\S'` sur `..\venv\Scripts\python.exe` sans modifier aucun comportement.
- **Contrôle global :** compilation de tous les fichiers `.py` du dépôt avec `-B -W error::SyntaxWarning` (`py_compile`) → **0 erreur et 0 avertissement**.

---

## 6. Vérifications de références

- Recherche récursive sur tout le dépôt pour `requirements-phase1` : **0 référence** restante.
- Vérification de tous les imports Python principaux (`app.main`, `app.api.v1.routes`, `app.ml.model_loader`, `ml.preprocessing.*`, `ml.explainability.explainer`, `pipelines.scripts.run_explanations`, `scripts.backup.*`) : **tous valides**.
- `README.md` inchangé (il ne référençait ni `backend/mlruns/` ni `requirements-phase1.txt`).

---

## 7. Résultats des tests (après nettoyage)

- **Python syntax & imports (`-B -W error::SyntaxWarning`) :** `ALL_PY_COMPILE_AND_IMPORTS_OK`.
- **Backend `pytest` :** **135/135 passés** (`89` unitaires/pipeline + `46` API).
- **Frontend (`frontend/web/`) :**
  - `npm test` (Vitest) : **2/2 passés**.
  - `npm run build` (Vite) : succès (`dist/assets/index-D5a80rDq.js` `194.39 kB`, `881ms`).
- **Validation des configurations :**
  - `kubectl kustomize infrastructure/kubernetes` : valide, `0` Secret, `0` référence `prefect`/`mlflow-`.
  - `docker compose config --quiet` : code de sortie `0`.

---

## 8. État des environnements

- **Docker Compose (`http://localhost:3000/health`) :** `{"status":"ok","service":"telecompulse-morocco","version":"0.1.0","mlflow_registry":"reachable"}`.
- **Kubernetes Kind (`http://localhost:30080/health`) :** `{"status":"ok","service":"telecompulse-morocco","version":"0.1.0","mlflow_registry":"reachable"}`.
- Conteneurs, volumes, cluster Kind, données ANRT et modèles MLflow intégralement préservés.

---

## 9. Limites restantes

- `backend/app/core/logging_config.py` reste un module utilitaire secondaire non appelé par `main.py` (conservé intact).
- Les images Docker déjà en cours d’exécution n’ont pas été reconstruites volontairement (`backend/app/main.py` modifié uniquement sur le docstring sur disque ; sera pris en compte au prochain rebuild).

---

## Verdict : **VALIDÉ**

# PHASE 5.6 — LOT 1 : RAPPORT DE PORTABILITÉ ET CORRECTIONS KUBERNETES

**Date :** 2026-12-08  
**Branche :** `master` (aucun commit réalisé, aucune opération Git destructive effectuée)

---

## 1. État Git avant intervention

- **Branche active :** `master` (`5` commits : `10cb60b` Phase 1 → `529f011` Phase 4).
- **Fichiers modifiés (non indexés) :** `.env.example`, `.gitignore`, `backend/app/ml/model_loader.py`.
- **Fichiers/dossiers non suivis :** `.dockerignore`, `data/external/`, `data/interim/`, `data/processed/`, `data/raw/.gitkeep`, `data/reports/audit_report.json`, `docker-compose.yml`, `docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md`, `docs/KUBERNETES_DEPLOYMENT.md`, `docs/PHASE_5_5_FINAL_AUDIT.md`, `frontend/`, `infrastructure/`, `scripts/`.
- Tout le travail non commité a été préservé intégralement.

---

## 2. Fichiers modifiés

- [data_audit.py](file:///c:/Users/User/Desktop/telecom/ml/preprocessing/data_audit.py) : remplacement des chemins absolus Windows par résolution dynamique via `PROJECT_ROOT`.
- [run_explanations.py](file:///c:/Users/User/Desktop/telecom/pipelines/scripts/run_explanations.py) : remplacement du chemin absolu Windows de `explanations_dir` par résolution via `PROJECT_ROOT`.
- [kind-config.yaml](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/kind-config.yaml) : transformation en modèle portable utilisant `${TELECOMPULSE_ROOT}`.
- [deploy_kind.ps1](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/deploy_kind.ps1) : calcul dynamique de la racine du dépôt indépendamment du répertoire courant, génération de `.kind-config.generated.yaml`, support de `-GenerateConfigOnly`, et application conditionnelle de `secrets.yaml` local.
- [kustomization.yaml](file:///c:/Users/User/Desktop/telecom/infrastructure/kubernetes/kustomization.yaml) : retrait de `secrets.example.yaml` des ressources appliquées.
- [.gitignore](file:///c:/Users/User/Desktop/telecom/.gitignore) : ajout de `infrastructure/kubernetes/.kind-config.generated.yaml`.
- [KUBERNETES_DEPLOYMENT.md](file:///c:/Users/User/Desktop/telecom/docs/KUBERNETES_DEPLOYMENT.md) : mise à jour des procédures PowerShell (génération config Kind, chemins locaux, création optionnelle du Secret, vérification des PVC).

---

## 3. Chemins absolus remplacés

| Fichier | Ancien chemin codé en dur | Nouveau chemin dynamique |
|---|---|---|
| `ml/preprocessing/data_audit.py` | `Path(r"C:\Users\User\Desktop\telecom\data\raw")` | `PROJECT_ROOT / "data" / "raw"` |
| `ml/preprocessing/data_audit.py` | `Path(r"C:\Users\User\Desktop\telecom\data\reports")` | `PROJECT_ROOT / "data" / "reports"` |
| `pipelines/scripts/run_explanations.py` | `Path(r"C:\Users\User\Desktop\telecom\data\reports\explanations")` | `PROJECT_ROOT / "data" / "reports" / "explanations"` |
| `infrastructure/kubernetes/kind-config.yaml` | `C:/Users/User/Desktop/telecom/{mlruns,mlartifacts,data}` | `${TELECOMPULSE_ROOT}/{mlruns,mlartifacts,data}` résolu dans `.kind-config.generated.yaml` |

---

## 4. Nouvelle stratégie de résolution des chemins

- **Côté Python (`pathlib.Path`)** : `PROJECT_ROOT = Path(__file__).resolve().parents[2]` (indépendant du répertoire courant `os.getcwd()`, compatible Windows et Linux).
- **Côté Kind / PowerShell (`deploy_kind.ps1`)** :
  - Calcul de `$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path` puis conversion en slashes POSIX (`$repoRootPosix`) pour Docker Desktop / Kind.
  - Vérification de l’existence de `mlruns/`, `mlartifacts/` et `data/`.
  - Génération de `infrastructure/kubernetes/.kind-config.generated.yaml` (ignoré par Git) en conservant exactement les `containerPath` attendus par `persistent-volume.yaml` (`/mnt/telecompulse/mlruns`, `/mnt/telecompulse/mlartifacts`, `/mnt/telecompulse/data`).

---

## 5. Correction du Secret Kubernetes

- **Avant :** `infrastructure/kubernetes/kustomization.yaml` référençait `secrets.example.yaml` dans `resources:`, ce qui appliquait un Secret factice à chaque `kubectl apply -k`.
- **Après :** `secrets.example.yaml` a été retiré de `kustomization.yaml` et reste exclusivement documentaire.
- **Vérification des références :** dans `api-deployment.yml`, `envFrom` référence `configMapRef: telecompulse-config` (qui porte toutes les variables nécessaires à FastAPI) et `secretRef: telecompulse-secrets` avec `optional: true`. Aucune variable obligatoire n’est requise depuis ce Secret, ce qui garantit le fonctionnement local même sans `Secret` déployé.
- **Déploiement local optionnel :** documenté dans `KUBERNETES_DEPLOYMENT.md` via `kubectl create secret generic ... --from-env-file=.env` ou via `infrastructure/kubernetes/secrets.yaml` (ignoré par Git) appliqué automatiquement par `deploy_kind.ps1` s’il existe.

---

## 6. Tests exécutés et résultats réels

1. **Test depuis un autre répertoire courant (`C:\Users\User\AppData\Local\Temp`)** :
   - `ml.preprocessing.data_audit` → `RAW_DIR = C:\Users\User\Desktop\telecom\data\raw`, `REPORTS_DIR = C:\Users\User\Desktop\telecom\data\reports` ; `audit_file('parc_internet', ...)` exécuté sans erreur.
   - `pipelines.scripts.run_explanations` → `PROJECT_ROOT = C:\Users\User\Desktop\telecom`, existence de `data/reports/explanations` vérifiée.
   - `deploy_kind.ps1 -GenerateConfigOnly` depuis `%TEMP%` → détection correcte de `C:\Users\User\Desktop\telecom` et génération de `.kind-config.generated.yaml` avec les `3` `hostPath` exacts.
2. **Validation Kustomize & Kubernetes** :
   - `kubectl kustomize infrastructure/kubernetes` : rendu valide, `0` ressource `kind: Secret` générée (`Rendered Secret resources count: 0`), `3` PVs et `3` PVCs (`telecompulse-mlruns-pvc`, `telecompulse-mlartifacts-pvc`, `telecompulse-data-pvc`) correctement référencés dans `api-deployment.yml`.
   - `kubectl apply --dry-run=client -k infrastructure/kubernetes` : succès.
   - `kubectl apply --dry-run=server -k infrastructure/kubernetes` : succès (`server dry run`).
3. **Suite de tests existante (non-régression)** :
   - Tests unitaires/pipeline (`test_baselines.py`, `test_metrics.py`, `test_parser.py`, `test_pipeline.py`, `test_explainability.py`) : **89/89 passés**.
   - Tests API (`test_api.py`, hors sandbox) : **46/46 passés**.
   - **Total : 135/135 tests passent.**

---

## 7. Vérification de non-régression

- Environnements actifs préservés sans interruption :
  - Kind (`http://localhost:30080/health`) → `{"status":"ok","service":"telecompulse-morocco","version":"0.1.0","mlflow_registry":"reachable"}`.
  - Docker Compose (`http://localhost:3000/health`) → `{"status":"ok","service":"telecompulse-morocco","version":"0.1.0","mlflow_registry":"reachable"}`.
- Aucune donnée ANRT ni aucun modèle MLflow modifié ; aucune image reconstruite ; aucun volume ni cluster supprimé.

---

## 8. Limites restantes

- **Exécution complète de `run_explanations.py` non relancée** : pour respecter la contrainte de ne pas altérer les artefacts générés en Phase 3/4, le script a été validé par import/résolution de `PROJECT_ROOT` et `test_explainability.py` (`12/12` passés), sans réécrire les JSON d’explications ni les Model Cards.
- **Cluster Kind existant** : le cluster `telecompulse-cluster` déjà actif a conservé l’ancien `Secret` factice créé en Lot 5.4 (non supprimé pour ne pas perturber l’environnement en cours ; tout nouveau déploiement via `kubectl apply -k` n’en crée plus).
- **Chemins absolus dans `mlruns/mlflow.db`** : toujours présents dans la base SQLite historique (gérés de manière transparente au runtime par le fallback `_load_registered_artifact` dans `backend/app/ml/model_loader.py`).

---

## Verdict : **VALIDÉ**

La portabilité Windows des scripts Python et de la configuration Kind est assurée, `secrets.example.yaml` n’est plus appliqué par Kustomize, et les deux environnements déployés restent pleinement opérationnels avec `135/135` tests au vert.

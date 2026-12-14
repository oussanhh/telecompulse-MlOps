# PHASE 5.8 — LOT C : PRÉPARATION ET PUBLICATION GITHUB

**Date :** 2026-12-10  
**Branche :** `master` (aucun commit, aucun push, aucun changement de branche, aucune suppression, aucune modification Docker/Kind/données/modèles)  
**Référence antérieure lue :** `docs/PHASE_5_7_LOT1_REPORT.md`

---

## 1. Audit Git et sécurité avant staging (Étape 1)

### État Git observé
- **Branche locale :** `master` (`5` commits historiques : `10cb60b` → `529f011`).
- **Remote Git (`git remote -v`) :** **vide** (aucun remote configuré).
- **Index / staging (`git diff --cached`) :** **vide** (`0` fichier stagé).
- **Hygiène diff (`git diff --check`) :** code de sortie `0` (`0` erreur d’espacement ni marqueur de conflit).
- **Modifications suivies (`git diff --stat`) :** `11` éléments (`10` modifiés, `1` supprimé : `requirements-phase1.txt` ; `97 insertions(+), 39 deletions(-)`).
  - Évolution depuis `PHASE_5_7_LOT1_REPORT.md` (`9` éléments) : ajout de `M .dvc/.gitignore`, `M .dvc/config` (Lot 5.7-2) et mise à jour de `M ml/preprocessing/data_audit.py` (Lot 5.8-A).
- **Fichiers non suivis (`--untracked-files=all`) :** `80` fichiers avant création de ce rapport (**`81`** avec `docs/PHASE_5_8_LOT_C_REPORT.md`).

### Contrôle des exclusions, secrets et chemins personnels
- **Éléments exclus automatiquement via `.gitignore` et `.dvc/.gitignore` (`git check-ignore -v` vérifié) :**
  - `.env`, `.dvc/config.local`, `.dvc/tmp/gdrive-user-credentials.json`, `infrastructure/kubernetes/secrets.yaml`, `infrastructure/kubernetes/.kind-config.generated.yaml`
  - `data/raw/*.xlsx` (`9` fichiers), `data/interim/*.csv` (`9` fichiers), `data/processed/*.csv` (`36` fichiers)
  - `mlruns/` (dont `mlruns/mlflow.db`), `backups/`, `venv/`, `frontend/web/node_modules/`, `frontend/web/dist/`, `.dvc/cache/`, `.dvc/tmp/`, `.pytest_cache/`, `**/__pycache__/`
- **Élément volontairement exclu de la publication (non ignoré mais omis des `git add` ciblés) :**
  - `frontend/application-expo/` (`14` fichiers — squelette mobile pré-Phase 5 conservé intact en local, exclu de `master`).
- **DVC conservé sans secrets :**
  - `.dvc/.gitignore`, `.dvc/config` (`gdrive-storage` → `gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`, `gdrive_use_service_account = false`), et les `9` pointeurs `data/raw/*.xlsx.dvc` déjà suivis dans Git.
- **Scan chemins personnels (`C:\Users` / `C:/Users`) :**
  - **`0` occurrence** dans tout le code Python, Frontend Web, scripts backup, manifests Kubernetes actifs, Dockerfiles, `README.md`, `data/reports/audit_report.json` et guides actifs (`BACKUP_RESTORE.md`, `DOCKER_BACKEND.md`, `DOCKER_COMPOSE.md`, `KUBERNETES_DEPLOYMENT.md`).
  - Seule occurrence technique trouvée dans le code : `infrastructure/kubernetes/.kind-config.generated.yaml` (ignoré par `.gitignore`).
  - Mentions historiques : présentes uniquement dans certains journaux d’audit (`PHASE_5_5_FINAL_AUDIT.md`, `PHASE_5_6_LOT*`, `PHASE_5_7_LOT1`, `PHASE_5_8_LOT_A`, `PHASE_5_8_FINALIZATION_PLAN.md`) à titre de citation d’audit (voir décision Commit 8 ci-dessous).
- **Cohérence du `README.md` :** aligné avec l’état réel depuis le Lot 5.8-A (`155` tests backend, `5` tests Vitest frontend, CI `backend-tests` + `frontend-tests` documentée, `dvc status -c`, `dvc-gdrive==3.0.1` hors `requirements.txt`, remote `gdrive-storage` avec mention honnête que OAuth et `dvc push` ne sont pas encore finalisés).

---

## 2. Stratégie de commits atomiques proposée (Étape 2)

> **Règle stricte :** utiliser uniquement `git add <chemins_exacts>` (jamais `git add .`) afin d’exclure `frontend/application-expo/` (`14` fichiers). Vérifier `git diff --cached` avant chaque commit.

### Commit 1 — `chore: improve repository hygiene, path portability, and DVC config`
- **Fichiers (`12`) :**
  `.gitignore`, `.env.example`, `.dvc/.gitignore`, `.dvc/config`, `ml/preprocessing/data_audit.py`, `pipelines/scripts/run_explanations.py`, `data/reports/audit_report.json`, `data/raw/.gitkeep`, `data/interim/.gitkeep`, `data/processed/.gitkeep`, `data/external/.gitkeep`, et suppression `requirements-phase1.txt` (déjà `D` dans le working tree, à stager explicitement avec `git add -u requirements-phase1.txt`).
- **Justification :** pose les exclusions de sécurité (secrets, credentials DVC, backups, manifests générés), la configuration DVC non sensible (`gdrive-storage`) et la portabilité des chemins Python/`audit_report.json`.

### Commit 2 — `feat: add container-portable MLflow loader, CORS config, and backup tooling`
- **Fichiers (`4`) :**
  `backend/app/main.py`, `backend/app/ml/model_loader.py`, `scripts/backup/backup.py`, `scripts/backup/restore.py`
- **Justification :** regroupe les adaptations backend nécessaires au déploiement conteneurisé et les scripts transactionnels de sauvegarde/restauration SQLite + SHA-256.

### Commit 3 — `feat: add Docker backend image and Docker Compose orchestration`
- **Fichiers (`4` ou `6` selon inclusion legacy) :**
  `.dockerignore`, `docker-compose.yml`, `infrastructure/docker/Dockerfile.api`, `infrastructure/LEGACY_COMPONENTS.md`
  *(+ optionnellement `infrastructure/docker/Dockerfile.mlflow`, `infrastructure/docker/Dockerfile.prefect` documentés dans `LEGACY_COMPONENTS.md`)*
- **Justification :** isole la couche Docker locale reproductible.

### Commit 4 — `feat: add React Vite web dashboard and Nginx reverse proxy`
- **Fichiers (`20`) :**
  `frontend/web/.dockerignore`, `frontend/web/Dockerfile`, `frontend/web/index.html`, `frontend/web/nginx.conf`, `frontend/web/package.json`, `frontend/web/package-lock.json`, `frontend/web/vite.config.js`, `frontend/web/src/App.jsx`, `frontend/web/src/main.jsx`, `frontend/web/src/services/api.js`, `frontend/web/src/styles/app.css`, `frontend/web/src/components/Layout.jsx`, `frontend/web/src/components/SeriesChart.jsx`, `frontend/web/src/pages/DashboardPage.jsx`, `frontend/web/src/pages/ForecastPage.jsx`, `frontend/web/src/pages/IndicatorsPage.jsx`, `frontend/web/src/pages/ModelsPage.jsx`, `frontend/web/src/pages/QosPage.jsx`, `frontend/web/src/test/App.test.jsx`, `frontend/web/src/test/setup.js`
- **Justification :** isole tout le frontend Web validé (sans toucher à `frontend/application-expo/`).

### Commit 5 — `feat: add Kubernetes Kind manifests and deployment script`
- **Fichiers (`12` actifs + `4` legacy documentés) :**
  `infrastructure/kubernetes/namespace.yml`, `infrastructure/kubernetes/kustomization.yaml`, `infrastructure/kubernetes/kind-config.yaml`, `infrastructure/kubernetes/configmap.yml`, `infrastructure/kubernetes/secrets.example.yaml`, `infrastructure/kubernetes/persistent-volume.yaml`, `infrastructure/kubernetes/persistent-volume-claim.yaml`, `infrastructure/kubernetes/api-deployment.yml`, `infrastructure/kubernetes/api-service.yml`, `infrastructure/kubernetes/frontend-deployment.yaml`, `infrastructure/kubernetes/frontend-service.yaml`, `infrastructure/kubernetes/deploy_kind.ps1`
  *(+ optionnellement `infrastructure/kubernetes/mlflow-deployment.yml`, `mlflow-service.yml`, `prefect-deployment.yml`, `prefect-service.yml` annotés `# LEGACY` et exclus de `kustomization.yaml`)*
- **Justification :** isole le déploiement Kind portable et Kustomize sans Secret applicatif réel.

### Commit 6 — `test: add backup/model-card tests and frontend CI workflow`
- **Fichiers (`4`) :**
  `pytest.ini`, `backend/tests/test_backup_restore.py`, `backend/tests/test_model_cards.py`, `.github/workflows/ci.yml`
- **Justification :** ajoute les suites de tests Phase 5.6 et active le job `frontend-tests` en CI après présence de `frontend/web/package-lock.json`.

### Commit 7 — `docs: update README and deployment/backup documentation`
- **Fichiers (`5`) :**
  `README.md`, `docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md`, `docs/KUBERNETES_DEPLOYMENT.md`
- **Justification :** publie la documentation principale et les guides d’exploitation entièrement nettoyés de tout chemin personnel.

### Commit 8 *(décision requise : inclure pour traçabilité académique ou exclure du repo public)* — `docs: add phase 5.5-5.8 audit and finalization reports`
- **Fichiers (`11`) :**
  `PHASE_5_8_FINALIZATION_PLAN.md`, `docs/PHASE_5_5_FINAL_AUDIT.md`, `docs/PHASE_5_6_LOT1_REPORT.md` à `LOT5_REPORT.md`, `docs/PHASE_5_7_LOT1_REPORT.md`, `docs/PHASE_5_7_LOT2_REPORT.md`, `docs/PHASE_5_8_LOT_A_REPORT.md`, `docs/PHASE_5_8_LOT_C_REPORT.md`
- **Justification :** ces rapports assurent la traçabilité complète du travail MLOps devant un jury, mais contiennent quelques traces de chemins `C:\Users\User\...` citées lors des audits initiaux. Selon votre préférence, on peut les inclure dans ce Commit 8 dédié ou les laisser locaux hors Git.

*(Rappel comptage : `11` modifiés/supprimé + `4` `.gitkeep` + `1` `audit_report.json` + `1` `.dockerignore` + `1` `docker-compose.yml` + `2` `scripts/backup/` + `2` `backend/tests/` + `20` `frontend/web/` + `20` `infrastructure/` + `1` `README.md` + `4` guides `docs/` + `11` plans/rapports `PHASE_5_*` = `11` modifiés + `67` non suivis publiables + `14` `frontend/application-expo/` exclus = `81` non suivis au total.)*

---

## 3. Configuration GitHub requise (Étape 3)

- **État actuel :** `git remote -v` est **vide**. Aucun dépôt GitHub n’est lié.
- **Informations à me fournir avant le `git push` :**
  1. **L’URL exacte de votre dépôt GitHub** (ex. `https://github.com/<votre-compte>/<nom-du-repo>.git` ou `git@github.com:...`). Créez le dépôt **vide** sur GitHub (sans `README`, `.gitignore` ni licence pré-générés, pour éviter un conflit d’historique).
  2. **Branche cible recommandée :** conserver `master` (alignée sur l’historique local et déjà déclarée dans `.github/workflows/ci.yml` : `branches: [master, main]`), ou créer `main` seulement si souhaité.
  3. **Visibilité recommandée :**
     - **Public** : idéal pour un **portfolio** et pour partager directement l’URL avec un enseignant/recruteur, ainsi que pour exécuter GitHub Actions sans quota privé limité — **sans risque de fuite**, car `.env`, secrets OAuth, `.dvc/config.local`, données brutes ANRT et `mlruns/` sont exclus et le dossier Google Drive reste privé.
     - **Privé** : à préférer uniquement si votre établissement exige une confidentialité stricte jusqu’à la soutenance (penser alors à ajouter l’enseignant comme collaborateur).

---

## 4. Contrôles de validation et séquence prête à exécuter (Étape 4)

### État actuel vérifié
- `git diff --cached` : **vide** (`0` fichier stagé pour le moment).
- Tests validés sans modification applicative depuis Lot A :
  - **Backend (`pytest`) :** **`155 passed in 19.19s`** (`0` échec, `0` ignoré).
  - **Frontend (`Vitest`) :** **`5 passed in 377ms`** (`App.test.jsx`).
- Aucun secret, `.env`, `.dvc/config.local`, donnée brute `.xlsx` ni `frontend/application-expo/` dans le périmètre à commiter.

### Séquence PowerShell prête pour exécution après votre autorisation

```powershell
# Vérification préalable
git status --short
git diff --cached

# Exécution séquentielle des Commits 1 à 7 (+ Commit 8 si validé) avec contrôle git diff --cached avant chaque commit :
# 1. Commit 1 (hygiène, DVC config, portabilité)
git add .gitignore .env.example .dvc/.gitignore .dvc/config ml/preprocessing/data_audit.py pipelines/scripts/run_explanations.py data/reports/audit_report.json data/raw/.gitkeep data/interim/.gitkeep data/processed/.gitkeep data/external/.gitkeep
git add -u requirements-phase1.txt
git diff --cached --stat
git commit -m "chore: improve repository hygiene, path portability, and DVC config"

# 2. Commit 2 (backend MLflow/CORS + backup/restore)
git add backend/app/main.py backend/app/ml/model_loader.py scripts/backup/backup.py scripts/backup/restore.py
git diff --cached --stat
git commit -m "feat: add container-portable MLflow loader, CORS config, and backup tooling"

# 3. Commit 3 (Docker Compose & Dockerfile API [+ legacy si validé])
git add .dockerignore docker-compose.yml infrastructure/docker/Dockerfile.api infrastructure/LEGACY_COMPONENTS.md
git diff --cached --stat
git commit -m "feat: add Docker backend image and Docker Compose orchestration"

# 4. Commit 4 (Frontend Web React/Vite — sans frontend/application-expo)
git add frontend/web
git diff --cached --stat
git commit -m "feat: add React Vite web dashboard and Nginx reverse proxy"

# 5. Commit 5 (Kubernetes Kind & Kustomize [+ legacy si validé])
git add infrastructure/kubernetes/namespace.yml infrastructure/kubernetes/kustomization.yaml infrastructure/kubernetes/kind-config.yaml infrastructure/kubernetes/configmap.yml infrastructure/kubernetes/secrets.example.yaml infrastructure/kubernetes/persistent-volume.yaml infrastructure/kubernetes/persistent-volume-claim.yaml infrastructure/kubernetes/api-deployment.yml infrastructure/kubernetes/api-service.yml infrastructure/kubernetes/frontend-deployment.yml infrastructure/kubernetes/frontend-service.yml infrastructure/kubernetes/deploy_kind.ps1
git diff --cached --stat
git commit -m "feat: add Kubernetes Kind manifests and deployment script"

# 6. Commit 6 (Tests & CI)
git add pytest.ini backend/tests/test_backup_restore.py backend/tests/test_model_cards.py .github/workflows/ci.yml
git diff --cached --stat
git commit -m "test: add backup/model-card tests and frontend CI workflow"

# 7. Commit 7 (Documentation & guides nettoyés)
git add README.md docs/BACKUP_RESTORE.md docs/DOCKER_BACKEND.md docs/DOCKER_COMPOSE.md docs/KUBERNETES_DEPLOYMENT.md
git diff --cached --stat
git commit -m "docs: update README and deployment/backup documentation"

# 8. (Optionnel selon décision) Rapports d'audit Phases 5.5–5.8 + squelettes legacy
# git add PHASE_5_8_FINALIZATION_PLAN.md docs/PHASE_5_* infrastructure/docker/Dockerfile.mlflow infrastructure/docker/Dockerfile.prefect infrastructure/kubernetes/mlflow-*.yml infrastructure/kubernetes/prefect-*.yml

# 9. Lier GitHub et pousser (après communication de l'URL réelle)
git remote add origin <URL_DEPOT_GITHUB>
git remote -v
git push -u origin master
```

---

## 5. Décisions attendues avant exécution

1. **Autorisation explicite de lancer les commits `1 → 7`** (et confirmation pour inclure ou non le **Commit 8** — rapports `PHASE_5_*` — ainsi que les `6` squelettes legacy annotés `# LEGACY`).
2. **URL réelle du dépôt GitHub** (créé vide) et choix de visibilité (**Public** recommandé pour portfolio / jury ou **Privé**).

**Verdict Lot C (Préparation) : VALIDÉ — EN ATTENTE D’AUTORISATION ET DE L’URL GITHUB**

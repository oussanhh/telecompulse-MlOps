# PHASE 5.7 — LOT 1 : AUDIT GIT ET PRÉPARATION DES COMMITS

**Date :** 2026-12-08  
**Branche :** `master` (audit en lecture seule — aucun commit, aucun push, aucune branche créée, aucune suppression)

---

## 1. Résumé exécutif

- **Objectif :** Auditer l’état Git complet et la sécurité avant publication de **TelecomPulse Morocco**, classer l’ensemble des fichiers du dépôt, vérifier la configuration du remote Git et préparer une séquence logique de commits sans effectuer aucune mutation Git.
- **État constaté :**
  - Branche locale active : `master` (`5` commits historiques de `10cb60b` à `529f011`).
  - Remote Git : **aucun remote configuré** (`git remote -v` vide).
  - Zone de staging : **0 fichier stagé** (`git diff --cached --stat` vide).
  - Changements suivis non stagés : **9 éléments** (`8` fichiers modifiés, `1` fichier supprimé : `requirements-phase1.txt` ; `84 insertions(+), 38 deletions(-)` ; `git diff --check` = `0` erreur).
  - Fichiers non suivis (`--untracked-files=all`, avant ajout du présent rapport) : **76 fichiers** (`50` fichiers Phase 5/5.6, `20` fichiers pré-Phase 5 — `4` `.gitkeep`, `1` `audit_report.json`, `1` `namespace.yml`, `14` `frontend/application-expo/` — et `6` squelettes legacy Docker/K8s annotés en Phase 5.6-3).
  - Sécurité : **0 secret réel exposé** dans les fichiers suivis ou candidats à publication ; `.env`, `secrets.yaml`, `mlruns/`, `mlartifacts/`, `backups/`, `*.xlsx`, `*.csv`, `venv/`, `node_modules/` et `.kind-config.generated.yaml` sont correctement exclus par `.gitignore`.
- **Verdict :** **VALIDÉ AVEC RÉSERVES** — L’arbre de travail est propre sur le plan des secrets et prêt à être structuré en commits logiques, sous réserve de décisions manuelles sur 5 éléments/ensembles en Catégorie D (notamment la suppression d’un chemin machine Windows dans `data/reports/audit_report.json` et dans certains guides/rapports `docs/`, ainsi que le sort de `frontend/application-expo/` et des squelettes legacy) et de la configuration ultérieure d’un remote Git/DVC avant publication.

---

## 2. État Git initial

Commandes exécutées en lecture seule au début du Lot 5.7 :

| Commande | Résultat observé |
|---|---|
| `git branch --show-current` | `master` |
| `git remote -v` | *(vide — aucun remote configuré)* |
| `git log -5 --oneline` | `529f011` → `44bf029` → `0e9a177` → `304c5ea` → `10cb60b` |
| `git diff --cached --stat` | *(vide — aucun fichier stagé)* |
| `git diff --check` | Code de sortie `0` (aucun marqueur de conflit ni erreur d’espacement) |
| `git diff --stat` | `9 files changed, 84 insertions(+), 38 deletions(-)` (`8` `M`, `1` `D`) |
| `git status --short --untracked-files=all` | `9` changements suivis + `76` fichiers non suivis (`??`) |
| `git status --ignored --short` | Répertoires/artefacts ignorés (`!!`) : `.dvc/cache/`, `.dvc/tmp/`, `.env`, `.pytest_cache/`, `__pycache__/`, `backups/`, `data/interim/*.csv`, `data/processed/*.csv`, `data/raw/*.xlsx`, `frontend/web/dist/`, `frontend/web/node_modules/`, `infrastructure/kubernetes/.kind-config.generated.yaml`, `mlruns/`, `venv/` |

Derniers commits observés sur `master` :

- `529f011` `Phase 4 — verification checks (all 6 items):`
- `44bf029` `Phase 4: FastAPI backend fully connected to ML stack`
- `0e9a177` `Phase 3: Prefect orchestration, SHAP/LIME explainability, Model Cards, CI`
- `304c5ea` `Phase 2: data pipeline, ML training, MLflow tracking, 77 tests passing`
- `10cb60b` `Phase 1: project structure, data audit module, and audit report`

---

## 3. Inventaire des fichiers modifiés, supprimés et non suivis

### 3.1 Fichiers suivis modifiés (`8`) et supprimés (`1`)

| Statut | Fichier | Diff (`git diff --stat`) | Origine / Phase |
|---|---|---|---|
| `M` | `.env.example` | `+6 / -5` | Phase 5.1 / 5.6 (suppression de chemins absolus, alignement Docker/API) |
| `M` | `.github/workflows/ci.yml` | `+28 / -7` | Phase 5.6-4 (CI backend `-rs` + nouveau job `frontend-tests`) |
| `M` | `.gitignore` | `+7 / -0` | Phase 5.3 / 5.4 / 5.6-1 (`backups/`, `secrets.yaml`, `.kind-config.generated.yaml`) |
| `M` | `backend/app/main.py` | `+1 / -1` | Phase 5.2 (CORS pour `http://localhost:3000`) |
| `M` | `backend/app/ml/model_loader.py` | `+26 / -1` | Phase 5.1 / 5.4 (résolution portable du registre/artefacts MLflow en conteneur) |
| `M` | `ml/preprocessing/data_audit.py` | `+3 / -2` | Phase 5.6-1 (chemins relatifs au dépôt au lieu de chemins absolus Windows) |
| `M` | `pipelines/scripts/run_explanations.py` | `+4 / -3` | Phase 5.6-1 (racine projet dynamique au lieu d’un chemin Windows codé en dur) |
| `M` | `pytest.ini` | `+1 / -1` | Phase 5.6-4 (`testpaths = backend/tests`) |
| `D` | `requirements-phase1.txt` | `-15` | Phase 5.6-3 (nettoyage legacy — obsolète et remplacé par `requirements.txt`) |

### 3.2 Fichiers non suivis (`76` fichiers) par origine

1. **Pré-Phase 5 (Phases 1–4, jamais ajoutés dans les commits historiques)** :
   - `data/external/.gitkeep`, `data/interim/.gitkeep`, `data/processed/.gitkeep`, `data/raw/.gitkeep` (`4` fichiers — marqueurs d’arborescence Phase 1)
   - `data/reports/audit_report.json` (`1` fichier — rapport d’audit généré en Phase 1 le `2026-12-08T09:41:38`)
   - `frontend/application-expo/` (`14` fichiers : `App.js`, `package.json`, `src/context/AppContext.js`, `src/navigation/RootNavigator.js`, `src/services/api.js`, `src/screens/{DashboardScreen,DataExplorerScreen,LoginScreen,MLOpsCenterScreen,MarketAnalysisScreen,ModelRegistryScreen,PipelinesScreen,PredictionsScreen,SettingsScreen}.js` — squelette mobile pré-Phase 5)
   - `infrastructure/kubernetes/namespace.yml` (`1` fichier — créé avant la Phase 5, désormais référencé par `kustomization.yaml`)
   - Squelettes legacy Docker/K8s annotés `# LEGACY` en Phase 5.6-3 (`6` fichiers) : `infrastructure/docker/Dockerfile.mlflow`, `infrastructure/docker/Dockerfile.prefect`, `infrastructure/kubernetes/{mlflow-deployment.yml,mlflow-service.yml,prefect-deployment.yml,prefect-service.yml}`

2. **Phase 5 & Phase 5.6 (`50` fichiers)** :
   - Racine & orchestration Docker (`2` fichiers) : `.dockerignore`, `docker-compose.yml`
   - Documentation racine & guides (`11` fichiers) : `README.md`, `docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md`, `docs/KUBERNETES_DEPLOYMENT.md`, `docs/PHASE_5_5_FINAL_AUDIT.md`, `docs/PHASE_5_6_LOT1_REPORT.md`, `docs/PHASE_5_6_LOT2_REPORT.md`, `docs/PHASE_5_6_LOT3_REPORT.md`, `docs/PHASE_5_6_LOT4_REPORT.md`, `docs/PHASE_5_6_LOT5_REPORT.md` *(le présent document `docs/PHASE_5_7_LOT1_REPORT.md` s’ajoute ensuite à cet ensemble)*
   - Tests backend Phase 5.6 (`2` fichiers) : `backend/tests/test_backup_restore.py`, `backend/tests/test_model_cards.py`
   - Frontend React/Vite (`20` fichiers) : `frontend/web/{.dockerignore,Dockerfile,index.html,nginx.conf,package-lock.json,package.json,vite.config.js,src/App.jsx,src/main.jsx,src/services/api.js,src/styles/app.css,src/components/Layout.jsx,src/components/SeriesChart.jsx,src/pages/DashboardPage.jsx,src/pages/ForecastPage.jsx,src/pages/IndicatorsPage.jsx,src/pages/ModelsPage.jsx,src/pages/QosPage.jsx,src/test/App.test.jsx,src/test/setup.js}`
   - Infrastructure active Phase 5 (`13` fichiers) : `infrastructure/LEGACY_COMPONENTS.md`, `infrastructure/docker/Dockerfile.api`, `infrastructure/kubernetes/{api-deployment.yml,api-service.yml,configmap.yml,deploy_kind.ps1,frontend-deployment.yaml,frontend-service.yaml,kind-config.yaml,kustomization.yaml,persistent-volume-claim.yaml,persistent-volume.yaml,secrets.example.yaml}`
   - Sauvegarde & restauration Phase 5.3 (`2` fichiers) : `scripts/backup/backup.py`, `scripts/backup/restore.py`

*(Vérification des totaux : `4 + 1 + 14 + 1 + 6 + 2 + 11 + 2 + 20 + 13 + 2 = 76` fichiers non suivis avant création du présent rapport.)*

---

## 4. Classification complète en 4 catégories (A / B / C / D)

### Catégorie A — À publier sur Git (code source, infrastructure active, tests, CI, doc technique)

- **Modifications / suppressions suivies (`9`) :**
  - `.env.example`, `.gitignore`, `.github/workflows/ci.yml`, `backend/app/main.py`, `backend/app/ml/model_loader.py`, `ml/preprocessing/data_audit.py`, `pipelines/scripts/run_explanations.py`, `pytest.ini`, suppression `D requirements-phase1.txt`.
- **Nouveaux fichiers prêts pour publication (`46` sans équivoque avant décision Catégorie D) :**
  - Marqueurs d’arborescence (`4`) : `data/{external,interim,processed,raw}/.gitkeep`
  - Docker & Compose (`4`) : `.dockerignore`, `docker-compose.yml`, `infrastructure/docker/Dockerfile.api`, `infrastructure/LEGACY_COMPONENTS.md`
  - Kubernetes / Kind actif (`12`) : `infrastructure/kubernetes/{namespace.yml,kustomization.yaml,kind-config.yaml,configmap.yml,secrets.example.yaml,persistent-volume.yaml,persistent-volume-claim.yaml,api-deployment.yml,api-service.yml,frontend-deployment.yaml,frontend-service.yaml,deploy_kind.ps1}`
  - Frontend Web React/Vite (`20`) : tout le répertoire `frontend/web/` (code source, `Dockerfile`, `nginx.conf`, `.dockerignore`, `package.json`, `package-lock.json`, `vite.config.js`, `src/test/`)
  - Sauvegarde & tests (`4`) : `scripts/backup/{backup.py,restore.py}`, `backend/tests/{test_backup_restore.py,test_model_cards.py}`
  - Documentation principale & déploiement (`2`) : `README.md`, `docs/KUBERNETES_DEPLOYMENT.md` *(sans chemin personnel détecté)*
  - *(Voir Catégorie D pour `docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md` et les rapports `docs/PHASE_5_*` qui contiennent une référence littérale au chemin du poste local.)*

### Catégorie B — À versionner via DVC / pointeurs DVC déjà suivis

Les données volumineuses/binaires brutes ne doivent **pas** être ajoutées directement à Git. Le dépôt suit déjà :
- `.dvc/.gitignore` et `.dvc/config` (suivis dans Git)
- Les `9` pointeurs `.dvc` déjà suivis dans Git :
  - `data/raw/arpm_facture.xlsx.dvc`
  - `data/raw/indicateurs_qos.xlsx.dvc`
  - `data/raw/parc_internet.xlsx.dvc`
  - `data/raw/parc_mobile.xlsx.dvc`
  - `data/raw/plaintes.xlsx.dvc`
  - `data/raw/portabilite_mobile.xlsx.dvc`
  - `data/raw/telephonie_fixe.xlsx.dvc`
  - `data/raw/trafic_voix_sms.xlsx.dvc`
  - `data/raw/usage_moyen.xlsx.dvc`

### Catégorie C — À exclure de Git (ignorés via `.gitignore`, ne jamais forcer)

- **Environnement & secrets :** `.env`, `infrastructure/kubernetes/secrets.yaml`, `venv/`
- **Données & MLflow locaux :** `data/raw/*.xlsx` (`9` fichiers), `data/interim/*.csv` (`9` fichiers), `data/processed/*.csv` (`36` fichiers), `mlruns/` (dont `mlflow.db`), `mlartifacts/` (s’il est créé), `.dvc/cache/`, `.dvc/tmp/`
- **Sauvegardes & fichiers générés :** `backups/`, `infrastructure/kubernetes/.kind-config.generated.yaml`
- **Build & caches :** `frontend/web/node_modules/`, `frontend/web/dist/`, `.pytest_cache/`, `**/__pycache__/`

### Catégorie D — À examiner manuellement avant `git add`

| Élément | Nombre | Raison de l’examen requis |
|---|---:|---|
| `data/reports/audit_report.json` | 1 | Requis à l’exécution par `GET /api/v1/datasets`, mais généré en Phase 1 avant le correctif de portabilité : contient en ligne 4 `"raw_data_dir": "C:\\Users\\User\\Desktop\\telecom\\data\\raw"`. |
| `docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md` | 3 | Contiennent un exemple de commande indiquant le chemin local du poste Windows (`c:\Users\User\Desktop\telecom` aux lignes 23, 20 et 25 respectivement). |
| `docs/PHASE_5_5_FINAL_AUDIT.md`, `docs/PHASE_5_6_LOT1_REPORT.md` à `LOT5_REPORT.md`, `docs/PHASE_5_7_LOT1_REPORT.md` | 7 | Rapports d’audit internes (`6` préexistants + le présent rapport) contenant des liens/tableaux avec chemins locaux du poste de travail ; décider si on les publie tels quels, si on anonymise les chemins ou si on les conserve hors Git public. |
| `frontend/application-expo/` | 14 | Squelette mobile React Native/Expo pré-Phase 5 incomplet (`App.js` sans `AppProvider`, écran `ExplainableAIScreen` absent, encodage UTF-8 altéré dans `SettingsScreen.js`, aucun `package-lock.json`). |
| Squelettes legacy (`Dockerfile.{mlflow,prefect}`, `mlflow-{deployment,service}.yml`, `prefect-{deployment,service}.yml`) | 6 | Exclus de `docker-compose.yml` et `kustomization.yaml` mais documentés dans `infrastructure/LEGACY_COMPONENTS.md`. Décider s’ils restent versionnés comme squelettes legacy documentés ou s’ils sont retirés dans un lot dédié. |

---

## 5. Résultats de l’audit de sécurité avant publication

Contrôles réalisés sur l’ensemble des fichiers non ignorés du dépôt (aucune valeur de `.env` affichée) :

| Vérification | Périmètre | Résultat |
|---|---|---|
| Présence de `.env` dans Git (`git ls-files`) | Index Git | **0 fichier `.env`** suivi (`!! .env` ignoré par `.gitignore`) |
| Présence de `secrets.yaml` dans Git (`git ls-files`) | `infrastructure/kubernetes/secrets*` | **0 fichier `secrets.yaml`** suivi ; seul modèle non sensible `secrets.example.yaml` (`TELECOMPULSE_DEPLOYMENT_MODE: "kind-local"`) |
| Contenu de `.env.example` | Racine | Paramètres applicatifs non sensibles uniquement (`APP_*`, `MLFLOW_*`, `DATA_*`, `API_V1_PREFIX`, `CORS_ORIGINS`, `PREFECT_API_URL`) |
| Recherche de secrets (`password`, `secret`, `api_key`, `bearer`) | Fichiers non ignorés | **0 secret réel** ; uniquement des identifiants factices synthétiques dans les tests isolés `backend/tests/test_backup_restore.py`, la liste d’exclusion `FORBIDDEN_SECRET_NAMES` dans `scripts/backup/backup.py` et la référence `secretRef: telecompulse-secrets` dans `api-deployment.yml` |
| Données brutes ANRT & artefacts MLflow | `git ls-files` | **0 fichier `.xlsx` / `.csv` / `mlflow.db` / `.db`** suivi ; `mlruns/` et `backups/` exclus par `.gitignore` et `.dockerignore` |
| Chemins machine personnels (`C:\Users` / `C:/Users`) | Code applicatif & manifests | **0 occurrence** dans `backend/`, `ml/`, `pipelines/`, `frontend/web/`, `scripts/`, `infrastructure/` (hors `.kind-config.generated.yaml` ignoré par Git) |
| Chemins machine personnels (`C:\Users` / `C:/Users`) | Données/rapports/docs non suivis | **Trouvé** dans `data/reports/audit_report.json` (ligne 4), dans `docs/{BACKUP_RESTORE,DOCKER_BACKEND,DOCKER_COMPOSE}.md` (1 ligne chacun) et dans les rapports `docs/PHASE_5_*_REPORT.md` |

---

## 6. État du remote Git

- Résultat de `git remote -v` : **vide (aucun remote configuré)**.
- Aucun suivi amont (`upstream`) n’existe actuellement ; il est donc impossible de vérifier l’avance/retard par rapport à un dépôt distant.
- **Actions requises ultérieurement lors de la phase de publication (après validation des commits) :**
  1. Créer ou identifier le dépôt Git distant cible (URL à fournir par le mainteneur).
  2. Associer le remote sans inventer d’URL dans les scripts :
     ```powershell
     git remote add origin <URL_DU_DEPOT_DISTANT>
     git remote -v
     ```
  3. Pousser la branche validée vers le remote :
     ```powershell
     git push -u origin master
     ```
  4. Vérifier ensuite le déclenchement et le passage des deux jobs (`.github/workflows/ci.yml` : `backend-tests` et `frontend-tests`) sur GitHub Actions.

---

## 7. Proposition détaillée de commits logiques

Séquence recommandée de **6 à 7 commits atomiques** (à exécuter uniquement après validation manuelle des éléments Catégorie D, en utilisant `git add <chemins_exacts>` — jamais `git add .`) :

1. **Commit 1 — Hygiène dépôt, portabilité & nettoyage legacy**
   - *Fichiers :* `.gitignore`, `.env.example`, `ml/preprocessing/data_audit.py`, `pipelines/scripts/run_explanations.py`, `data/{external,interim,processed,raw}/.gitkeep`, `requirements-phase1.txt` (suppression)
   - *Justification :* Prépare la structure propre, les règles d’exclusion (secrets, backups, manifests générés) et supprime les chemins absolus Windows du code Python avant tout autre ajout.
2. **Commit 2 — Backend MLflow portability & Backup/Restore**
   - *Fichiers :* `backend/app/main.py`, `backend/app/ml/model_loader.py`, `scripts/backup/backup.py`, `scripts/backup/restore.py`
   - *Justification :* Regroupe l’adaptation CORS/MLflow nécessaire à l’exécution conteneurisée et les outils de sauvegarde/restauration vérifiée.
3. **Commit 3 — Dockerisation backend & orchestration Docker Compose**
   - *Fichiers :* `.dockerignore`, `docker-compose.yml`, `infrastructure/docker/Dockerfile.api`, `infrastructure/LEGACY_COMPONENTS.md` *(+ décision Catégorie D sur `Dockerfile.{mlflow,prefect}`)*
   - *Justification :* Isole la couche conteneurs locaux reproductibles ; dépend du Commit 2 (`model_loader.py`, CORS).
4. **Commit 4 — Frontend Web React/Vite**
   - *Fichiers :* les `20` fichiers de `frontend/web/` (code source, `Dockerfile`, `nginx.conf`, `package-lock.json`, tests Vitest)
   - *Justification :* Isole l’application web complète et ses tests frontend ; indépendant de Kubernetes mais consommé par Docker Compose et Kind.
5. **Commit 5 — Déploiement Kubernetes / Kind & Kustomize**
   - *Fichiers :* les `12` fichiers actifs de `infrastructure/kubernetes/` (`namespace.yml`, `kustomization.yaml`, `kind-config.yaml`, `configmap.yml`, `secrets.example.yaml`, `persistent-volume*.yaml`, `api-*.yml`, `frontend-*.yaml`, `deploy_kind.ps1`) *(+ décision Catégorie D sur `mlflow-*.yml` / `prefect-*.yml`)*
   - *Justification :* Isole la configuration Kubernetes locale et ses scripts d’automatisation après les images Docker et le frontend.
6. **Commit 6 — Tests de non-régression & CI GitHub Actions**
   - *Fichiers :* `pytest.ini`, `backend/tests/test_backup_restore.py`, `backend/tests/test_model_cards.py`, `.github/workflows/ci.yml`
   - *Justification :* Ajoute les tests créés en Phase 5.6 et met à jour le pipeline CI après présence de `scripts/backup/` et `frontend/web/package-lock.json` ; garantit un run CI vert dès le premier push.
7. **Commit 7 — Documentation centrale & guides d’exploitation**
   - *Fichiers :* `README.md`, `docs/KUBERNETES_DEPLOYMENT.md`, et — après résolution des mentions de chemin local en Catégorie D — `docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md` *(+ décision sur `data/reports/audit_report.json` et les rapports `docs/PHASE_5_*.md`)*.
   - *Justification :* Finalise la documentation alignée sur l’ensemble des livrables précédents.

*(Optionnel — Commit séparé `wip` uniquement si validation explicite : `frontend/application-expo/` dans une branche dédiée ou un commit distinct, jamais mélangé avec le frontend web validé.)*

---

## 8. Fichiers nécessitant une décision manuelle (Catégorie D)

1. **`data/reports/audit_report.json` :**
   - *Constat :* Utilisé par l’API (`GET /api/v1/datasets`), mais contient `C:\Users\User\Desktop\telecom\data\raw` en ligne 4.
   - *Décision attendue :* Soit régénérer `audit_report.json` via `python -m ml.preprocessing.data_audit` (ou remplacer la valeur par `"data/raw"`) avant de le commiter dans le Commit 1/2, soit confirmer qu’il peut être inclus tel quel.
2. **`docs/BACKUP_RESTORE.md`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md` :**
   - *Constat :* Mentionnent `c:\Users\User\Desktop\telecom` dans un exemple de commande PowerShell (lignes 23, 20, 25).
   - *Décision attendue :* Remplacer cet exemple générique (ex. `<chemin-du-depot>`) avant publication, ou conserver tel quel.
3. **Rapports d’audit (`docs/PHASE_5_5_FINAL_AUDIT.md`, `docs/PHASE_5_6_LOT1..5_REPORT.md`, `docs/PHASE_5_7_LOT1_REPORT.md`) :**
   - *Constat :* Contiennent des traces de chemins locaux dans certains liens/tableaux.
   - *Décision attendue :* Commiter dans le dépôt comme journal de traçabilité (avec ou sans anonymisation des chemins), ou exclure du dépôt public.
4. **`frontend/application-expo/` (`14` fichiers) :**
   - *Constat :* Squelette mobile pré-Phase 5 incomplet, non couvert par la CI et contenant un encodage altéré dans `SettingsScreen.js`.
   - *Décision attendue :* Laisser hors de `master` (ou dans une branche dédiée future Phase 6), plutôt que de le publier dans les commits Phase 5.
5. **Squelettes legacy Docker/K8s (`6` fichiers) :**
   - *Constat :* Annotés `# LEGACY` et documentés dans `infrastructure/LEGACY_COMPONENTS.md`, non utilisés par Compose/Kustomize.
   - *Décision attendue :* Commiter pour cohérence avec `LEGACY_COMPONENTS.md` ou archiver/supprimer explicitement.

---

## 9. Risques avant publication

1. **Absence de remote Git et de remote DVC :** Après un `git clone` sur une machine tierce, `dvc pull` ne fonctionnera pas tant qu’aucun remote DVC (S3, GCS, Azure, SSH, GDrive ou stockage partagé) n’est configuré dans `.dvc/config`, et le CI distant n’a pas encore été exécuté sur GitHub Actions.
2. **Fuite mineure de chemin personnel (`C:\Users\User\...`) :** Bien qu’aucun secret ni donnée brute ne fuite, `data/reports/audit_report.json` (ligne 4), `docs/{BACKUP_RESTORE,DOCKER_BACKEND,DOCKER_COMPOSE}.md` et les rapports `docs/PHASE_5_*` contiennent encore le chemin utilisateur Windows.
3. **Risque d’inclusion accidentelle de `frontend/application-expo/` :** Un `git add .` ou `git add frontend/` publierait un squelette mobile non fonctionnel en même temps que le frontend web validé.
4. **Absence de tests d’intégration E2E CI contre un vrai registre MLflow peuplé :** Le CI utilise les tests unitaires/mockés frontend et backend (les données réelles/artefacts `.xlsx` et `mlruns/` n’étant pas poussés sur Git), la validation complète avec modèles réels repose encore sur Docker Compose / Kind locaux ou un futur remote DVC.

---

## 10. État Git final

À vérifier immédiatement après création de ce rapport (`docs/PHASE_5_7_LOT1_REPORT.md`) :
- Branche : `master` (inchangée, `0` commit créé, `0` push, `0` fichier stagé).
- Modifications suivies : strictement identiques à l’état initial (`8` `M`, `1` `D`).
- Fichiers non suivis : `76` fichiers initiaux + `1` nouveau rapport (`docs/PHASE_5_7_LOT1_REPORT.md`) = **`77` fichiers non suivis**.
- Déploiements locaux Docker Compose, cluster Kind, modèles MLflow, données ANRT et `.env` : strictement intacts.

---

## 11. Verdict

**VALIDÉ AVEC RÉSERVES**

L’audit Git et sécurité du Lot 5.7-1 est complet et confirme qu’**aucun secret, aucune donnée brute ANRT ni aucun artefact MLflow binaire n’est exposé** dans les fichiers candidats au suivi Git. La séquence de `7` commits proposée permet une publication propre et lisible.

Les réserves avant passage au lot de commit effectif portent uniquement sur :
1. La décision manuelle concernant les **5 ensembles de Catégorie D** (en priorité le nettoyage de la ligne 4 de `data/reports/audit_report.json`, le sort de `frontend/application-expo/`, des `6` squelettes legacy et des mentions de chemin personnel dans `docs/`).
2. La configuration du **remote Git** (et idéalement d’un **remote DVC**) avant le premier `git push`.

**Prochaine action attendue :** Validation utilisateur de la classification Catégorie D et du plan de commits avant toute commande `git add` / `git commit`.

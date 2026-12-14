# PHASE 5.5 — AUDIT FINAL ET CONSOLIDATION DE TELECOMPULSE MOROCCO

**Date de l’audit :** 2026-12-08  
**Portée :** Audit technique global (Git, sécurité, données/DVC, ML/MLOps, API, Frontend, Docker Compose, Kubernetes Kind, Backup/Restore, documentation, tests, reproductibilité et dette technique).  
**Mode :** Audit en lecture seule — aucune modification destructive, aucun réentraînement, aucune reconstruction d’image ni suppression de volume.

---

## 1. Résumé exécutif

La plateforme **TelecomPulse Morocco** est techniquement opérationnelle et cohérente de bout en bout sur les deux modes de déploiement validés :
- **Docker Compose** (`http://localhost:3000`) : frontend Nginx/React-Vite + backend FastAPI non-root (`telecompulse-api`), `11` modèles MLflow et `9` datasets ANRT actifs, persistance via bind mounts.
- **Kubernetes Kind** (`http://localhost:30080`) : cluster `telecompulse-cluster`, `2` pods `Ready`, `3` PVs/PVCs `Retain` liés, mêmes prévisions exactes que Compose (`45819.75829110593` sur `parc_internet h1`).
- **Sauvegarde / Restauration** : archive transactionnelle SQLite vérifiée (`tp-backup-20261208-185109-115691.tar.gz`) avec reproduction à l’identique des `11` modèles (`max_diff = 0.0`).
- **Tests** : `135/135` tests backend (`pytest`) et `2/2` tests frontend (`vitest`) passent sans régression.

Toutefois, l’audit identifie **plusieurs points bloquant une reproductibilité immédiate sur une nouvelle machine** et une **dette de consolidation Git/documentation** avant livraison finale : absence de `README.md` à la racine, travail Phase 5 non commité, absence de remote DVC, chemins absolus Windows codés en dur dans `kind-config.yaml` et deux scripts ML/pipeline (`data_audit.py`, `run_explanations.py`), présence de fichiers obsolètes hérités des Phases 1–4, et absence de tests automatisés pour `backup/restore` et les `Model Cards`.

**Verdict global de l’audit : PRÊT AVEC RÉSERVES** *(aucun problème Critique bloquant le fonctionnement actuel, mais 6 problèmes Élevés de reproductibilité/documentation/Git à consolider).*

---

## 2. État Git et structure du dépôt (Lot 1)

### Constats observés
- **Branche active :** `master` (unique branche locale, `5` commits de `10cb60b` Phase 1 à `529f011` Phase 4).
- **Modifications et fichiers non suivis :**
  - Modifiés non indexés (`M`) : `.env.example`, `.gitignore`, `backend/app/ml/model_loader.py`.
  - Non suivis (`??`) : `.dockerignore`, `docker-compose.yml`, `frontend/`, `infrastructure/`, `scripts/`, `docs/DOCKER_BACKEND.md`, `docs/DOCKER_COMPOSE.md`, `docs/BACKUP_RESTORE.md`, `docs/KUBERNETES_DEPLOYMENT.md`, `data/external/`, `data/interim/`, `data/processed/`, `data/raw/.gitkeep`, `data/reports/audit_report.json`.
- **Données brutes & DVC :**
  - Les `9` fichiers `.xlsx` dans `data/raw/` sont correctement ignorés par `.gitignore` et suivis via `9` pointeurs `.dvc` (`data/raw/*.xlsx.dvc`).
  - `dvc status` retourne `Data and pipelines are up to date.` (exécuté hors sandbox).
  - `dvc remote list` est **vide** (aucun remote DVC configuré).
- **Fichiers obsolètes / dupliqués :**
  - `backend/mlruns/` : ancien dossier MLflow vide résiduel à côté de `mlruns/` à la racine.
  - `requirements-phase1.txt` : fichier de dépendances de Phase 1 supplanté par `requirements.txt`.
  - `infrastructure/docker/Dockerfile.mlflow`, `infrastructure/docker/Dockerfile.prefect`, `infrastructure/kubernetes/mlflow-*.yml`, `infrastructure/kubernetes/prefect-*.yml` : squelettes legacy non utilisés par `docker-compose.yml` ni `infrastructure/kubernetes/kustomization.yaml` (référençant des images inexistantes et `emptyDir: {}`).
  - `frontend/application-expo/` : squelette mobile Phase 1 incomplet (non fonctionnel en l’état, conservé intact hors périmètre Phase 5).
  - `README.md` absent à la racine du dépôt.

### Constats détaillés (Lot 1)

| Fichier concerné | Problème observé | Niveau de priorité | Risque concret | Correction recommandée |
|---|---|---|---|---|
| Dépôt Git (`master`) | Tout le travail Phase 5 (`docker-compose.yml`, `frontend/web/`, `infrastructure/`, `scripts/backup/`, `docs/*.md`, `model_loader.py`) et `.gitkeep` / `audit_report.json` ne sont pas encore commités. | **Élevé** | Perte locale ou impossibilité de reproduire la Phase 5 après `git clone`. | Valider et commiter proprement les fichiers Phase 5 consolidés sur `master`. |
| `.dvc/config` | Aucun remote DVC configuré (`dvc remote list` vide). | **Élevé** | Un clone sur une nouvelle machine ne peut pas exécuter `dvc pull` pour récupérer `data/raw/*.xlsx` ; la CI saute les tests parser/pipeline/API. | Configurer un remote DVC (local partagé, S3, GCS ou GDrive) ou documenter explicitement le téléchargement ANRT initial. |
| `backend/mlruns/` | Répertoire vide obsolète imbriqué dans `backend/`. | **Faible** | Confusion sur l’emplacement réel du store MLflow (`./mlruns`). | Supprimer `backend/mlruns/` après validation. |
| `requirements-phase1.txt` | Fichier de dépendances redondant avec `requirements.txt`. | **Faible** | Risque qu’un nouvel utilisateur installe des dépendances partielles. | Supprimer ou archiver `requirements-phase1.txt` avec mention dans le README. |
| `infrastructure/docker/Dockerfile.{mlflow,prefect}`, `infrastructure/kubernetes/{mlflow,prefect}-*.yml` | Manifestes et Dockerfiles legacy non alignés sur les lots 5.1–5.4 (`emptyDir: {}`, images `telecompulse/*` non construites). | **Moyen** | Confusion si un opérateur lance `kubectl apply -f` au lieu de `kubectl apply -k`. | Déplacer dans `infrastructure/legacy/` ou documenter clairement l’usage exclusif de `kustomization.yaml`. |

---

## 3. Résultats de l’audit de sécurité (Lot 2)

### Vérifications effectuées
- **Historique Git :** `git log --all --full-history --stat -- "*.env" ".env*" "secrets.yaml"` confirme qu’aucun `.env` ni `secrets.yaml` n’a jamais été commité (seul `.env.example` est versionné).
- **Images & conteneurs actifs :**
  - `/app/.env` absent dans `telecompulse-api` (Compose et Kind).
  - `/usr/share/nginx/html/.env` et `/etc/nginx/.env` absents dans `telecompulse-frontend`.
  - Backend exécuté en utilisateur non-root `uid=1000(appuser) gid=1000(appuser)` dans Docker Compose et via `securityContext` (`runAsNonRoot: true`, `runAsUser: 1000`) dans Kubernetes.
- **Archives de sauvegarde (`backups/`) :** `.env` exclu et vérifié (`secrets_excluded: true`), `backups/` ignoré dans `.gitignore` et `.dockerignore`.
- **Secrets Kubernetes :** `infrastructure/kubernetes/secrets.example.yaml` ne contient qu’un placeholder non sensible (`TELECOMPULSE_DEPLOYMENT_MODE: kind-local`) ; `infrastructure/kubernetes/secrets.yaml` est ignoré dans `.gitignore`.
- **Clés API / mots de passe codés en dur :** aucune clé API, aucun mot de passe ni jeton détecté dans le code applicatif.

### Constats détaillés (Lot 2)

| Fichier concerné | Problème observé | Niveau de priorité | Risque concret | Correction recommandée |
|---|---|---|---|---|
| `infrastructure/kubernetes/kustomization.yaml` & `secrets.example.yaml` | `kustomization.yaml` applique directement `secrets.example.yaml` en créant le Secret `telecompulse-secrets`. | **Moyen** | En cas d’ajout de vraies clés plus tard, risque de confusion entre modèle exemple et vrai Secret. | Documenter un overlay ou renommer le flux vers `secrets.yaml` généré localement (gardé hors Git) tout en conservant `secretRef.optional: true`. |
| `frontend/web/Dockerfile` & `infrastructure/kubernetes/frontend-deployment.yaml` | Le conteneur Nginx (`nginx:1.27-alpine`) écoute sur le port `80` avec le processus maître en `root` (workers en `nginx`). | **Faible** | Surface privilégiée légèrement plus large côté reverse proxy statique. | Optionnel : passer à `nginxinc/nginx-unprivileged:1.27-alpine` (port `8080`, non-root). |
| `docker-compose.yml` | Le port backend `8000:8000` est publié sur l’hôte en plus du reverse proxy frontend `3000:80`. | **Faible** | Exposition directe de l’API sur l’hôte (pratique pour le debug local, moins stricte que Kubernetes `ClusterIP`). | Acceptable en local ; documenter la restriction à `127.0.0.1:8000:8000` ou le retrait du mapping en production. |
| `frontend/application-expo/src/services/api.js` & `SettingsScreen.js` | URL `http://localhost:8000` codée en dur en valeur par défaut dans l’ancien squelette Expo. | **Faible** | Hors périmètre Web Phase 5 (à traiter en Phase 6 Expo). | Reporter dans le backlog Phase 6. |

---

## 4. Comparaison Docker Compose / Kubernetes (Lot 3)

### Tableau comparatif

| Critère | Docker Compose (`docker-compose.yml`) | Kubernetes Kind (`infrastructure/kubernetes/`) | Parité |
|---|---|---|---|
| **Image Backend** | `telecompulse-api:latest` (`Dockerfile.api`) | `telecompulse-api:latest` (`imagePullPolicy: IfNotPresent`) | Identique |
| **Image Frontend** | `telecompulse-frontend:latest` (`frontend/web/Dockerfile`) | `telecompulse-frontend:latest` (`imagePullPolicy: IfNotPresent`) | Identique |
| **Accès navigateur** | `http://localhost:3000` (`3000:80`) | `http://localhost:30080` (`NodePort 30080:80`) | Ports distincts (cohabitation volontaire) |
| **Service API interne** | `api:8000` (pont Docker `telecompulse-net`) | `api:8000` (`ClusterIP` dans namespace `telecompulse`) | Identique (proxy Nginx sans modification) |
| **Exposition API hôte** | `8000:8000` publié sur l’hôte | `ClusterIP` uniquement (interne) | Différence mineure |
| **Variables `APP_ENV`** | `development` (via `.env`) | `production` (via `configmap.yml`) | Différence mineure |
| **CORS (`CORS_ORIGINS`)** | `localhost:3000, 127.0.0.1:3000, localhost:5173, 19000, 19001` | `localhost:30080, 127.0.0.1:30080, localhost:3000` | Adapté par environnement (same-origin via Nginx) |
| **MLflow URI & Artefacts** | `sqlite:///mlruns/mlflow.db`, `./mlartifacts` | `sqlite:///mlruns/mlflow.db`, `./mlartifacts` | Identique |
| **Stockage persistant** | Bind mounts `./mlruns`, `./mlartifacts`, `./data` (`rw`) | `extraMounts` Kind -> `3 PV` (`Retain`) -> `3 PVC` (`RWO`) | Identique (mêmes répertoires hôte) |
| **Utilisateur Backend** | `appuser` (`uid=1000`, `gid=1000`) | `securityContext` `runAsUser: 1000`, `fsGroup: 1000` | Identique |
| **Healthchecks / Probes** | `healthcheck` Docker (`/health`, `start_period: 25s` ; `/nginx-health`) | `startupProbe` + `readinessProbe` + `livenessProbe` (`/health` ; `/nginx-health`) | K8s plus complet (`startupProbe`) |
| **Quotas CPU/RAM** | Aucune limite configurée | Requests/Limits (`250m/512Mi` → `1000m/1536Mi` API ; `50m/64Mi` → `250m/256Mi` Web) | Présent uniquement dans K8s |
| **Réponses API observées** | `11` modèles, `9` datasets, `parc_internet h1 = 45819.75829110593` | `11` modèles, `9` datasets, `parc_internet h1 = 45819.75829110593` | **100 % identique** |

### Constats détaillés (Lot 3)

| Fichier concerné | Problème observé | Niveau de priorité | Risque concret | Correction recommandée |
|---|---|---|---|---|
| `docker-compose.yml` vs `configmap.yml` | `APP_ENV` vaut `development` dans `.env` (Compose) et `production` dans `configmap.yml` (Kind). | **Faible** | Différence mineure de configuration entre les deux modes (uniquement journalisée au démarrage, sans impact fonctionnel actuel). | Documenter cette différence ou aligner `APP_ENV` selon l’usage souhaité. |
| `docker-compose.yml` | Absence de limites mémoire (`mem_limit` / `deploy.resources`) sur le conteneur `api`. | **Faible** | Consommation mémoire non bornée en cas de pic sur l’hôte. | Ajouter des limites raisonnables alignées sur Kubernetes (`1536M` pour `api`). |

---

## 5. Audit documentaire (Lot 4)

### Documents examinés
- `docs/DOCKER_BACKEND.md` : commandes PowerShell exactes (`Dockerfile.api`, volumes, logs, healthcheck, arrêt).
- `docs/DOCKER_COMPOSE.md` : commandes `docker compose build/up/ps/logs/down` exactes, URLs `http://localhost:3000` cohérentes.
- `docs/BACKUP_RESTORE.md` : commandes `scripts/backup/backup.py` et `restore.py` exactes et testées.
- `docs/KUBERNETES_DEPLOYMENT.md` : commandes `kind`, `kubectl apply -k`, `deploy_kind.ps1`, URL `http://localhost:30080` exactes.
- `docs/MODEL_CARD_*.md` (`11` fichiers) et `data/reports/DATA_AUDIT.md` : générés depuis les données et métriques réelles.

### Constats détaillés (Lot 4)

| Fichier concerné | Problème observé | Niveau de priorité | Risque concret | Correction recommandée |
|---|---|---|---|---|
| `README.md` (racine du projet) | **Absent** : aucun `README.md` principal n’existe à la racine du dépôt. | **Élevé** | Un nouvel arrivant n’a aucun point d’entrée central expliquant le problème ANRT, l’architecture, les modèles, l’installation, les 2 modes de lancement (Compose/Kind), les tests, le backup/restore et les limites. | Créer un `README.md` complet à la racine couvrant les 12 rubriques requises avec liens vers `docs/`. |
| `docs/MODEL_CARD_parc_internet_h1.md` (l.35) | Affiche `test R² = -1.1` (valeur réelle issue de la série courte de test, cohérente avec `training_report.json`) sans note explicative courte en bas de tableau. | **Faible** | Peut surprendre un lecteur non averti sur des séries tendancielles à faible variance de test (`10` points). | Acceptable (donnée réelle fidèle) ; aucune modification des résultats ML. |

---

## 6. Audit des tests et de la qualité (Lot 5)

### Tests exécutés lors de cet audit (non destructifs)
1. **Backend — Tests unitaires, parsing, pipeline, baselines, métriques, explicabilité (`pytest`)** :
   - Commande : `venv\Scripts\python.exe -m pytest backend/tests/test_baselines.py backend/tests/test_metrics.py backend/tests/test_parser.py backend/tests/test_pipeline.py backend/tests/test_explainability.py -rs -q`
   - Résultat : **89/89 passés**, `0` ignoré (`923` warnings de dépréciation matplotlib/shap).
2. **Backend — Tests d’intégration API (`test_api.py`, hors sandbox pour le socket loopback `TestClient`)** :
   - Commande : `venv\Scripts\python.exe -m pytest backend/tests/test_api.py -rs -q`
   - Résultat : **46/46 passés**, `0` ignoré (`17` warnings Starlette/MLflow Pydantic).
   - **Total backend : 135/135 passés.**
3. **Frontend Web (`frontend/web/`)** :
   - `npm test` (Vitest) : **2/2 passés** (`App.test.jsx`, fetch mocké).
   - Build Vite (`npm run build`, vérifié en Lot 5.2) : succès (`dist/assets/index-*.js` `194.39 kB`).
   - Outils de lint / typage (`eslint`, `ruff`, `flake8`, `mypy`) : **aucun configuré** dans le dépôt.

### Constats détaillés (Lot 5)

| Fichier concerné | Problème observé | Niveau de priorité | Risque concret | Correction recommandée |
|---|---|---|---|---|
| `backend/tests/` | Aucun test automatisé dédié pour `scripts/backup/backup.py`, `scripts/backup/restore.py` ni pour les `Model Cards` (`ml/explainability/model_card.py`). | **Moyen** | Régression silencieuse possible sur les scripts de sauvegarde/restauration ou la génération des Model Cards. | Ajouter `backend/tests/test_backup_restore.py` (test isolé en `tmp_path`) et `test_model_cards.py`. |
| `frontend/web/src/test/App.test.jsx` | Seulement `2` tests unitaires (Dashboard + erreur QoS) ; `ForecastPage`, `IndicatorsPage` et `ModelsPage` ne sont pas couverts par Vitest, et l’inspection Chrome interactive E2E n’a pas pu tourner (Chrome remote debugging inactif). | **Moyen** | Régression UI possible sur les formulaires de prévision et graphiques SHAP/LIME lors d’évolutions futures. | Enrichir `App.test.jsx` pour couvrir `ForecastPage`, `IndicatorsPage` et `ModelsPage`. |
| `.github/workflows/ci.yml` | La CI n’exécute que `pytest` sur Windows (`test_parser`, `test_pipeline` et `test_api` y sont auto-skippés faute de remote DVC et de `mlflow.db`) et ne lance ni les tests Vitest ni le build frontend. | **Moyen** | Les régressions frontend ou de build Docker ne sont pas détectées automatiquement en CI. | Ajouter un job CI Node 20 (`npm ci && npm test && npm run build`) dans `.github/workflows/ci.yml`. |
| Dépôt global | Aucun linter (`ruff`, `eslint`) ni vérificateur de formatage configuré. | **Faible** | Hétérogénéité mineure de style/warnings Python (`SyntaxWarning` sur `\S` en ligne 5 de `backend/app/main.py`). | Ajouter une configuration minimale `ruff` / `eslint` et corriger le docstring de `main.py` (`\\S` ou raw docstring). |

---

## 7. Reproductibilité sur une nouvelle machine Windows (Lot 6)

### Prérequis logiciels constatés
- **Python :** `3.12.10` (ciblé `3.12` dans `requirements.txt`, `Dockerfile.api` et `.github/workflows/ci.yml`).
- **Node.js :** `v24.19.0` sur l’hôte, `node:20-alpine` dans `frontend/web/Dockerfile` (`package-lock.json` présent pour `npm ci`).
- **Docker Desktop + Compose v2**, **`kubectl v1.36.1`**, **`kind v0.33.0`**.

### Obstacles à la reproductibilité sur une autre machine Windows

| Fichier concerné | Problème observé | Niveau de priorité | Risque concret | Correction recommandée |
|---|---|---|---|---|
| `infrastructure/kubernetes/kind-config.yaml` (l.7, 9, 11) | Chemins absolus codés en dur : `C:/Users/User/Desktop/telecom/{mlruns,mlartifacts,data}`. | **Élevé** | Sur tout autre PC ou dossier de clone, `kind create cluster` échoue ou monte des répertoires inexistants/vides. | Utiliser un gabarit (`kind-config.template.yaml`) ou générer dynamiquement le fichier depuis `deploy_kind.ps1` avec `$PWD` avant `kind create cluster`. |
| `ml/preprocessing/data_audit.py` (l.23-24) & `pipelines/scripts/run_explanations.py` (l.34-36) | Chemins absolus codés en dur (`C:\Users\User\Desktop\telecom\data\...`). | **Élevé** | Échec d’exécution de ces scripts sur une autre machine ou sous Linux/CI. | Remplacer par `Path(__file__).resolve().parents[2] / "data" / ...`, comme dans `data_pipeline.py` et `mlflow_config.py`. |
| `mlruns/mlflow.db` | Stocke des URIs d’artefacts absolus Windows (`file:C:/Users/User/Desktop/telecom/mlruns/...`). | **Moyen** | Sans contournement, MLflow sur Linux échoue à charger les modèles. *(Déjà contourné proprement côté API par `_load_registered_artifact` dans `model_loader.py`.)* | Garder le fallback dans `model_loader.py` et documenter le comportement pour les scripts CLI MLflow hors API. |
| `infrastructure/docker/Dockerfile.api` & `requirements.txt` | L’image backend installe l’ensemble de `requirements.txt` (`3.33GB` sur disque dont `nvidia-nccl-cu12`, `prefect`, `dvc`, `llvmlite`, `matplotlib`, `scikit-image`) ; chargement dans Kind lent (~2 min) et dépendance réseau importante au rebuild. | **Moyen** | Temps de build/chargement élevé (~11 min build initial) sur une nouvelle machine. | Optionnel : séparer un `requirements-api.txt` dédié au runtime serving (sans changer les versions des bibliothèques ML/API). |
| Étapes manuelles non centralisées | La création du `.env` depuis `.env.example`, la provenance des données DVC et l’installation de `kind` sont dispersées dans plusieurs fichiers `docs/*.md` sans guide principal (`README.md`). | **Élevé** | Difficulté de prise en main pour un évaluateur ou nouveau développeur. | Centraliser le parcours complet étape par étape dans `README.md`. |

---

## 8. Dette technique classée par priorité (Lot 7)

### Problèmes à corriger vs limites acceptables en local

- **Critique (0) :** Aucun blocage critique — l’application démarre, sert les `11` modèles et `9` datasets sur Compose et Kind, persiste ses données et dispose de sauvegardes vérifiées.
- **Élevé (6) :**
  1. Travail Phase 5 non commité sur Git (modifications et fichiers non suivis).
  2. Absence de `README.md` principal à la racine du dépôt.
  3. Absence de remote DVC pour récupérer `data/raw/*.xlsx` sur une nouvelle machine.
  4. Chemins absolus `C:/Users/User/Desktop/telecom` dans `infrastructure/kubernetes/kind-config.yaml`.
  5. Chemins absolus `C:\Users\User\Desktop\telecom` dans `ml/preprocessing/data_audit.py` et `pipelines/scripts/run_explanations.py`.
  6. Parcours d’installation initial non centralisé (`.env`, `venv`, `kind`, ordre des commandes).
- **Moyen (6) :**
  1. Legacy `Dockerfile.{mlflow,prefect}` et manifests K8s `mlflow-*.yml` / `prefect-*.yml` non isolés.
  2. `kustomization.yaml` applique `secrets.example.yaml` directement au lieu d’un flux documenté vers `secrets.yaml`.
  3. Absence de tests automatisés dans `pytest` pour `backup.py`, `restore.py` et `model_card.py`.
  4. Couverture Vitest partielle (`2` tests ; `ForecastPage`/`IndicatorsPage`/`ModelsPage` non couverts) + contrôle Chrome interactif non exécuté (DevTools distant inactif).
  5. CI GitHub Actions limitée à `pytest` (sans job frontend `vitest` / `vite build`).
  6. Taille de l’image `telecompulse-api:latest` (`3.33GB` sur disque due au `requirements.txt` monolithique).
- **Faible (7) :**
  1. Dossier vide obsolète `backend/mlruns/`.
  2. Fichier obsolète `requirements-phase1.txt`.
  3. Divergence mineure `APP_ENV` (`development` Compose vs `production` Kind) et absence de limites mémoire dans `docker-compose.yml`.
  4. Port `8000` exposé sur l’hôte dans `docker-compose.yml`.
  5. Nginx exécutant son processus maître en `root` sur port `80` dans `frontend/web/Dockerfile`.
  6. Absence de linter (`ruff`/`eslint`) + `SyntaxWarning` docstring `\S` dans `backend/app/main.py` (ligne 5).
  7. Squelette `frontend/application-expo/` incomplet avec `localhost:8000` (hors périmètre Phase 5, reporté Phase 6).

### Limites structurelles acceptables pour un projet local / académique
- **SQLite mono-instance (`mlruns/mlflow.db`)** : parfaitement adapté à `replicas: 1` ; nécessiterait PostgreSQL + serveur MLflow dédié uniquement en cas de montée en charge multi-répliques.
- **Stockage Kind basé sur `hostPath` (`extraMounts`, `ReadWriteOnce`)** : adapté à un cluster local mono-nœud ; à remplacer par un `StorageClass` distribué en cluster multi-nœuds.
- **Absence de registre Docker public** : contournée proprement via `kind load docker-image` et `imagePullPolicy: IfNotPresent`.
- **Stockage local des sauvegardes (`backups/`)** : suffisant en local ; réplication distante (S3/NAS) recommandée en production.
- **Cache mémoire des `prediction_id` (`PredictionService._store`)** : comportement documenté, n’impacte ni les prévisions `/forecast` ni les explications JSON persistées sur disque.

---

## 9. Liste des corrections recommandées (ordre d’exécution proposé)

1. **Corriger la portabilité des chemins absolus (Priorité Élevée)** :
   - Remplacer les chemins `C:\Users\User\Desktop\telecom\...` dans `ml/preprocessing/data_audit.py` et `pipelines/scripts/run_explanations.py` par `Path(__file__).resolve().parents[...]`.
   - Générer dynamiquement `hostPath` depuis `$PWD` dans `infrastructure/kubernetes/deploy_kind.ps1` (ou via template `kind-config.template.yaml`) tout en gardant `kind-config.yaml` clair et documenté.
2. **Créer le `README.md` principal à la racine (Priorité Élevée)** :
   - Couvrir les 12 points attendus et vérifier chaque commande documentée.
3. **Nettoyer la structure & isoler le legacy (Priorité Moyenne/Faible)** :
   - Supprimer le dossier vide `backend/mlruns/`, archiver ou supprimer `requirements-phase1.txt`, clarifier l’emplacement/statut des manifestes legacy `mlflow-*.yml` / `prefect-*.yml` et corriger le `SyntaxWarning` dans `backend/app/main.py`.
4. **Renforcer tests & CI sans toucher aux modèles (Priorité Moyenne)** :
   - Ajouter `backend/tests/test_backup_restore.py` et des tests Vitest pour `ForecastPage` / `IndicatorsPage` / `ModelsPage`.
   - Ajouter un job CI frontend dans `.github/workflows/ci.yml`.
5. **Consolider DVC & Git (Priorité Élevée)** :
   - Documenter ou configurer un remote DVC, vérifier `.gitkeep` sous `data/`, puis créer un commit propre de consolidation Phase 5 sur `master`.

---

## 10. Tableau récapitulatif global

| Domaine | État | Problèmes |
|---|---|---|
| Git et structure | À consolider | Travail Phase 5 non commité ; `backend/mlruns/` vide ; `requirements-phase1.txt` redondant ; squelettes legacy non isolés |
| Sécurité | Sain (réserves mineures) | Aucun secret commité ni embarqué ; backend non-root ; `kustomization.yaml` référence `secrets.example.yaml` ; Nginx maître en `root` |
| Données et DVC | Fonctionnel (limite reproductibilité) | `9` `.dvc` cohérents localement mais **aucun remote DVC** configuré ; chemins absolus dans `data_audit.py` |
| Pipeline ML | Opérationnel | Chemins absolus Windows dans `run_explanations.py` ; résultats Phase 4 intacts (`11` modèles) |
| MLOps | Opérationnel | MLflow SQLite sain (`ok`), fallback cross-OS actif ; SQLite mono-instance limitant `replicas > 1` |
| API | Opérationnel | `135/135` tests OK ; `SyntaxWarning` docstring dans `main.py` ; cache mémoire éphémère des `prediction_id` |
| Frontend | Opérationnel | React/Vite + Nginx fonctionnels sans CORS ; couverture Vitest partielle (`2` tests) ; Chrome DevTools E2E non exécuté ; squelette Expo hors périmètre |
| Docker Compose | Opérationnel | Validé (`http://localhost:3000`) ; `APP_ENV=development` vs `production` K8s ; pas de `mem_limit` ; image API volumineuse (`3.33GB`) |
| Kubernetes | Opérationnel | Validé (`http://localhost:30080`) ; `hostPath` codé en dur dans `kind-config.yaml` ; stockage mono-nœud `RWO` |
| Backup / Restore | Opérationnel | Backup transactionnel SQLite + restauration isolée `11/11` (`diff=0.0`) validés ; stockage local uniquement ; pas de test `pytest` automatisé |
| Documentation | Incomplète à la racine | Guides `docs/*.md` complets et exacts, mais **absence de `README.md` principal** à la racine |
| Tests | Verts (couverture perfectible) | `135/135` backend + `2/2` frontend passent ; pas de tests automatisés backup/restore ni Model Cards ; pas de linter/CI frontend |

---

## Verdict final : **PRÊT AVEC RÉSERVES**

Le cœur applicatif et les déploiements Docker Compose / Kubernetes Kind sont fonctionnels, sécurisés et persistants. Les réserves portent essentiellement sur la **reproductibilité sur un nouveau poste** (`README.md`, commit Git Phase 5, chemins absolus résiduels dans `kind-config.yaml`, `data_audit.py` et `run_explanations.py`, et absence de remote DVC).

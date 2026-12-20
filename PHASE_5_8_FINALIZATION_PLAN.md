# TELECOMPULSE MOROCCO — PHASE 5.8 : PLAN DE FINALISATION ACCÉLÉRÉE

**Date d’audit :** 2026-12-10  
**Mode :** Audit rapide en lecture seule (aucune modification appliquée, aucun réentraînement, aucun push Git/DVC)  
**Objectif :** Livrer dans un délai académique serré une version complète, stable, reproductible et démontrable en **15 minutes de présentation + 5 minutes de questions**.

---

## 1. État réel du projet (vérifié en direct)

| Composant | État observé le 2026-12-10 | Preuve directe |
|---|---|---|
| **Backend FastAPI & MLflow** | **Opérationnel** | `/health` → `ok`, `mlflow_registry: reachable` ; `11` modèles enregistrés (`502` runs), `77` lignes `/api/v1/metrics`, Swagger `/docs` → `200 OK` |
| **Données ANRT & QoS** | **Opérationnel** | `9` datasets `/api/v1/datasets`, `8` familles trimestrielles `/api/v1/indicators`, `8` indicateurs QoS annuels (`2017-2025`, `9` obs., descriptif uniquement) |
| **Prévisions & Garde-fous** | **Opérationnel** | `POST /api/v1/forecast` (`parc_internet [1,2,4,8]` → `h1=45819.76` `ridge v7` à `h8=52359.77` `linear_trend v7`) ; `plaintes_particuliers h=8` bloqué (`HTTP 404`) |
| **Explicabilité SHAP / LIME & Model Cards** | **Opérationnel** | `POST /api/v1/predictions` → `47168.94` ; `GET .../explanation` → `12` importances SHAP globales, `3` périodes locales, `6` poids LIME + disclaimer non-causal ; `11` fiches `docs/MODEL_CARD_*.md` |
| **Frontend React / Vite** | **Opérationnel** | `5` routes dans `App.jsx` (`/`, `/indicators`, `/qos`, `/forecast`, `/models`) + liens `/health` & `/docs` ; `5/5` tests Vitest passent (`App.test.jsx`, `439ms`) |
| **Suite Backend (`pytest`)** | **155/155 passés** | `venv\Scripts\python.exe -m pytest backend/tests/ -q --tb=short` → `155 passed in 30.34s` (`0` échec, `0` ignoré) |
| **Kubernetes Kind (`:30080`)** | **Actif en cours d’exécution** | `telecompulse-api` & `telecompulse-frontend` `1/1 Running`, `3/3` PVCs `Bound`, `http://localhost:30080/` → `200 OK` |
| **Docker Compose (`:3000`)** | **Prêt mais actuellement arrêté** | `docker compose config --quiet` → OK, images présentes (`telecompulse-api:latest` `3.33GB`, `telecompulse-frontend:latest` `73.9MB`), `docker compose ps` vide (port `3000` éteint) |
| **Backup / Restore** | **Prêt & validé** | `scripts/backup/{backup,restore}.py`, archive vérifiée en Lot 5.6-5, `6/6` tests isolés dans `test_backup_restore.py` |
| **DVC (`gdrive-storage`)** | **Partiellement configuré** | `.dvc/config` pointe vers `gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`, `dvc status` → `up to date`, mais **OAuth non finalisé** et **0 `dvc push`** |
| **Git & GitHub Actions** | **Non commité / Non poussé** | Branche `master` avec travail Phases 5–5.7 non commité, `git remote -v` vide, workflow CI non observé à distance |

---

## 2. Fonctionnalités déjà opérationnelles (à ne plus modifier)

- Ingestion des `9` fichiers ANRT (`data/raw/*.xlsx`), parsing (`data/interim/*_tidy.csv`) et splits chronologiques sans fuite (`data/processed/*.csv`).
- Sélection rigoureuse par validation (`val_mae`) sur `7` familles de modèles (`NaiveLast`, `NaiveSeasonal`, `LinearTrend`, `Ridge`, `RandomForest`, `XGBoost`, `FLAML`) et `11` modèles enregistrés dans MLflow Model Registry.
- API FastAPI complète avec chargement warm-up des `11` modèles et fallback de chemins Windows → Linux (`backend/app/ml/model_loader.py`).
- Dashboard Web React/Vite complet avec proxy Nginx (`/api/`, `/health`, `/docs`, `/redoc`, `/openapi.json`).
- Orchestration Docker Compose + manifestes Kubernetes/Kind Kustomize avec `PersistentVolume` / `PersistentVolumeClaim` (`Retain`).
- Scripts transactionnels de sauvegarde/restauration (`sqlite3.Connection.backup()`, SHA-256, exclusion `.env`).

---

## 3. Défauts réellement bloquants / à corriger avant soutenance

### Pour la démonstration en direct sur ce PC
- **0 défaut bloquant applicatif :** Kind (`http://localhost:30080`) fonctionne immédiatement de bout en bout, et Docker Compose (`http://localhost:3000`) redémarre avec `docker compose up -d`.

### Pour la livraison Git, la reproductibilité et l’évaluation académique
1. **[BLOQUANT LIVRAISON — P0] Travail non commité et absence de remote Git :**
   - Sans commits propres ni `git push` vers GitHub, le dépôt distant reste figé à la Phase 4 (`529f011`) et la CI GitHub Actions n’a aucun run validé.
   - Décisions manuelles à trancher avant commit (`docs/PHASE_5_7_LOT1_REPORT.md`) : exclure le squelette incomplet `frontend/application-expo/` de `master` et retirer le chemin personnel Windows (`C:\Users\User\...`) de `data/reports/audit_report.json` (ligne 4) et des exemples de commandes dans `docs/{BACKUP_RESTORE,DOCKER_BACKEND,DOCKER_COMPOSE}.md`.
2. **[IMPORTANT REPRODUCTIBILITÉ — P1] OAuth Google Drive non finalisé (`dvc status -c` / `dvc push`) :**
   - `dvc push` des `9` fichiers (`126 Ko`) n’a pas encore été exécuté car le flux OAuth partagé par défaut de `dvc-gdrive` n’a pas enregistré de jeton. Nécessite un identifiant OAuth gratuit « Desktop app » dans `.dvc/config.local` (ou, à défaut de délai Google Cloud, documenter explicitement la fourniture du dossier `data/` en annexe de remise).
3. **[IMPORTANT DOC — P1] 5 incohérences factuelles dans `README.md` :**
   - Ligne `161` : indique à tort que `dvc-gdrive` est inclus dans `requirements.txt`.
   - Ligne `167` : mentionne encore `PLACEHOLDER_FOLDER_ID` alors que `.dvc/config` utilise déjà `1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`.
   - Ligne `183` : documente `dvc pull --dry-run` (option inexistante dans `DVC 3.55.2`, à remplacer par `dvc status -c`).
   - Lignes `319–330` : indiquent encore `135/135` backend, `2/2` frontend et « CI frontend absente », alors que l’état réel est **`155/155` backend**, **`5/5` frontend Vitest** et job `frontend-tests` présent dans `.github/workflows/ci.yml`.
   - Ligne `352` : à actualiser selon le statut final du remote `gdrive-storage`.

---

## 4. Plan de finalisation accélérée par lots courts

### Lot A — Clôture documentaire & hygiène pré-publication (≈ 15 min) — **Priorité P1**
- Corriger les `5` points factuels dans `README.md` (`155` backend, `5` frontend, CI frontend active, `dvc status -c`, précision `dvc-gdrive==3.0.1` et Folder ID configuré).
- Nettoyer la référence personnelle Windows dans `data/reports/audit_report.json` (ligne 4) et dans les exemples PowerShell de `docs/{BACKUP_RESTORE,DOCKER_BACKEND,DOCKER_COMPOSE}.md`.
- Relire rapidement `git diff --stat` et exécuter un check rapide `pytest` + `vitest` si du code/JSON lu par l’API est modifié.

### Lot B — Déblocage OAuth Google Drive & premier `dvc push` (≈ 15 min, action utilisateur requise) — **Priorité P1**
- Créer un projet Google Cloud gratuit → activer **Google Drive API** → **OAuth consent screen** (`External`, mode **Testing**, ajouter votre Gmail dans **Test users**) → créer un **OAuth Client ID (`Desktop app`)**.
- Configurer localement hors Git :
  ```powershell
  .\venv\Scripts\dvc.exe remote modify --local gdrive-storage gdrive_client_id "<CLIENT_ID>"
  .\venv\Scripts\dvc.exe remote modify --local gdrive-storage gdrive_client_secret "<CLIENT_SECRET>"
  .\venv\Scripts\dvc.exe remote modify --local gdrive-storage gdrive_user_credentials_file ".dvc/tmp/gdrive-user-credentials.json"
  ```
- Valider en lecture seule (`dvc status -c -v`), puis avec votre accord exécuter `dvc push` (`126 Ko`) et un `dvc pull` de vérification dans un répertoire temporaire isolé.

### Lot C — Commits propres, `git push` & validation CI GitHub Actions (≈ 15 min) — **Priorité P0**
- Appliquer la stratégie de `7` commits atomiques préparée dans `docs/PHASE_5_7_LOT1_REPORT.md` en laissant `frontend/application-expo/` hors `master` (ou dans une branche séparée) et sans jamais ajouter `.env`, `.dvc/config.local`, `.dvc/tmp/`, `backups/`, `secrets.yaml` ni `.kind-config.generated.yaml`.
- Configurer `origin` (`git remote add origin <URL>`), exécuter `git push -u origin master`, et vérifier le passage au vert de **GitHub Actions** (`backend-tests` + `frontend-tests`).

### Lot D — Répétition technique pré-soutenance (≈ 10 min, le jour J) — **Priorité P1**
- Démarrer Docker Compose (`docker compose up -d`) si vous présentez `:3000`, ou conserver Kind (`http://localhost:30080`) déjà en ligne.
- Ouvrir d’avance les onglets navigateur et tester 1 prévision `parc_internet` + 1 prévision `plaintes_particuliers`.

### Ce qu’il faut volontairement EXCLURE en délai serré
- Ne pas réentraîner les modèles ML ni toucher aux hyperparamètres.
- Ne pas développer l’application mobile Expo (`frontend/application-expo/`).
- Ne pas migrer SQLite vers PostgreSQL ni `hostPath` vers un stockage cloud distribué (assumer ces limites en soutenance comme choix académiques documentés).
- Ne pas reconstruire les images Docker sauf modification du code applicatif.

---

## 5. Commandes exactes de lancement et de vérification

### Parcours A — Kubernetes Kind (`http://localhost:30080`, actuellement actif)
```powershell
# Vérifier l'état du cluster déjà déployé
kubectl get pods,svc,pvc -n telecompulse
Invoke-RestMethod http://localhost:30080/health | ConvertTo-Json

# (Uniquement si le cluster devait être recréé sur une nouvelle machine)
docker compose build
.\infrastructure\kubernetes\deploy_kind.ps1
```
- **Interface Web :** `http://localhost:30080`
- **Swagger API :** `http://localhost:30080/docs`

### Parcours B — Docker Compose (`http://localhost:3000`, à démarrer si besoin)
```powershell
# Démarrer les conteneurs en conservant les volumes hôtes
docker compose up -d
docker compose ps
Invoke-RestMethod http://localhost:3000/health | ConvertTo-Json

# Arrêter proprement SANS -v (préserve données et base MLflow)
docker compose down
```
- **Interface Web :** `http://localhost:3000`
- **Swagger API :** `http://localhost:3000/docs`

### Parcours C — Tests locaux & Sauvegarde (vérification rapide)
```powershell
# Backend (155 tests)
.\venv\Scripts\python.exe -m pytest backend/tests/ -q --tb=short

# Frontend (5 tests + build)
Set-Location frontend\web ; npm test -- --run ; npm run build ; Set-Location ..\..

# Vérifier la dernière archive de sauvegarde
.\venv\Scripts\python.exe scripts/backup/backup.py --list
```

---

## 6. Scénario de démonstration académique (15 min + 5 min Q&A)

### Minute par minute (15 minutes)
1. **0:00 – 2:30 | Contexte & Problématique ANRT :**
   - Marché télécom marocain (`9` datasets open data ANRT `data.gov.ma` au format XLSX transposé, fréquences mixtes : `8` séries trimestrielles jusqu’à `T3-2026` vs `1` série QoS annuelle `2017–2025`).
   - Séparation `raw` / `interim` / `processed` et suivi DVC (pointeurs `.dvc` sans polluer Git).
2. **2:30 – 5:30 | Pipeline ML, MLflow & Rigueur scientifique :**
   - Montrer les `3` cibles prédictives (`parc_internet`, `parc_mobile`, `plaintes_particuliers`), la création des lags (`y_lag_1..8`) + variables saisonnières (`t`, `t_norm`, `q2..q4`).
   - Expliquer le split chronologique strict (`train` / `val` / `test`), la comparaison `7` familles de modèles (`77` évaluations) et la sélection **uniquement sur `val_mae`**.
   - Ouvrir l’onglet **Modèles & MLOps** (`/models`) : montrer les `11` modèles enregistrés et le constat scientifique clé (sur séries tendancielles courtes, `Ridge` et `LinearTrend` surpassent souvent les ensemblistes sur la fenêtre de validation).
3. **5:30 – 10:30 | Démonstration en direct de l’application (`http://localhost:30080` ou `:3000`) :**
   - **Tableau de bord (`/`) & `/health` :** statut API + MLflow Registry en vert, inventaire des `9` datasets.
   - **Indicateurs ANRT (`/indicators`) :** visualiser `parc_internet` (`83` trimestres) et `parc_mobile`.
   - **Qualité de service (`/qos`) :** montrer les `8` indicateurs annuels (`9` points) et justifier pourquoi l’interface reste **strictement descriptive** (aucun surapprentissage sur 9 points).
   - **Prévisions & Explicabilité (`/forecast`) :**
     - Générer une prévision multi-horizons sur `parc_internet` (`h1, h2, h4, h8`), montrer la note de fiabilité automatique sur `h=8`.
     - Montrer une prédiction unitaire + explications **SHAP global/local** et **LIME**, en insistant sur le disclaimer *association statistique ≠ causalité*.
     - Montrer le garde-fou métier : `plaintes_particuliers` bloqué à `h=4` (`h=8` refusé avec `HTTP 404` dans `/docs` ou l’UI).
4. **10:30 – 13:30 | Architecture MLOps, Conteneurisation, Kubernetes & Sauvegarde :**
   - Montrer `kubectl get pods,svc,pvc -n telecompulse` (Kind, images locales, `3` PVC `Retain`, proxy Nginx unique) et `docker-compose.yml` (parité stricte entre Compose `:3000` et Kind `:30080`).
   - Mentionner la sauvegarde transactionnelle `sqlite3.Connection.backup()` + empreinte SHA-256 (`scripts/backup/backup.py`) et la CI GitHub Actions (`155` tests backend + `5` tests Vitest + build Vite).
5. **13:30 – 15:00 | Limites connues & Conclusion :**
   - Assumer honnêtement les choix d’architecture locaux (`SQLite` mono-instance, `hostPath` Kind, `prediction_id` en RAM, limites des horizons longs sur séries courtes) et conclure sur les évolutions futures (PostgreSQL, application mobile Expo Phase 6).

### Préparation aux 5 minutes de questions (Q&A)
- *« Pourquoi des modèles linéaires (`Ridge`, `LinearTrend`) battent-ils `XGBoost` ou `FLAML` sur certains horizons ? »* → Séries trimestrielles courtes (`67–74` observations utiles après lags) dominées par une tendance monotone ; les arbres régularisés ou profonds sur-apprennent plus vite ou extrapolent moins bien la tendance hors plage que `LinearTrend`/`Ridge`.
- *« Comment éviter toute fuite de données (`data leakage`) ? »* → Découpage chronologique strict sans mélange aléatoire (`model_comparison.csv` trace `val_check_ok=True` et `test_check_ok=True`), normalisation ajustée uniquement sur `train` (`Pipeline(StandardScaler + Ridge)`), sélection sur `val_mae` seul avant évaluation finale sur `test`.
- *« Pourquoi `test R²` est-il parfois négatif (ex. `-1.1` sur `parc_internet h1`) ? »* → Sur une fenêtre de test très courte (`3` à `10` trimestres) avec tendance régulière, un léger biais d’échelle suffit à rendre $SS_{\text{res}} > SS_{\text{tot}}$ autour de la moyenne du test ; d’où le suivi conjoint de `MAE`, `RMSE`, `sMAPE` et `relative MAE %`.
- *« Que garantissent SHAP et LIME ici ? »* → Une transparence sur les entrées utilisées par le modèle (`y_lag_1..4`, `t`, `annee`), sans jamais revendiquer de causalité économique.
- *« Comment les données survivent-elles au redémarrage d’un pod Kubernetes ? »* → Volumes persistants `hostPath` montés via `extraMounts` Kind et `3` `PersistentVolume` en politique `Retain` (`telecompulse-mlruns-pvc`, `mlartifacts-pvc`, `data-pvc`).

---

**Prochaine étape :** Confirmez si vous souhaitez que j’exécute directement le **Lot A** (corrections mineures de `README.md` + nettoyage du chemin personnel dans `audit_report.json` et `docs/`), ou dans quel ordre vous souhaitez lancer les Lots A → B → C.

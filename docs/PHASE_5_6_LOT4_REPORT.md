# PHASE 5.6 — LOT 4 : RAPPORT DE RENFORCEMENT DES TESTS ET CI/CD

**Date :** 2026-12-08  
**Branche :** `master` (aucun commit ni push réalisé ; modèles, données ANRT et environnements Docker/Kind intacts)

---

## 1. Audit initial

- **Backend (`backend/tests/`) :** `135` tests existants (`test_api.py`, `test_baselines.py`, `test_explainability.py`, `test_metrics.py`, `test_parser.py`, `test_pipeline.py`), sans aucune couverture automatisée pour :
  - les scripts `scripts/backup/backup.py` et `scripts/backup/restore.py` ;
  - le module `ml/explainability/model_card.py` et les `11` fiches `docs/MODEL_CARD_*.md`.
- **Frontend (`frontend/web/src/test/App.test.jsx`) :** uniquement `2` tests Vitest (Dashboard + erreur QoS) ; les pages `IndicatorsPage`, `ForecastPage` (prévision + SHAP/LIME + erreur 404), `ModelsPage` et l’état de chargement n’étaient pas couverts.
- **CI (`.github/workflows/ci.yml`) :** un seul job Python (`windows-latest`), aucun job frontend Node.js (`vitest` / `vite build`), et option `-rs` absente pour tracer les tests ignorés faute de remote DVC.

---

## 2. Tests et configurations ajoutés / modifiés

- **[test_backup_restore.py](file:///c:/Users/User/Desktop/telecom/backend/tests/test_backup_restore.py)** (`6` tests isolés dans `tmp_path`, sans toucher aux vrais dossiers `mlruns/`, `data/`, `backups/`) :
  - Création de sauvegarde transactionnelle SQLite + manifeste + `.sha256`.
  - Présence des artefacts/données attendus et exclusion stricte de `.env` / `.env.production`.
  - Détection d’archive corrompue (mismatch SHA-256) et rejet d’archive contenant `.env`.
  - Restauration isolée et contrôle post-restauration (`PRAGMA integrity_check == ok`, `11` modèles, absence de `.env`).
  - Refus des destinations de production sans `--production` ni jeton de confirmation `RESTAURER-PRODUCTION`.
- **[test_model_cards.py](file:///c:/Users/User/Desktop/telecom/backend/tests/test_model_cards.py)** (`14` tests : `3` sur fixtures synthétiques isolées + `11` sur la cohérence des `MODEL_CARD_*.md`) :
  - Sections obligatoires (`1..6`), métriques validation/test, version, provenance et avertissement non-causal.
  - Cas dégradés sans `audit_report.json`, sans splits CSV et sans métrique facultative (`r2` → `—`), plus cible non enregistrée (`None`).
  - Vérification des `11` fiches `docs/MODEL_CARD_*.md` (skippable en CI si absentes).
- **[App.test.jsx](file:///c:/Users/User/Desktop/telecom/frontend/web/src/test/App.test.jsx)** (`5` scénarios Vitest avec `fetch` mocké) :
  - État de chargement (`Chargement des datasets...`), Dashboard, navigation vers `Indicateurs ANRT`, page `QoS` + erreur API, page `Modèles & MLOps` + inspection détail version, formulaire `Prévisions & SHAP/LIME` (réussite + explications + erreur HTTP `404`).
- **[pytest.ini](file:///c:/Users/User/Desktop/telecom/pytest.ini)** : ajout de `--basetemp=.pytest_cache/tmp` pour éviter les erreurs d’ACL Windows sur `%TEMP%\pytest-of-User`.
- **[ci.yml](file:///c:/Users/User/Desktop/telecom/.github/workflows/ci.yml)** : ajout de `-rs` sur le job `backend-tests` (distinction explicite exécutés vs ignorés DVC) et ajout du job indépendant `frontend-tests` (`Node 20`, `npm ci`, `npm test`, `npm run build`).

---

## 3. Tests exécutés (localement vs GitHub Actions)

### Tests exécutés localement (observés après dernière modification)
- **Backend complet (`venv\Scripts\python.exe -m pytest backend/tests/ -rs -q`) :** **155/155 passés**, `0` échec, `0` ignoré (`17.84s`) :
  - `test_api.py` : `46` passés
  - `test_backup_restore.py` : `6` passés
  - `test_baselines.py` : `8` passés
  - `test_explainability.py` : `12` passés
  - `test_metrics.py` : `16` passés
  - `test_model_cards.py` : `14` passés
  - `test_parser.py` : `28` passés
  - `test_pipeline.py` : `25` passés
- **Frontend (`frontend/web/`) :**
  - `npm test` (Vitest) : **5/5 passés** (`4.16s`).
  - `npm run build` (Vite) : succès (`dist/assets/index-D5a80rDq.js` `194.39 kB`, `829ms`).
- **CI YAML :** validation syntaxique via `yaml.safe_load` (`['backend-tests', 'frontend-tests']`).

### Tests observés dans GitHub Actions
- **Aucun run distant exécuté/observé dans GitHub Actions à ce stade** (aucun commit ni push réalisé conformément aux consignes du lot).

---

## 4. Tableau comparatif avant / après

| Domaine | Avant | Après |
|---|---|---|
| Backend | 135 tests | **155 tests passés localement** (+20 nouveaux non redondants) |
| Backup / Restore | Non couvert par `pytest` | **6 tests isolés passés** (`test_backup_restore.py`) |
| Model Cards | Non couvert par `pytest` | **14 tests passés** (`3` synthétiques + `11` validations Markdown) |
| Frontend | 2 tests | **5 tests Vitest passés** (`App.test.jsx` couvrant les 5 pages) |
| Build frontend | Réussi | **Réussi** (`vite build`, `194.39 kB` JS) |
| CI Python | Existante | **Existante + `-rs`** (distingue exécutés vs ignorés DVC) |
| CI Frontend | Absente | **Ajoutée** (`frontend-tests` Node 20 : `npm ci`, `npm test`, `npm run build`) |

---

## 5. État de la CI

- **`backend-tests` (`windows-latest`, Python 3.12) :** exécutera systématiquement les tests indépendants de DVC (`test_baselines`, `test_metrics`, `test_explainability`, `test_backup_restore` = `6`, et les `3` tests synthétiques de `test_model_cards`), tandis que `test_parser`, `test_pipeline`, `test_api` et `TestExistingModelCardsConsistency` seront explicitement signalés comme ignorés via `-rs` faute de remote DVC.
- **`frontend-tests` (`ubuntu-latest`, Node 20) :** indépendant du backend, exécutera `npm ci`, `npm test` et `npm run build` grâce au `package-lock.json` existant.

---

## 6. Couverture fonctionnelle améliorée

- Sauvegarde/restauration transactionnelle SQLite, détection de corruption SHA-256, protection anti-fuite de `.env` et blocage des restaurations dangereuses en production désormais couverts automatiquement.
- Génération et robustesse des Model Cards face aux métriques/fichiers optionnels manquants couvertes automatiquement.
- Toutes les vues Web (`Dashboard`, `Indicators`, `QoS`, `Forecast & SHAP/LIME`, `Models`), les états de chargement et la gestion d’erreurs API couverts dans Vitest sans dépendance au backend.

---

## 7. Limites restantes

- **Exécution distante GitHub Actions non vérifiée** tant qu’aucun push n’a été fait vers GitHub.
- **Absence de remote DVC** : en CI distante, les tests d’intégration liés aux données brutes/traitées et à `mlflow.db` resteront ignorés (`skipif` explicite avec `-rs`).
- **Tests frontend basés sur `fetch` mocké** : les tests E2E réels contre les conteneurs restent validés via Docker Compose (`http://localhost:3000`) et Kind (`http://localhost:30080`).

---

## 8. Verdict : **VALIDÉ**

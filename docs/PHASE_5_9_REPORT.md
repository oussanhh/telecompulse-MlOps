# PHASE 5.9 — RAPPORT : MODE DÉMONSTRATION ET LANCEMENT COMPLET

**Date :** 2026-12-10  
**Branche :** `master` (aucun commit, aucun push Git/DVC, aucune modification des données/modèles/configurations Docker ou Kind)

---

## 1. Audit préalable réel (Section 1)

| Composant | Configuration réelle vérifiée | Remarque critique |
|---|---|---|
| **Docker Compose (`docker-compose.yml`)** | Uniquement `api` (`8000:8000`) et `frontend` (`3000:80`) | **Aucun** service `mlflow` ni `prefect` déclaré dans Compose |
| **MLflow (`mlflow 2.16.2`)** | Base SQLite `mlruns/mlflow.db` (`35 151 872` octets), runs `mlruns/1/`, racine artefacts `./mlartifacts` | **Conflit découvert en direct :** dans le `venv` Windows hôte, `protobuf 7.37.0` provoque un `HTTP 500` (`AttributeError: 'FieldDescriptor' object has no attribute 'label'`) sur `/api/2.0/mlflow/registered-models/search`, alors que l’image locale `telecompulse-api:latest` embarque `protobuf 5.29.6` et fonctionne en `200 OK` |
| **Prefect (`prefect 3.1.15`)** | `PREFECT_API_URL=http://127.0.0.1:4200/api`, port `4200`, base locale `~/.prefect/prefect.db` (`1 306 624` octets) | Flows déclarés dans `pipelines/prefect/flows.py` (`telecompulse-data-pipeline`, `ml-pipeline`, `full-pipeline`) ; `click 8.5.1` casse uniquement `--help`, pas le serveur |
| **Kubernetes Kind (`telecompulse-cluster`)** | Actif sur `http://localhost:30080` (`2` pods `1/1 Running`, `3` PVC `Bound`) | Partage `./mlruns` et `./data` avec l’hôte ; préservé sans redémarrage parallèle inutile |

---

## 2. Livrables créés

- [scripts/start_demo.ps1](../scripts/start_demo.ps1) : vérifie Docker Desktop, `venv` et `mlruns/mlflow.db`, détecte les conflits de ports, signale si Kind `:30080` est déjà actif, démarre Docker Compose (`:3000` / `:8000`), démarre MLflow UI (`:5000` via conteneur `telecompulse-mlflow-ui` avec `protobuf 5.29.6`, ou fallback `venv`) et Prefect Server (`:4200`), valide la disponibilité réelle de chaque API, puis ouvre les URLs dans le navigateur (désactivable via `-NoBrowser`).
- [scripts/status_demo.ps1](../scripts/status_demo.ps1) : interroge Compose (`:3000`, `:8000`), MLflow API (`:5000/api/2.0/mlflow/registered-models/search`), Prefect API (`:4200/api/health`) et Kind (`:30080/health` en lecture seule).
- [scripts/stop_demo.ps1](../scripts/stop_demo.ps1) : arrête `telecompulse-mlflow-ui`, arrête l’arbre de processus Prefect suivi par PID (`taskkill /PID ... /T /F`), puis exécute `docker compose down` (**sans `-v`**), sans toucher au cluster Kind, aux données ou aux modèles.
- [docs/GUIDE_DEMONSTRATION.md](GUIDE_DEMONSTRATION.md) : guide complet (prérequis, démarrage/arrêt, URLs, checks, dépannage, scénario de soutenance en 15 min / 9 étapes, commandes de secours).
- *(Note Windows PowerShell 5.1 : les 3 scripts `.ps1` sont encodés en UTF-8 avec BOM et règlent `[Console]::OutputEncoding = UTF8` pour éviter toute erreur de parseur sur caractères accentués.)*

---

## 3. Résultats des tests réels sur l’environnement

Cycle complet exécuté en conditions réelles (`scripts/start_demo.ps1 -NoBrowser` → vérifications HTTP → 2ᵉ exécution idempotente → `scripts/stop_demo.ps1` → contrôle des ports) :

| Vérification | Résultat observé |
|---|---|
| `start_demo.ps1 -NoBrowser` (1ᵉʳ lancement) | Code `0` (`56s` cycle complet) — Compose `:3000`/`:8000` healthy, `telecompulse-mlflow-ui` `:5000` prêt, Prefect `:4200` prêt (`PID 27708`), Kind `:30080` préservé |
| Endpoints Application (`:3000`) | `11` modèles, `9` datasets, prévision `parc_internet h1 = 45819.75829110593` |
| Endpoints MLflow UI (`:5000`) | `registered_models.Count = 11`, `experiments[0].name = telecompulse-morocco` (`200 OK`) |
| Endpoints Prefect UI (`:4200`) | `/api/health = True`, `/api/flows/filter` = `1` flow enregistré accessible |
| Kind existant (`:30080`) | Resté `status = ok` sans interruption ni conflit |
| Idempotence (`2ᵉ` appel `start_demo.ps1 -NoBrowser`) | Code `0` — réutilise les services actifs sans doublon (`MLflow UI déjà actif`, `Prefect UI déjà actif`) |
| `stop_demo.ps1` + contrôle ports post-arrêt | Code `0` — arrêt propre de `telecompulse-mlflow-ui`, Prefect (`PID 27708`) et `docker compose down` ; ports `3000`, `4200`, `5000`, `8000` libérés (`0` listener), seul `30080` (Kind) conservé |

---

## 4. Verdict : **VALIDÉ**

Le mode démonstration complet pour Windows est opérationnel, idempotent, non destructif et vérifié de bout en bout sur l’ensemble des interfaces (`:3000`, `:8000`, `:5000`, `:4200`, et détection `:30080`).

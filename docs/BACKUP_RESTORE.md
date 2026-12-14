# TelecomPulse Morocco — Sauvegarde et Restauration (Lot 5.3)

Ce guide décrit les procédures de sauvegarde transactionnelle et de restauration vérifiée pour les données persistantes de **TelecomPulse Morocco** (`mlruns/mlflow.db`, artefacts MLflow, données ANRT, explications SHAP/LIME et configurations non secrètes).

---

## 1. Périmètre et sécurité

- **Éléments inclus dans chaque archive (`.tar.gz`)** :
  - Base SQLite MLflow (`mlruns/mlflow.db`) sauvegardée de façon cohérente et transactionnelle via l’API officielle `sqlite3.Connection.backup()`.
  - Artefacts MLflow Tracking & Model Registry (`mlruns/1/...`, `mlartifacts/`).
  - Données ANRT brutes, intermédiaires, préparées et rapports/explications SHAP/LIME (`data/`).
  - Configurations non secrètes (`params.yaml`, `.env.example`, `docker-compose.yml`, `Dockerfiles`, `nginx.conf`).
- **Sécurité** :
  - Les fichiers `.env` et secrets ne sont **jamais** inclus dans les archives (vérifié automatiquement à la création et avant toute restauration).
  - Chaque sauvegarde génère un manifeste JSON (`*.manifest.json`) et un empreinte SHA-256 (`*.sha256`) incluant horodatage UTC, identifiant unique, liste des éléments, taille et résultat de `PRAGMA integrity_check`.
  - Toute restauration sur l’environnement de production exige `--production` et une confirmation explicite (`RESTAURER-PRODUCTION`).

---

## 2. Commandes PowerShell

Depuis la racine du projet (`<racine-du-depot>`) :

### Créer une sauvegarde complète et vérifiée

```powershell
venv\Scripts\python.exe scripts/backup/backup.py
```

### Lister les sauvegardes disponibles

```powershell
venv\Scripts\python.exe scripts/backup/backup.py --list
```

### Vérifier l’intégrité d’une archive existante

```powershell
venv\Scripts\python.exe scripts/backup/backup.py --verify backups\<backup_id>.tar.gz
```

### Restaurer vers un répertoire isolé de test

```powershell
$testDir = Join-Path $env:TEMP "tp_restore_test"
venv\Scripts\python.exe scripts/backup/restore.py --backup <backup_id> --target-dir $testDir
```

### Restaurer en production (avec confirmation explicite)

```powershell
# 1. Arrêter les conteneurs avant remplacement des volumes
docker compose down

# 2. Restauration interactive (demande de saisir RESTAURER-PRODUCTION)
venv\Scripts\python.exe scripts/backup/restore.py --backup <backup_id> --production

# Ou en mode scripté avec confirmation explicite :
venv\Scripts\python.exe scripts/backup/restore.py --backup <backup_id> --production --confirm RESTAURER-PRODUCTION

# 3. Redémarrer la pile Docker Compose
docker compose up -d
```

### Consulter les logs

```powershell
docker compose logs -f
```

### Vérifier les modèles et les données après restauration

```powershell
# État Docker Compose et healthchecks
docker compose ps

# Santé API et Registry MLflow
Invoke-RestMethod -Uri http://localhost:3000/health | ConvertTo-Json

# Modèles enregistrés (11 attendus) et datasets (9 attendus)
(Invoke-RestMethod -Uri http://localhost:3000/api/v1/models).count
(Invoke-RestMethod -Uri http://localhost:3000/api/v1/datasets).count

# Test de prévision réel
Invoke-RestMethod -Method Post `
  -Uri http://localhost:3000/api/v1/forecast `
  -ContentType "application/json" `
  -Body '{"target":"parc_internet","horizons":[1,2,4,8]}' | ConvertTo-Json -Depth 4
```

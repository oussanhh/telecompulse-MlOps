# TelecomPulse Morocco — Phase 5.7 Lot 2 : Remote DVC Google Drive

**Date :** 2026-12-10  
**Périmètre :** Finalisation du remote DVC Google Drive et test OAuth (`gdrive-storage`)  
**Statut global :** Remote configuré (`1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`) ✅ — Authentification OAuth non finalisée ⏳ — Connectivité distante non confirmée ⏳ — Transfert non effectué (`0` `dvc push`) ⏳

---

## 1. Versions et compatibilité

| Composant | Version installée | Statut |
|---|---|---|
| Python | 3.12.10 | ✅ Compatible |
| DVC | 3.55.2 | ✅ Compatible |
| dvc-gdrive | **3.0.1** (installé lors de cette phase) | ✅ Installé |
| pydrive2 | 1.21.3 (dépendance dvc-gdrive) | ✅ Installé |
| google-api-python-client | 2.204.0 | ✅ Installé |
| oauth2client | 4.1.3 | ✅ Installé |

**Compatibilité vérifiée :** `dvc-gdrive 3.0.1` est la version stable la plus récente compatible avec `DVC 3.55.2`. La classe `GDriveFileSystem` est importable sans erreur. Aucun conflit critique avec les bibliothèques existantes du projet (mlflow, fastapi, shap, etc.) — les conflits pip reportés concernent des versions transitives mineures (click, cryptography) et n'affectent pas le fonctionnement.

**Core imports vérifiés après installation :**
```
mlflow, fastapi, pandas, shap, sklearn → all core imports OK
GDriveFileSystem importable OK
```

---

## 2. État DVC avant configuration

**Fichiers `.dvc` existants (9) :**
```
data/raw/arpm_facture.xlsx.dvc
data/raw/indicateurs_qos.xlsx.dvc
data/raw/parc_internet.xlsx.dvc
data/raw/parc_mobile.xlsx.dvc
data/raw/plaintes.xlsx.dvc
data/raw/portabilite_mobile.xlsx.dvc
data/raw/telephonie_fixe.xlsx.dvc
data/raw/trafic_voix_sms.xlsx.dvc
data/raw/usage_moyen.xlsx.dvc
```

**État DVC avant configuration :**
```
Data and pipelines are up to date.
```
Tous les fichiers sont présents localement. Aucune modification, suppression ou réentraînement.

**`.dvc/config` avant cette phase :**
```ini
[core]
    autostage = true
```

---

## 3. Configuration effectuée

### 3.1. Remote configuré (`gdrive-storage`)

`.dvc/config` vérifié après remplacement du placeholder par le Folder ID réel **`1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`** :
```ini
[core]
    autostage = true
    remote = gdrive-storage
['remote "gdrive-storage"']
    url = gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S
    gdrive_acknowledge_abuse = true
    gdrive_use_service_account = false
```

- `gdrive-storage` est confirmé comme remote par défaut (`[core] remote = gdrive-storage`).
- Les 9 pointeurs `data/raw/*.xlsx.dvc` n’ont subi aucune modification (`git diff -- data/raw/*.dvc` vide).

### 3.2. Paramètres choisis

| Paramètre | Valeur | Justification |
|---|---|---|
| `gdrive_use_service_account` | `false` | Authentification OAuth utilisateur standard — pas de compte de service Google Cloud payant |
| `gdrive_acknowledge_abuse` | `true` | Évite les blocages sur les fichiers non-vérifiés par Google Drive |
| Niveau de confidentialité Drive | Privé (jamais public) | Données officielles ANRT dans un dossier personnel |

---

## 4. Sécurité

### 4.1. Ce qui est exclu de Git

**`.dvc/.gitignore` (mis à jour) :**
```
/config.local
/cache
/tmp/gdrive-user-credentials.json
/tmp/*.json
```

**`.gitignore` racine (section DVC mise à jour) :**
```
# DVC
.dvc/cache/
.dvc/tmp/
# OAuth tokens et credentials Google — NEVER commit
.dvc/tmp/gdrive-user-credentials.json
*gdrive*credentials*.json
*service_account*.json
*client_secret*.json
```

### 4.2. Ce qui est commité

- `.dvc/config` : contient l'URL du remote avec l'ID du dossier Drive — **ne contient aucun token, aucun secret**.
- `.dvc/.gitignore` : protège les fichiers d'authentification.
- Les 9 fichiers `*.dvc` : pointeurs de hash MD5 (pas de données).

### 4.3. Ce qui n'est JAMAIS commité

| Fichier | Localisation | Raison |
|---|---|---|
| `gdrive-user-credentials.json` | `.dvc/tmp/` | Token OAuth personnel |
| `client_secret*.json` | Partout | Identifiants OAuth Google |
| `service_account*.json` | Partout | Clé de compte de service |
| `.env` | Racine | Variables d'environnement |

> **Note :** Les identifiants OAuth sont stockés hors Git par `PyDrive2` / `dvc-gdrive` (dans `%LOCALAPPDATA%\pydrive2fs\Cache\<client_id>\default.json` par défaut sous Windows, ou dans `.dvc/tmp/gdrive-user-credentials.json` si configuré via `gdrive_user_credentials_file`). Les deux emplacements sont hors suivi Git.
> **Correction importante (`DVC 3.55.2`) :** La commande `dvc pull --dry-run` n’existe pas dans `DVC 3.55.2` (`dvc pull --help` ne propose pas `--dry-run`). La commande non destructive adaptée pour tester la connectivité et déclencher l’OAuth en lecture seule est `.\venv\Scripts\dvc.exe status -c` (`--cloud`).

---

## 5. Taille des données

| Fichier | Taille |
|---|---|
| `arpm_facture.xlsx` | 11 437 octets (11 Ko) |
| `indicateurs_qos.xlsx` | 10 387 octets (10 Ko) |
| `parc_internet.xlsx` | 21 949 octets (21 Ko) |
| `parc_mobile.xlsx` | 19 681 octets (19 Ko) |
| `plaintes.xlsx` | 11 466 octets (11 Ko) |
| `portabilite_mobile.xlsx` | 11 185 octets (11 Ko) |
| `telephonie_fixe.xlsx` | 18 275 octets (18 Ko) |
| `trafic_voix_sms.xlsx` | 12 907 octets (13 Ko) |
| `usage_moyen.xlsx` | 11 961 octets (12 Ko) |
| **Total** | **129 248 octets ≈ 126 Ko** |

Ces 9 fichiers tiennent largement dans les 15 Go gratuits offerts par Google Drive. Le transfert initial ne prendra que quelques secondes.

---

## 6. État OAuth et résultat du test de connexion

| Étape | Statut | Détail observé |
|---|---|---|
| Configuration préparée (`.dvc/.gitignore`, `.gitignore`, `dvc-gdrive 3.0.1`) | ✅ Effectuée | Exclusions OAuth en place |
| Remote configuré (`gdrive-storage` → `gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`) | ✅ Effectuée | Vérifié via `dvc remote list` |
| Authentification OAuth testée | ⏳ Non finalisée | `dvc status -c -v` a lancé le navigateur sur le callback `http://localhost:8080/` sans validation complétée (`%LOCALAPPDATA%\pydrive2fs\Cache` vide) |
| Connectivité distante vérifiée | ❌ Non confirmée | Aucun jeton OAuth enregistré ; tâche annulée après `32m` d’attente du navigateur |
| Données transférées (`dvc push`) | ⏳ Non exécuté | Strictement bloqué en attente d’OAuth valide et d’autorisation explicite |
| Récupération isolée testée (`dvc pull`) | ⏳ Non exécutée | Dépend du `dvc push` initial |

### Diagnostic OAuth (`dvc-gdrive 3.0.1` / `PyDrive2 1.21.3`)

Analyse vérifiée dans `task-819.log`, les ports système et le code source installé (`dvc_gdrive/__init__.py`, `pydrive2/fs/spec.py`, `dvc/config_schema.py`) :

1. **Port de callback local (`http://localhost:8080/`) :** vérifié libre (`Get-NetTCPConnection -LocalPort 8080,8090` vide) — aucun conflit de port local avec Docker, Kind ou un autre service.
2. **Client OAuth utilisé :** en l’absence de `gdrive_client_id` et `gdrive_client_secret`, `dvc-gdrive 3.0.1` utilise automatiquement le client OAuth partagé par défaut (`DEFAULT_GDRIVE_CLIENT_ID = 710796635688-...`) et appelle `GoogleAuth.LocalWebserverAuth()` avec les scopes `drive` et `drive.appdata`.
3. **Cause du blocage :** aucun fichier de jeton n’a été écrit dans `%LOCALAPPDATA%\pydrive2fs\Cache\710796635688-...\default.json`, et `dvc status -c -v` est resté bloqué `32m27s` en attente du callback `localhost:8080`. Comme Google restreint/bloque l’accès des clients OAuth publics partagés non vérifiés de DVC (*« Cette application est bloquée »*), le navigateur ne redirige pas vers `localhost:8080` et aucun jeton n’est enregistré.
4. **Exclusions Git vérifiées (`git check-ignore -v`) :**
   - `.dvc/.gitignore:1:/config.local` → `.dvc/config.local` est **ignoré**.
   - `.gitignore:47:.dvc/tmp/` et `.dvc/.gitignore:3` → `.dvc/tmp/gdrive-user-credentials.json` est **ignoré**.

### Solution gratuite (OAuth personnel « Desktop app » sans facturation Google Cloud)

> **Important :** La création d’un projet Google Cloud avec écran de consentement OAuth en mode **Test** et un identifiant **Application de bureau (Desktop app)** est **100 % gratuite** et ne nécessite aucune carte bancaire ni compte de facturation.

1. Aller sur [Google Cloud Console](https://console.cloud.google.com/) avec le compte Google propriétaire du dossier `TelecomPulse-DVC` et créer un projet (ex. `TelecomPulse-DVC`).
2. Menu **APIs & Services → Library** : rechercher **Google Drive API** et cliquer **Enable**.
3. Menu **Google Auth Platform / OAuth consent screen** :
   - Type : **External** (sans demande de vérification publique).
   - Nom de l’application : `TelecomPulse-DVC`, e-mail support/développeur : votre e-mail Gmail.
   - **Étape critique (Audience / Test users) :** rester en mode **Testing** et ajouter explicitement votre adresse Gmail (ainsi que celles d’éventuels coéquipiers) dans **Test users** — sinon Google renverra `Error 403: access_denied`.
4. Menu **Clients / Credentials → + Create Credentials → OAuth client ID** :
   - **Application type :** `Desktop app` (Application de bureau).
   - Copier le `Client ID` et le `Client secret` générés (sans jamais les partager ni les commiter).

### Configuration locale sécurisée (`DVC 3.55.2` + `dvc-gdrive 3.0.1`)

Options exactes vérifiées dans `venv\Lib\site-packages\dvc\config_schema.py` (`gdrive_client_id`, `gdrive_client_secret`, `gdrive_user_credentials_file`) et `dvc remote modify --local` (qui écrit uniquement dans `.dvc/config.local`, jamais dans `.dvc/config`) :

```powershell
# À exécuter localement avec vos identifiants (ne jamais commiter)
.\venv\Scripts\dvc.exe remote modify --local gdrive-storage gdrive_client_id "<VOTRE_CLIENT_ID>"
.\venv\Scripts\dvc.exe remote modify --local gdrive-storage gdrive_client_secret "<VOTRE_CLIENT_SECRET>"
.\venv\Scripts\dvc.exe remote modify --local gdrive-storage gdrive_user_credentials_file ".dvc/tmp/gdrive-user-credentials.json"
```

Puis relancer le test de connectivité en lecture seule (aucun transfert) :

```powershell
.\venv\Scripts\dvc.exe status -c -v
```

---

## 7. Contrôles d'intégrité DVC & Git (exécutés après arrêt du test OAuth)

| Commande | Résultat vérifié |
|---|---|
| `.\venv\Scripts\dvc.exe remote list` | `gdrive-storage	gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S` |
| `.\venv\Scripts\dvc.exe status` | `Data and pipelines are up to date.` (les 9 datasets `.xlsx` locaux sont intacts, total `129 248` octets) |
| `git diff -- data/raw/*.dvc` | Vide (`0` modification sur les 9 pointeurs `.dvc`) |
| `git status --short` | `M .dvc/.gitignore`, `M .dvc/config` (+ modifications préexistantes des Lots 5/5.6/5.7-1), **0 fichier de secrets/tokens**, **0 commit**, **0 push** |

---

## 8. Actions restantes et verdict

### Ce qui reste à faire (dans l'ordre)

1. **Créer l'OAuth Client ID « Desktop app » gratuit et configurer `.dvc/config.local` :**
   Suivre la procédure Google Cloud Console ci-dessus (avec votre e-mail ajouté dans **Test users**), exécuter les 3 commandes `.\venv\Scripts\dvc.exe remote modify --local gdrive-storage ...`, puis tester la lecture seule :
   ```powershell
   .\venv\Scripts\dvc.exe status -c -v
   ```
   *(Ou m'indiquer dès que `.dvc/config.local` est rempli afin que je vérifie `git check-ignore` / `dvc status -c -v` sans afficher aucun secret.)*
2. **Mettre à jour `README.md` (hygiène doc mineure) :** remplacer `dvc pull --dry-run` (non supporté en DVC 3.55.2) par `dvc status -c`, ainsi que `PLACEHOLDER_FOLDER_ID` / la note sur `dvc-gdrive` hors `requirements.txt`.
3. **Premier transfert (uniquement après votre autorisation explicite) :**
   ```powershell
   .\venv\Scripts\dvc.exe push
   ```
   Volume estimé : `9` fichiers, `129 248` octets (`≈ 126 Ko`).
4. **Scénario de reproductibilité isolé (après `dvc push`) :** tester `dvc pull` dans un clone ou répertoire temporaire isolé sans toucher aux données locales ni aux volumes Docker/Kind, puis comparer les empreintes MD5 et `dvc status`.

### Commandes de référence (DVC 3.55.2)

```powershell
# Vérifier l'état local vs cache DVC
.\venv\Scripts\dvc.exe status

# Tester la connectivité et l'état du remote en lecture seule (et déclencher OAuth)
.\venv\Scripts\dvc.exe status -c

# Lister les remotes configurés
.\venv\Scripts\dvc.exe remote list

# Récupérer les données depuis Drive (après dvc push effectué)
.\venv\Scripts\dvc.exe pull

# Envoyer les données vers Drive (membres autorisés uniquement, après autorisation)
.\venv\Scripts\dvc.exe push

# Voir la configuration actuelle
Get-Content .dvc\config
```

### Limites du stockage Google Drive

- Dépend d’un compte Google personnel et de l’espace disponible (15 Go gratuits — `126 Ko` utilisés ici).
- Soumis aux limites d’API Google Drive et aux politiques de vérification des clients OAuth partagés (pouvant imposer un `Client ID` OAuth personnel via `.dvc/config.local`).
- Adapté à un projet académique ; ne remplace pas un stockage objet d’entreprise (S3/GCS/MinIO) en CI automatisée sans compte de service.

### Verdict

**VALIDÉ AVEC RÉSERVES (CONFIGURATION FINALISÉE — REMOTE NON ENCORE OPÉRATIONNEL)**

- **Configuration préparée & Folder ID renseigné :** ✅ (`gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S` dans `.dvc/config`, exclusions `.gitignore` / `.dvc/.gitignore` en place, 9 datasets et `.dvc` intacts).
- **Authentification testée, transfert (`dvc push`) et récupération (`dvc pull`) :** ❌ **Non encore validés** faute de finalisation de la connexion OAuth dans le navigateur. Le remote ne peut donc pas être déclaré opérationnel tant que `dvc status -c`, `dvc push` (sur autorisation explicite) et un `dvc pull` isolé n'ont pas réussi.

---

## 9. Résumé des fichiers suivis ou impactés

| Fichier | État Git | Raison |
|---|---|---|
| `.dvc/config` | `M` (suivi, non commité) | Remote `gdrive-storage` configuré avec `gdrive://1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S` |
| `.dvc/.gitignore` | `M` (suivi, non commité) | Protection des tokens OAuth locaux |
| `.gitignore` | `M` (suivi, non commité) | Protection des credentials Google (`*client_secret*.json`, `*service_account*.json`, `*gdrive*credentials*.json`) |
| `venv/` (`dvc-gdrive 3.0.1`, `PyDrive2 1.21.3`) | Ignoré (hors Git) | Plugin DVC Google Drive |
| `docs/PHASE_5_7_LOT2_REPORT.md` | `??` (non suivi) | Ce rapport mis à jour |

**Fichiers strictement intacts :** les 9 fichiers bruts `data/raw/*.xlsx`, les 9 pointeurs `data/raw/*.xlsx.dvc`, les modèles MLflow, le code applicatif, Dockerfiles/Compose, manifestes Kubernetes/Kind et `.env`.

---

*Rapport mis à jour pour TelecomPulse Morocco — Phase 5.7 Lot 2*  
*Données ANRT issues de data.gov.ma — Projet universitaire*

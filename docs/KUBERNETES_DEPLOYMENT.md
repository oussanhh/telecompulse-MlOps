# TelecomPulse Morocco — Déploiement Kubernetes avec Kind (Lot 5.4)

Ce guide explique comment déployer et valider **TelecomPulse Morocco** dans un cluster Kubernetes local **Kind** (`telecompulse-cluster`) sous Windows PowerShell, en réutilisant les images Docker des Lots 5.1 et 5.2 sans registre public.

---

## 1. Prérequis et installation de Kind sous Windows

Vérifier Docker Desktop et `kubectl` :

```powershell
docker --version
kubectl version --client
```

Installer Kind sous Windows avec `winget` :

```powershell
winget install -e --id Kubernetes.kind --accept-package-agreements --accept-source-agreements
```

Recharger le `PATH` (ou ouvrir un nouveau terminal PowerShell) et vérifier :

```powershell
kind version
```

---

## 2. Création du cluster Kind (chemins portables)

Le modèle [kind-config.yaml](../infrastructure/kubernetes/kind-config.yaml) configure le cluster `telecompulse-cluster` avec :
- **Port mapping** : `30080:30080` pour exposer le frontend Nginx sur `http://localhost:30080`.
- **Extra mounts dynamiques** : `${TELECOMPULSE_ROOT}/mlruns`, `${TELECOMPULSE_ROOT}/mlartifacts` et `${TELECOMPULSE_ROOT}/data` montés vers `/mnt/telecompulse/{mlruns,mlartifacts,data}` sur le nœud `control-plane` (en correspondance exacte avec [persistent-volume.yaml](../infrastructure/kubernetes/persistent-volume.yaml)).

Pour générer automatiquement la configuration Kind adaptée à votre répertoire local (depuis n’importe quel dossier courant) :

```powershell
.\infrastructure\kubernetes\deploy_kind.ps1 -GenerateConfigOnly
kind create cluster --name telecompulse-cluster --config infrastructure/kubernetes/.kind-config.generated.yaml
kubectl cluster-info
kubectl get nodes
kubectl get pods -A
```

---

## 3. Chargement des images Docker locales dans Kind

```powershell
kind load docker-image telecompulse-api:latest --name telecompulse-cluster
kind load docker-image telecompulse-frontend:latest --name telecompulse-cluster
```

Les déploiements utilisent `imagePullPolicy: IfNotPresent` afin de consommer directement les images chargées dans Kind.

---

## 4. Déploiement des manifestes (Kustomize) et Secret optionnel

Le fichier [secrets.example.yaml](../infrastructure/kubernetes/secrets.example.yaml) est un modèle documentaire **non appliqué** par [kustomization.yaml](../infrastructure/kubernetes/kustomization.yaml). Dans [api-deployment.yml](../infrastructure/kubernetes/api-deployment.yml), `secretRef: telecompulse-secrets` est configuré avec `optional: true` : le déploiement local fonctionne donc sans Secret.

Si vous souhaitez fournir des variables sensibles localement (sans les afficher dans les logs ni les commiter) :

```powershell
# Option A : création directe sans fichier versionné (depuis .env ou variable PowerShell)
kubectl create secret generic telecompulse-secrets `
  -n telecompulse `
  --from-env-file=.env `
  --dry-run=client -o yaml | kubectl apply -f -

# Option B : copier secrets.example.yaml vers infrastructure/kubernetes/secrets.yaml (ignoré par Git)
# puis déployer avec deploy_kind.ps1 qui l'applique automatiquement s'il existe.
```

Déployer les manifestes Kustomize :

```powershell
kubectl apply -k infrastructure/kubernetes
```

Ou exécuter le script tout-en-un (génération config Kind + création cluster + chargement images + `kubectl apply -k` + Secret local optionnel) :

```powershell
.\infrastructure\kubernetes\deploy_kind.ps1
```

---

## 5. Vérification du déploiement et des PVC

```powershell
kubectl get all,pvc,pv,cm -n telecompulse
kubectl get pvc,pv -n telecompulse
kubectl wait --for=condition=available --timeout=300s deployment/telecompulse-api -n telecompulse
kubectl wait --for=condition=available --timeout=300s deployment/telecompulse-frontend -n telecompulse
```

---

## 6. Accès depuis le navigateur Windows et diagnostics HTTP

- **Frontend Web (React/Vite via Nginx)** : http://localhost:30080
- **Healthcheck API (via Nginx)** : http://localhost:30080/health
- **Swagger / OpenAPI (via Nginx)** : http://localhost:30080/docs et http://localhost:30080/openapi.json

Tests rapides PowerShell :

```powershell
Invoke-RestMethod -Uri http://localhost:30080/health | ConvertTo-Json
(Invoke-RestMethod -Uri http://localhost:30080/api/v1/models).count
(Invoke-RestMethod -Uri http://localhost:30080/api/v1/datasets).count
Invoke-RestMethod -Method Post `
  -Uri http://localhost:30080/api/v1/forecast `
  -ContentType "application/json" `
  -Body '{"target":"parc_internet","horizons":[1,2,4,8]}' | ConvertTo-Json -Depth 4
```

---

## 7. Logs, redémarrage et résilience

```powershell
# Consulter les logs
kubectl logs -f deployment/telecompulse-api -n telecompulse
kubectl logs -f deployment/telecompulse-frontend -n telecompulse

# Redémarrer un déploiement (rolling restart)
kubectl rollout restart deployment/telecompulse-api -n telecompulse
kubectl rollout status deployment/telecompulse-api -n telecompulse

# Décrire un pod et vérifier les événements / sondes
kubectl describe pod -l app=telecompulse-api -n telecompulse
```

---

## 8. Stockage local Kind, sauvegarde et restauration

- Les `PersistentVolume` (`telecompulse-mlruns-pv`, `telecompulse-mlartifacts-pv`, `telecompulse-data-pv`) utilisent `storageClassName: manual`, `persistentVolumeReclaimPolicy: Retain` et `hostPath` pointant sur `/mnt/telecompulse/...` (montés depuis l’hôte Windows via `extraMounts`).
- **Limite du stockage local Kind** : adapté au développement et à un nœud unique (`ReadWriteOnce`) ; en production multi-nœuds, il faut un `StorageClass` distribué ou un serveur MLflow + base PostgreSQL dédiée.
- **Sauvegarde et restauration** : utilisez les scripts transactionnels du Lot 5.3 documentés dans [BACKUP_RESTORE.md](BACKUP_RESTORE.md) :

```powershell
# Créer une sauvegarde vérifiée
venv\Scripts\python.exe scripts/backup/backup.py

# Lister les sauvegardes
venv\Scripts\python.exe scripts/backup/backup.py --list
```

---

## 9. Suppression des ressources

```powershell
# Supprimer uniquement les ressources applicatives (conserve le cluster Kind et les données hôtes)
kubectl delete -k infrastructure/kubernetes

# Supprimer complètement le cluster Kind (les données sur l'hôte dans mlruns/, mlartifacts/, data/ restent intactes)
kind delete cluster --name telecompulse-cluster
```

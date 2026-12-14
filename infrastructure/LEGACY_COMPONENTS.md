# Composants d’infrastructure Legacy / Futurs

Les fichiers suivants proviennent du squelette initial d’architecture (Phases 1–3) et **ne sont pas utilisés** dans les déploiements actifs validés aux Lots 5.1–5.4 :

- `infrastructure/docker/Dockerfile.mlflow`
- `infrastructure/docker/Dockerfile.prefect`
- `infrastructure/kubernetes/mlflow-deployment.yml`
- `infrastructure/kubernetes/mlflow-service.yml`
- `infrastructure/kubernetes/prefect-deployment.yml`
- `infrastructure/kubernetes/prefect-service.yml`

## Pourquoi sont-ils conservés ?
- Ils servent de base de départ si un serveur **MLflow** distant ou un serveur/worker **Prefect** conteneurisé doit être déployé ultérieurement.
- En l’état, les manifestes Kubernetes legacy utilisent `emptyDir: {}` et des noms d’images non construits (`telecompulse/mlflow:latest`, `telecompulse/prefect:latest`).

## Exclusion du déploiement actif
- **Docker Compose :** [docker-compose.yml](../docker-compose.yml) orchestre uniquement `api` et `frontend`.
- **Kubernetes / Kind :** [kustomization.yaml](kubernetes/kustomization.yaml) exclut explicitement ces 4 fichiers `.yml`. Utilisez uniquement `kubectl apply -k infrastructure/kubernetes` (ne pas exécuter `kubectl apply -f infrastructure/kubernetes/`).

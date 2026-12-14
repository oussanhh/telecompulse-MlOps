# Audit académique final — TelecomPulse Morocco

**Date :** 12 décembre 2026  
**Mode :** Audit des implémentations et artefacts existants, puis diagnostic DVC en lecture seule. Aucun entraînement ni test de code, installation, modification des données/modèles/configuration DVC, commit ou push n'a été effectué.
**Périmètre :** Vérification du dépôt courant, des rapports de validation existants, des artefacts locaux et des implémentations présentes.

## 1. Verdict global

**Projet terminé avec réserves mineures.**

TelecomPulse Morocco est une plateforme académique substantiellement complète : données ANRT préparées, trois séries modélisées sur plusieurs horizons, baselines comparées, MLflow Tracking et Registry présents, Prefect implémenté, SHAP/LIME et Model Cards générés, API FastAPI, frontend React, Docker Compose, Kubernetes/Kind, tests et CI disponibles.

L'objectif peut être considéré comme atteint techniquement et la soutenance peut être préparée sans nouveau cycle de développement fonctionnel. Deux opérations de livraison restent toutefois indispensables avant remise : consolider Git (commits des travaux encore modifiés/non suivis) et terminer la configuration OAuth personnalisée puis vérifier le remote DVC. Aucun `dvc push` n'a été lancé.

## 2. Conformité pédagogique TP1 à TP10

| TP | Compétence / technologie | Statut | Preuves réelles | Évaluation |
|---|---|---|---|---|
| TP1 | Python, Git, Scikit-learn | **VALIDÉ** | [ml/preprocessing/anrt_parser.py](../ml/preprocessing/anrt_parser.py), [ml/preprocessing/data_pipeline.py](../ml/preprocessing/data_pipeline.py), [ml/training/train.py](../ml/training/train.py), [params.yaml](../params.yaml) | Préparation ANRT, feature engineering, baselines, Ridge, RandomForest et validation chronologique clairement implémentés. |
| TP2 | MLflow Tracking | **VALIDÉ** | [ml/training/train.py](../ml/training/train.py), [ml/training/mlflow_config.py](../ml/training/mlflow_config.py), [mlruns/mlflow.db](../mlruns/mlflow.db) | Les exécutions, paramètres, métriques, tags et artefacts sont enregistrés. SQLite contient actuellement 11 modèles enregistrés et des versions/artifacts vérifiables. |
| TP3 | DVC, Git | **PARTIELLEMENT VALIDÉ** | [.dvc/config](../.dvc/config), neuf pointeurs [data/raw/](../data/raw/), cache local PyDrive2 absent | Les pointeurs et les données locales existent; `dvc status` local a déjà rapporté les données/pipelines à jour. Le remote conserve le Folder ID attendu, mais aucun client OAuth personnalisé ni jeton local n'est configuré. Le contrôle distant n'a pas abouti car l'application OAuth par défaut de DVC est bloquée par Google (voir [diagnostic OAuth](#diagnostic-oauth-google-drive)). |
| TP4 | FLAML, XGBoost | **VALIDÉ** | [ml/training/train.py](../ml/training/train.py), [requirements.txt](../requirements.txt), [data/reports/training_report.json](../data/reports/training_report.json) | FLAML, XGBoost et les modèles candidats sont réellement entraînés et comparés aux baselines sur validation puis test. |
| TP5 | MLflow Registry, SQLite | **VALIDÉ** | [ml/training/train.py](../ml/training/train.py), [backend/app/services/mlflow_service.py](../backend/app/services/mlflow_service.py), [backend/app/ml/model_loader.py](../backend/app/ml/model_loader.py) | 11 modèles enregistrés selon la base SQLite réelle. Le tag `selected_model` permet de retrouver le meilleur modèle choisi sur validation. |
| TP6 | Prefect, GitHub Actions | **VALIDÉ** | [pipelines/prefect/flows.py](../pipelines/prefect/flows.py), [pipelines/prefect/tasks.py](../pipelines/prefect/tasks.py), [pipelines/prefect/telecom_pipeline.py](../pipelines/prefect/telecom_pipeline.py), [.github/workflows/ci.yml](../.github/workflows/ci.yml) | Trois flows/suites de tâches, tâches décorées et un workflow backend/frontend sont présents. Le workflow couvre actuellement pytest, Vitest et build Vite. |
| TP7 | SHAP, LIME, Model Card | **VALIDÉ** | [ml/explainability/explainer.py](../ml/explainability/explainer.py), [ml/explainability/model_card.py](../ml/explainability/model_card.py), [data/reports/explanations/](../data/reports/explanations/), [docs/](../docs/) | SHAP global/local, LIME local et 11 Model Cards sont présents, avec limitations/usage hors périmètre. |
| TP8 | Docker, Kubernetes, Kind | **VALIDÉ** | [docker-compose.yml](../docker-compose.yml), [infrastructure/docker/Dockerfile.api](../infrastructure/docker/Dockerfile.api), [frontend/web/Dockerfile](../frontend/web/Dockerfile), [infrastructure/kubernetes/](../infrastructure/kubernetes/) | Compose et manifestes Kind sont complets. Les rapports existants documentent des validations Compose/Kind réelles avec 11 modèles et 9 datasets. |
| TP9 | FastAPI, Uvicorn, Requests | **VALIDÉ** | [backend/app/main.py](../backend/app/main.py), [backend/app/api/v1/routes.py](../backend/app/api/v1/routes.py), [backend/app/services/prediction_service.py](../backend/app/services/prediction_service.py), [frontend/web/src/services/api.js](../frontend/web/src/services/api.js) | FastAPI expose health, datasets, indicateurs, Registry, expérimentations, métriques, prévisions et explications. Uvicorn sert l'application dans Docker; le frontend utilise HTTP pour l'ensemble des données. |
| TP10 | Django, Flask, React Native, Expo ou Flutter | **NON APPLICABLE** | [frontend/web/](../frontend/web/) | React/Vite est un choix d'application web cohérent avec l'alternative de développement d'interface du programme. Aucun Django/Flask/React Native/Expo/Flutter n'est nécessaire. L'ancien squelette Expo est conservé hors périmètre fonctionnel. |

## 3. Complétude des fonctionnalités

| Élément | État | Commentaire |
|---|---|---|
| Collecte/préparation ANRT | **Terminé** | 9 jeux bruts, 9 pointeurs DVC, parsing, tidy CSV et rapports qualité. |
| Qualité/cohérence des données | **Terminé** | Audit explicite; QoS séparée à 9 observations annuelles, manquants/outliers distingués. |
| Analyse exploratoire | **Terminé** | Dashboard API/frontend, séries et rapport d'audit. |
| Feature engineering | **Terminé** | Lags 1/2/3/4/8, tendance, trimestre, année et normalisation. |
| Entraînement | **Terminé** | Trois cibles, approches directes h1/h2/h4/h8 selon disponibilité. |
| Comparaison aux baselines | **Terminé** | NaiveLast, NaiveSeasonal, LinearTrend comparés avec Ridge, RandomForest, XGBoost et FLAML. |
| Évaluation sans fuite | **Terminé** | Split chronologique train/val/test et sélection sur la MAE validation uniquement. |
| Tracking MLflow | **Terminé** | Runs, paramètres, tags, métriques et artefacts présents. |
| Registry | **Terminé** | 11 modèles enregistrés dans le SQLite local. |
| Pipeline Prefect | **Terminé** | Flows, tâches, déploiement local et pipeline combiné présents. |
| SHAP/LIME | **Terminé** | SHAP global/local et LIME local implémentés avec avertissements non causaux. |
| Model Cards | **Terminé** | 11 fiches présentes dans `docs/`. |
| API FastAPI | **Terminé** | Routes, schémas Pydantic, healthcheck et documentation OpenAPI. |
| Interface React | **Terminé** | Dashboard, indicateurs, QoS, modèles, prévisions et explications. |
| Communication frontend/backend | **Terminé** | Client API relatif compatible Nginx reverse proxy. |
| Docker Compose | **Terminé** | Backend/frontend, volumes, réseau et healthchecks configurés. |
| Kubernetes Kind | **Terminé** | Namespace, services, déploiements, volumes et script de génération présents. |
| Tests backend | **Terminé** | Suites unitaires/intégration et scripts isolés de backup/restore/Model Cards présents. |
| Tests frontend | **Terminé** | Vitest couvre dashboard, indicateurs, QoS, Registry et prévision/explications. |
| CI GitHub Actions | **Terminé** | Jobs backend Python 3.12 et frontend Node 20 (tests/build). |
| DVC/reproductibilité | **Partiel** | Pointeurs et données locales présents; l'accès au remote reste bloqué par l'OAuth par défaut. Aucun jeton n'est enregistré et le test distant n'a pas réussi. |
| Documentation/lancement | **Terminé** | README principal, guide de démonstration, Docker, Kubernetes, backup/restore et Model Cards présents. |

Éléments indispensables à la livraison : 1 à 9, 11 à 16, 17 à 21 selon les ressources accessibles au jury, avec priorité sur Git propre, modèle registry local, Docker Compose et documentation.

## 4. Technologies étudiées mais non utilisées

- Django : inutile, puisque FastAPI est déjà une technologie moderne adaptée au service ML.
- Flask : non retenu afin d'éviter une seconde API Python redondante.
- React Native, Expo, Flutter : Expo reste uniquement un squelette historique et n'est pas utilisé dans l'application livrée. React/Vite constitue une interface web cohérente.
- Un service MLflow ou Prefect séparé dans Docker Compose : non obligatoire pour le livrable actuel; les données MLflow sont persistées localement et les interfaces de démonstration peuvent être démarrées par script.
- Kubernetes pour tous les composants : les manifestes legacy MLflow/Prefect ne sont pas utilisés par le kustomization actif. Les composants livrés sont API, frontend et persistance.

## 5. Défauts bloquants éventuels

### Bloquants potentiels de remise

1. **Git non consolidé** : l'arbre contient des modifications et de nombreux fichiers Phase 5 non suivis. Une archive locale peut fonctionner, mais un clone Git sans commit ne reproduit pas cette livraison.
2. **OAuth DVC bloqué** : le remote GDrive est configuré, mais `.dvc/config.local` et le cache PyDrive2 attendu sont absents. DVC utilise donc son application OAuth par défaut, que Google bloque. `dvc status -c -v` n'a pas confirmé l'accès au dossier; aucun `dvc push` ni `dvc pull` n'a été effectué.
3. **Clonage neuf non démontré** : aucun test de bout en bout depuis un clone vierge n'est documenté comme réussi. Une reproduction dépend encore des données locales, du registre MLflow et des images Docker locales.

### Défauts non bloquants pour la soutenance

- `.kind-config.generated.yaml` contient des chemins absolus du poste actuel, mais il est ignoré et régénéré depuis le template.
- Le README couvre les deux modes d'exécution.
- Le frontend web possède plusieurs tests mais sa couverture reste moins large que celle du backend.
- Certains rapports historiques mentionnent une ancienne absence de README ou des valeurs de compte MLflow obsolètes; les fichiers actuellement présents doivent faire foi.
- Les implémentations legacy Expo et les manifestes Docker/Prefect legacy peuvent créer une confusion. Ils sont hors du chemin actif.

### Diagnostic OAuth Google Drive

**Constats locaux vérifiés sans afficher de secrets :**

- `.dvc/config` pointe toujours vers le remote `gdrive-storage`, conserve le Folder ID `1RZRYOX6fFrwARGZzpWm8aVQsYegZmD4S`, et indique `gdrive_use_service_account=false`.
- `dvc remote list` reconnaît bien `gdrive-storage` avec ce Folder ID. L'environnement local contient DVC `3.55.2`, `dvc-gdrive` `3.0.1` et PyDrive2 `1.21.3`; la configuration personnalisée prend en charge `gdrive_client_id` et `gdrive_client_secret` en local.
- `.dvc/config.local` est absent; aucun `gdrive_client_id` ou `gdrive_client_secret` personnalisé n'est configuré.
- Le cache attendu `%LOCALAPPDATA%\pydrive2fs\Cache\<client-id>\default.json` ne contient aucun fichier. Aucun jeton PyDrive2 local n'a donc été vérifié ou enregistré.
- Une première tentative a rencontré un verrou DVC détenu par des processus `dvc status` antérieurs; après leur arrêt ciblé, la tentative suivante a ouvert le flux OAuth. L'utilisateur rapporte l'écran Google « Cette appli est bloquée ». Le contrôle distant n'a pas atteint de résultat de synchronisation exploitable.
- Le statut de l'écran de consentement Google Cloud, l'activation réelle de Drive API et la correspondance d'un couple ID/secret ne sont pas vérifiables depuis ce dépôt. Aucun identifiant ni secret n'a été affiché.

**Cause étayée :** DVC précise dans sa documentation Google Drive que son application OAuth par défaut est bloquée par Google et recommande un projet Google Cloud personnalisé. L'incident public DVC [#10516](https://github.com/treeverse/dvc/issues/10516) décrit le même message et recommande cette approche. Cela concorde avec l'absence de client personnalisé local; ce n'est pas une preuve d'une erreur dans les pointeurs DVC ni d'un problème de compte utilisateur.

**Correction légitime à effectuer par le propriétaire dans Google Cloud Console (sans contourner l'écran de sécurité) :**

1. Sélectionner/créer le projet Cloud réservé à ce remote et vérifier que **Google Drive API** y est activée.
2. Configurer l'écran de consentement avec le bon type d'audience. Pour usage personnel en mode **Testing**, ajouter l'adresse Gmail du propriétaire lui-même dans **Test users**. Ne pas tenter de passer outre un blocage Google; si l'application doit être publiée à d'autres utilisateurs, suivre la procédure officielle de vérification OAuth et des scopes restreints.
3. Créer un client OAuth **Desktop app** dans ce même projet et utiliser ensemble le client ID et le client secret associés à ce client. Un ID et un secret issus de projets/clients différents ne constituent pas une configuration valide. Ne jamais envoyer ces valeurs dans le chat.
4. Vérifier la liste de scopes prévue par la documentation DVC : `https://www.googleapis.com/auth/drive` et `https://www.googleapis.com/auth/drive.appdata`. Le scope `drive` donne un accès étendu et est classé restreint par Google; ne pas le remplacer par un scope plus faible sans preuve que DVC fonctionne avec celui-ci.
5. Après validation, enregistrer les deux valeurs uniquement dans la configuration locale ignorée par Git, avec `dvc remote modify --local gdrive-storage gdrive_client_id ...` et `dvc remote modify --local gdrive-storage gdrive_client_secret ...`. Ne pas activer un compte de service pour ce flux OAuth interactif.
6. Renouveler ensuite l'autorisation PyDrive2 dans le navigateur en choisissant soi-même le compte Google ajouté comme testeur. Le cache par défaut est sous `%LOCALAPPDATA%\pydrive2fs\Cache\<client-id>\default.json`; le garder hors Git et ne jamais en afficher le contenu.
7. Relancer `dvc status -c -v` seulement après configuration, puis vérifier un résultat de lecture distante pour le Folder ID configuré. Cette vérification ne transfère aucun contenu; ne lancer `dvc push` ou `dvc pull` qu'après autorisation explicite.

Références : [documentation DVC — Google Drive](https://doc.dvc.org/user-guide/data-management/remote-storage/google-drive), [issue DVC #10516](https://github.com/treeverse/dvc/issues/10516), [documentation Google — scopes Drive](https://developers.google.com/identity/protocols/oauth2/scopes#drive).

## 6. Améliorations facultatives non nécessaires à la livraison

- Ajouter une limite de ressources à Docker Compose.
- Réduire l'image backend en séparant les dépendances serving et entraînement.
- Ajouter des tests E2E Playwright sur les principaux écrans.
- Ajouter des tests de matrice CI pour Linux/Windows ou de cache Docker.
- Ajouter une réinitialisation/explication des valeurs manuelles dans l'interface.
- Ajout de réentraîner avec rolling-origin ou rebond `walk-forward`, mais ceci nécessiterait un nouveau cycle académique.
- Transformer les fichiers Kind en template portable entièrement documenté; le mécanisme actuel est déjà fonctionnel.

## 7. Note académique indicative : 86/100

| Critère | Note | Justification |
|---|---:|---|
| Problématique et pertinence des données | 9/10 | Objectif métier clair, données ANRT/open data réelles, QoS limitée à l'usage descriptif. -1 point pour l'absence de données exogènes et la difficulté de généraliser une courte série. |
| Data Engineering et préparation | 9/10 | Parsing transposé, audit qualité, tidy/interim/processed, lags et splits chronologiques démontrés. -1 point pour la reproductibilité DVC à valider sur un nouveau poste. |
| Machine Learning et évaluation | 13/15 | Trois cibles, horizons multiples, baselines, 4 familles ML/AutoML et métriques pertinentes. -2 points pour tests très courts (plaintes h4) et absence d'évaluation walk-forward indépendante. |
| MLOps et gestion des modèles | 12/15 | MLflow Tracking/Registry, 11 versions actives, tags de sélection, Prefect, backup/restore. -3 points pour Git non consolidé et remote DVC OAuth/push non prouvé. |
| Explicabilité et auditabilité | 9/10 | SHAP global/local, LIME local, Model Cards et avertissements non causaux. -1 point pour la couverture explicative dépendante du type de modèle. |
| API et application | 9/10 | FastAPI et React cohérents, Swagger, proxy Nginx, gestion HTTP et pages complètes. -1 point pour une couverture E2E réelle encore limitée. |
| Docker et Kubernetes | 14/15 | Compose complet, images multi-stage, non-root, healthchecks, Kind/PV/PVC/NodePort vérifiés dans les rapports existants. -1 point pour reproductibilité du cluster sur poste neuf et absence de registry d'images. |
| Tests, CI et reproductibilité | 7/10 | Tests backend/frontend et CI présents. -3 points pour état Git non nettoyé, remote DVC non vérifié et manque de preuve d'un clone entièrement vierge. |
| Documentation et démonstration | 4/5 | README, guide de soutenance, procédures Docker/Kubernetes/backup et rapports détaillés. -1 point pour certaines données historiques/redondances dans les anciens rapports. |
| **Total** | **86/100** | **Terminé avec réserves mineures** |

## 8. Preuves techniques

- **Données et audit** : [data/reports/DATA_AUDIT.md](../data/reports/DATA_AUDIT.md), [data/reports/audit_report.json](../data/reports/audit_report.json), [data/reports/pipeline_summary.json](../data/reports/pipeline_summary.json).
- **Pipeline ML** : [ml/preprocessing/data_pipeline.py](../ml/preprocessing/data_pipeline.py), [ml/training/train.py](../ml/training/train.py), [ml/evaluation/metrics.py](../ml/evaluation/metrics.py).
- **Comparaison** : [data/reports/training_report.json](../data/reports/training_report.json), [data/reports/model_comparison.csv](../data/reports/model_comparison.csv).
- **MLflow** : [mlruns/mlflow.db](../mlruns/mlflow.db), [ml/training/mlflow_config.py](../ml/training/mlflow_config.py).
- **DVC** : [.dvc/config](../.dvc/config), [data/raw/](../data/raw/), [diagnostic OAuth Google Drive](#diagnostic-oauth-google-drive).
- **Prefect** : [pipelines/prefect/](../pipelines/prefect/).
- **Explicabilité/Model Cards** : [ml/explainability/explainer.py](../ml/explainability/explainer.py), [ml/explainability/model_card.py](../ml/explainability/model_card.py), [docs/MODEL_CARD_parc_internet_h1.md](../docs/MODEL_CARD_parc_internet_h1.md).
- **API** : [backend/app/main.py](../backend/app/main.py), [backend/app/api/v1/routes.py](../backend/app/api/v1/routes.py).
- **Frontend** : [frontend/web/src/App.jsx](../frontend/web/src/App.jsx), [frontend/web/src/services/api.js](../frontend/web/src/services/api.js), [frontend/web/src/test/App.test.jsx](../frontend/web/src/test/App.test.jsx).
- **Docker** : [docker-compose.yml](../docker-compose.yml), [infrastructure/docker/Dockerfile.api](../infrastructure/docker/Dockerfile.api).
- **Kubernetes** : [infrastructure/kubernetes/kustomization.yaml](../infrastructure/kubernetes/kustomization.yaml), [docs/KUBERNETES_DEPLOYMENT.md](../docs/KUBERNETES_DEPLOYMENT.md).
- **CI** : [.github/workflows/ci.yml](../.github/workflows/ci.yml).
- **Tests** : [backend/tests/](../backend/tests/), [frontend/web/src/test/](../frontend/web/src/test/).
- **Démonstration** : [README.md](../README.md), [docs/GUIDE_DEMONSTRATION.md](../docs/GUIDE_DEMONSTRATION.md), [scripts/start_demo.ps1](../scripts/start_demo.ps1).
- **Rapports de validation existants** : [docs/PHASE_5_5_FINAL_AUDIT.md](../docs/PHASE_5_5_FINAL_AUDIT.md), [docs/PHASE_5_9_REPORT.md](../docs/PHASE_5_9_REPORT.md).

## 9. Questions techniques probables du professeur

1. Pourquoi utiliser un modèle direct par horizon plutôt qu'une prévision récursive ?
2. Comment garantit-on qu'aucune donnée future n'entre dans le train ou la validation ?
3. Pourquoi choisir MAE comme critère principal plutôt que RMSE ou sMAPE ?
4. Que signifie sMAPE ici et pourquoi est-il utile avec des unités variables ?
5. Pourquoi Ridge/LinearTrend peuvent-ils battre XGBoost/FLAML sur certaines séries ?
6. Les 8 points de validation des séries Internet/Mobile sont-ils suffisants pour comparer les modèles ?
7. Pourquoi les plaintes ne proposent-elles que h1/h2/h4 ?
8. Quelle est la différence entre une prédiction ancrée sur T3-2026 et une prévision récursive ?
9. Comment les features sont-elles reconstruites exactement à l'identique entre entraînement et API ?
10. Pourquoi MLflow Registry contient-il plusieurs versions et comment le modèle actif est-il choisi ?
11. Quelles preuves permettent de confirmer que SHAP/LIME n'ont pas une interprétation causale ?
12. Pourquoi la QoS n'est-elle pas modélisée ?
13. Quelle est la limite des données trimestrielles agrégées sans informations par opérateur ?
14. Comment Docker Compose et Kubernetes partagent-ils le store MLflow et les données ?
15. Pourquoi MLflow utilise-t-il SQLite plutôt qu'un serveur PostgreSQL/MySQL ?
16. Pourquoi Prefect est-il présent alors que Compose ne déclare pas de service Prefect ?
17. Quelle est la différence entre `dvc status` local et `dvc status -c` distant ?
18. Que se passe-t-il si une nouvelle machine récupère les pointeurs mais pas les fichiers XLSX ?
19. Comment la sauvegarde transactionnelle protège-t-elle SQLite et les artefacts ?
20. Que fait la CI si les données brutes ou MLflow sont absents ?
21. Quelle est la matrice train/validation/test exacte pour chaque cible/horizon ?
22. Quels risques sont liés aux ruptures structurelles, aux chocs et aux changements réglementaires ?

## 10. Recommandations finales pour la soutenance

1. Consolider les fichiers Phase 5 dans Git avant la remise, puis vérifier `git status` propre.
2. Créer/valider le client OAuth Desktop dans Google Cloud selon le diagnostic ci-dessus, puis tester `dvc status -c -v`; ne pousser les données qu'après validation et autorisation explicite.
3. Ne pas annoncer un entraînement ou un réentraînement pendant la soutenance; utiliser les artefacts et résultats déjà présents.
4. Préparer une démonstration unique via [docs/GUIDE_DEMONSTRATION.md](../docs/GUIDE_DEMONSTRATION.md), avec mode Compose puis visualisation MLflow/Prefect.
5. Préparer une réserve hors Docker/Kind : ouvrir les fichiers de rapport et les résultats comparatifs si un service est indisponible.
6. Montrer les limites avant les performances : petites séries, horizons courts, test limité, modèle tendance, aucune causalité.
7. Démontrer la cohérence d'une prévision donnée par l'API et son affichage dans React.
8. Expliquer clairement pourquoi une technologie alternative est utilisée : React web remplace Django/Flask/React Native/Expo/Flutter en restant cohérent avec la partie application.
9. Ne pas présenter le squelette Expo comme une application mobile livrée.
10. Préparer trois chiffres robustes : 9 datasets ANRT, 11 modèles enregistrés, et les limites de test par cible/horizon.

## Conclusion finale

**PROJET ACADÉMIQUE TERMINÉ AVEC RÉSERVES MINEURES**

# Model Card — telecompulse-parc_internet-h1

*Généré le 2026-12-08 depuis MLflow Registry et le rapport d'entraînement réels.*

## 1. Détails du modèle

- **Nom** : telecompulse-parc_internet-h1
- **Version** : v7
- **Algorithme sélectionné** : Ridge Regression (Pipeline StandardScaler + Ridge)
- **Critère de sélection** : val_mae_all_registerable (validation temporelle uniquement)

## 2. Usage prévu

- **Usage principal** : Prévision à 1 trimestre(s) de : Parc Internet global
- **Hors périmètre** :
  - Décisions réglementaires ou contractuelles
  - Prédiction par opérateur (données non désagrégées pour ce modèle)
  - Prédiction mensuelle (données trimestrielles uniquement)

## 3. Données d'entraînement

- **Description** : Nombre total d'abonnés Internet au Maroc (toutes technologies, ADSL et mobile). — données ANRT officielles.
- **Source** : Portail Open Data du Maroc (data.gov.ma), producteur ANRT
- **Fichier** : parc_internet.xlsx (sha256 196113aa5ef3add6...)
- **train** : T1-2008 → T4-2021 (56 obs)
- **val** : T1-2022 → T4-2023 (8 obs)
- **test** : T1-2024 → T2-2026 (10 obs)
- **Features** : lags de la cible (1,2,3,4,8 trimestres), index temporel, trimestre saisonnier

## 4. Métriques

| Jeu | MAE | RMSE | MAPE | sMAPE | R² |
|---|---|---|---|---|---|
| validation | 842.498 | 901.39 | 2.308 | 2.284 | 0.751 |
| test | 1948.873 | 2162.387 | 4.72 | 4.587 | -1.1 |

> La sélection a été faite sur les métriques de VALIDATION uniquement.

## 5. Limites connues

- Séries trimestrielles courtes (31 à 83 observations selon la cible).
- Tendance dominante : les lag features et l'index temporel portent l'essentiel du signal.
- Aucune donnée par opérateur dans ce modèle (agrégat national).
- Les ruptures structurelles (changements réglementaires, chocs externes) ne sont pas modélisées.
- Pour les plaintes : volume de test limité, incertitude élevée — traiter les prévisions comme indicatives.

## 6. Considérations éthiques

- Les attributions SHAP/LIME sont des associations statistiques, pas des relations causales.
- Une anomalie statistique dans les plaintes n'implique pas une défaillance d'un opérateur.

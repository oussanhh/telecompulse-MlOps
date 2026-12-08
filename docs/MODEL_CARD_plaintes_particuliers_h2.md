# Model Card — telecompulse-plaintes_particuliers-h2

*Généré le 2026-12-08 depuis MLflow Registry et le rapport d'entraînement réels.*

## 1. Détails du modèle

- **Nom** : telecompulse-plaintes_particuliers-h2
- **Version** : v6
- **Algorithme sélectionné** : Random Forest Regressor
- **Critère de sélection** : val_mae_all_registerable (validation temporelle uniquement)

## 2. Usage prévu

- **Usage principal** : Prévision à 2 trimestre(s) de : Plaintes des consommateurs particuliers
- **Hors périmètre** :
  - Décisions réglementaires ou contractuelles
  - Prédiction par opérateur (données non désagrégées pour ce modèle)
  - Prédiction mensuelle (données trimestrielles uniquement)

## 3. Données d'entraînement

- **Description** : Plaintes déposées par la catégorie Particuliers auprès de l'ANRT. — données ANRT officielles.
- **Source** : Portail Open Data du Maroc (data.gov.ma), producteur ANRT
- **Fichier** : plaintes.xlsx (sha256 ffc093a0e85dcfcf...)
- **train** : T1-2021 → T4-2022 (8 obs)
- **val** : T1-2023 → T4-2024 (8 obs)
- **test** : T1-2025 → T1-2026 (5 obs)
- **Features** : lags de la cible (1,2,3,4,8 trimestres), index temporel, trimestre saisonnier

## 4. Métriques

| Jeu | MAE | RMSE | MAPE | sMAPE | R² |
|---|---|---|---|---|---|
| validation | 47.002 | 55.449 | 17.015 | 16.573 | -0.054 |
| test | 638.869 | 747.997 | 62.518 | 95.165 | -2.703 |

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

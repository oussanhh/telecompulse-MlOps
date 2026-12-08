# Model Card — telecompulse-parc_mobile-h4

*Généré le 2026-12-08 depuis MLflow Registry et le rapport d'entraînement réels.*

## 1. Détails du modèle

- **Nom** : telecompulse-parc_mobile-h4
- **Version** : v6
- **Algorithme sélectionné** : Régression linéaire sur l'index temporel (baseline structurée)
- **Critère de sélection** : val_mae_all_registerable (validation temporelle uniquement)

## 2. Usage prévu

- **Usage principal** : Prévision à 4 trimestre(s) de : Parc téléphonie mobile
- **Hors périmètre** :
  - Décisions réglementaires ou contractuelles
  - Prédiction par opérateur (données non désagrégées pour ce modèle)
  - Prédiction mensuelle (données trimestrielles uniquement)

## 3. Données d'entraînement

- **Description** : Nombre total d'abonnés mobile (prépayé + postpayé) au Maroc. — données ANRT officielles.
- **Source** : Portail Open Data du Maroc (data.gov.ma), producteur ANRT
- **Fichier** : parc_mobile.xlsx (sha256 5713bfaaee617d41...)
- **train** : T1-2008 → T4-2021 (56 obs)
- **val** : T1-2022 → T4-2023 (8 obs)
- **test** : T1-2024 → T3-2025 (7 obs)
- **Features** : lags de la cible (1,2,3,4,8 trimestres), index temporel, trimestre saisonnier

## 4. Métriques

| Jeu | MAE | RMSE | MAPE | sMAPE | R² |
|---|---|---|---|---|---|
| validation | 1390.121 | 1841.452 | 2.404 | 2.451 | 0.298 |
| test | 1297.992 | 1599.583 | 2.17 | 2.192 | -0.028 |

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

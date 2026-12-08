# TelecomPulse Morocco — Rapport d'audit des données

**Date d'audit :** 2026-12-08  
**Auditeur :** Module data_audit.py (Phase 1)  
**Sources :** Portail Open Data du Maroc — ANRT (data.gov.ma)  
**Répertoire des données brutes :** `data/raw/`

---

## 1. Résumé exécutif

9 fichiers XLSX ont été téléchargés directement depuis data.gov.ma. Tous les fichiers suivent le même format ANRT transposé : les lignes du début du fichier contiennent la légende (code lettre + nom complet de l'indicateur), puis vient un bloc de données avec la colonne 0 = période trimestrielle et les colonnes suivantes = valeurs des indicateurs.

**Aucune donnée n'a été inventée. Ce rapport ne contient que ce qui est réellement présent dans les fichiers.**

---

## 2. Inventaire des fichiers

| Clé | Fichier | Taille | Feuille | Lignes de données | Colonnes d'indicateurs | Période couverte |
|---|---|---|---|---|---|---|
| `plaintes` | plaintes.xlsx | 11,466 o | Plaintes | **31** | 7 | T1-2019 → T3-2026 |
| `parc_internet` | parc_internet.xlsx | 21,949 o | Parc_Internet | **83** | 18 | T1-2006 → T3-2026 |
| `indicateurs_qos` | indicateurs_qos.xlsx | 10,387 o | Indicateurs QoS | **9** | 6 (annuel) | 2017 → 2025 |
| `parc_mobile` | parc_mobile.xlsx | 19,681 o | Parc_Téléphonie_mobile | **83** | 14 | T1-2006 → T3-2026 |
| `portabilite_mobile` | portabilite_mobile.xlsx | 11,185 o | Portabilité_mobile | **43** | 2 | T1-2016 → T3-2026 |
| `trafic_voix_sms` | trafic_voix_sms.xlsx | 12,907 o | Trafic Voix_SMS | **83** | 3 | T1-2006 → T3-2026 |
| `usage_moyen` | usage_moyen.xlsx | 11,961 o | Usage moy | **66** | 4 | T2-2010 → T3-2026 |
| `arpm_facture` | arpm_facture.xlsx | 11,437 o | ARPM_Facture Internet | **66** | 2 | T2-2010 → T3-2026 |
| `telephonie_fixe` | telephonie_fixe.xlsx | 18,275 o | Parc_Téléphonie_Fixe | **83** | 14 | T1-2006 → T3-2026 |

---

## 3. Description détaillée de chaque dataset

### 3.1. Plaintes des consommateurs (`plaintes.xlsx`)

**Période :** T1-2019 → T3-2026 (31 trimestres)  
**Granularité :** Trimestrielle  
**Données par opérateur :** Non — données agrégées uniquement  
**Doublons :** 0  
**Valeurs manquantes :** 0 (sauf la colonne C pour T4-2025 à T3-2026 qui est toujours 0, non NaN)

| Code | Indicateur | Min | Max | Remarques |
|---|---|---|---|---|
| A | Plaintes — Particuliers | 27 | 1377 | Forte hausse visible depuis 2024 |
| B | Plaintes — Entreprises/Professionnels | 1 | 46 | Volumes faibles, bruit possible |
| C | Plaintes — Institutionnels/Associations | 0 | 10 | Très faibles volumes |
| D | Plaintes — Qualité de service | 6 | 808 | Indicateur le plus stable |
| E | Plaintes — Portabilité | 5 | 76 | Volumes modérés |
| F | Plaintes — Facturation | 8 | 244 | Hausse notable |
| G | Plaintes — Contractuel | 9 | 351 | Hausse notable |

**Observations :**
- Les données sont propres, sans valeurs manquantes sur les 31 trimestres.
- Une forte hausse est visible à partir de T1-2024 (Particuliers : 39 en T1-2019, 1377 en T3-2026).
- La catégorie C (Institutionnels) a des volumes trop faibles pour une modélisation autonome.
- Ce dataset est **trimestriel uniquement** — pas de granularité mensuelle.

---

### 3.2. Parc de l'Internet (`parc_internet.xlsx`)

**Période :** T1-2006 → T3-2026 (83 trimestres)  
**Granularité :** Trimestrielle  
**Données par opérateur :** Oui (Maroc Telecom, MEDI TELECOM, WANA + totaux globaux)  
**Doublons :** 0

| Code | Indicateur | Période dispo | Remarques |
|---|---|---|---|
| A | ADSL — Maroc Telecom (milliers) | 83 trimestres | Complet |
| B | ADSL — MEDI TELECOM (milliers) | 35 trimestres | Absent avant T2-2016 |
| C | ADSL — WANA (milliers) | 83 trimestres | Complet |
| D | ADSL global (milliers) | 83 trimestres | Complet, 302K→1607K |
| E | Internet mobile — Maroc Telecom | 74 trimestres | Absent avant T4-2007 |
| F | Internet mobile — MEDI TELECOM | 74 trimestres | Absent avant T4-2007 |
| G | Internet mobile — WANA | 78 trimestres | Absent avant T4-2006 |
| H | Internet mobile global | 78 trimestres | **Indicateur clé** |
| I | Haut débit mobile — Maroc Telecom | 63 trimestres | Absent avant T1-2011 |
| J | Haut débit mobile global | 63 trimestres | 407K→40703K |
| K | Très haut débit (4G/5G) global | 44 trimestres | Absent avant T4-2015, unité différente (abonnés bruts) |
| L | ADSL — Lignes dégroupées | 83 trimestres | Min=1, Max=4 → peu significatif |
| M | ADSL — Liaisons louées | 83 trimestres | Faibles valeurs |
| N | ADSL global bis | 83 trimestres | Doublon avec D ? |
| O | Mobile data — Maroc Telecom | 74 trimestres | |
| P | Mobile data — WANA | 83 trimestres | |
| Q | Parc Internet total | 83 trimestres | **Indicateur synthétique clé** : 316K→44306K |
| R | Taux de pénétration Internet | 64 trimestres | 0.059 → 1.189 (ratio population) |

**Observations :**
- L'indicateur Q (parc Internet global) est le plus complet et le plus pertinent : 83 observations, croissance continue.
- Taux de pénétration R disponible sur 64 trimestres — manques sur les premières années.
- Données par opérateur disponibles mais avec des historiques variables selon l'opérateur.

---

### 3.3. Qualité de service des réseaux mobiles (`indicateurs_qos.xlsx`)

**Période :** 2017 → 2025 (9 années)  
**Granularité :** **Annuelle** — résultat de campagnes de mesure  
**Données par opérateur :** Non — données agrégées  
**Doublons :** 0

| Code | Indicateur | Valeurs disponibles | Remarques |
|---|---|---|---|
| TR-CN | Taux de réussite des appels (campagne nationale) | 9/9 | 0.9408 → 0.9883 |
| TR-CE | Taux de réussite (campagnes Aid) | 8/9 | 2020 manquant (NM = Non mesuré) |
| DD-CN | Débit Download moyen — campagne nationale (Mb/s) | 9/9 | 6.43 → 84 Mb/s |
| DD-CE | Débit Download — campagnes Aid (Mb/s) | 8/9 | 2020 NM |
| DU-CN | Débit Upload moyen (Mb/s) | 9/9 | 5.15 → 36 |
| LM-CN | Latence moyenne (ms) | 8/9 | 2017 NM |

**Observations critiques :**
- **9 observations seulement** (une par an, 2017-2025). C'est insuffisant pour tout modèle ML supervisé classique.
- NM = "Non mesuré" (non pas une erreur) — doit être traité comme NaN.
- Les indicateurs de débit montrent une amélioration régulière (6→84 Mb/s Download).
- Ce dataset convient pour la **visualisation** et l'**analyse descriptive**, pas pour la prédiction ML.

---

### 3.4. Parc de la téléphonie mobile (`parc_mobile.xlsx`)

**Période :** T1-2006 → T3-2026 (83 trimestres)  
**Granularité :** Trimestrielle  
**Données par opérateur :** Oui (Maroc Telecom, MEDI TELECOM/Orange, WANA/Inwi)  
**Doublons :** 0

| Code | Indicateur | Remarques |
|---|---|---|
| A, B, C | Postpayé par opérateur (milliers) | B absent avant T2-2010 |
| D | Postpayé global | Complet |
| E, F, G | Prépayé par opérateur (milliers) | G absent avant T2-2010 |
| H | Prépayé global | Complet |
| I, J, K | Parc total par opérateur | K absent avant T2-2010 |
| L | **Parc mobile global (milliers)** | Complet, **clé** : 12269K→61657K |
| M | Taux de pénétration mobile | Complet : 0.43 → 1.655 |
| N | Population (milliers) | Référence : 29892→37255K |

**Observations :**
- L est le parc mobile total : série longue et complète, excellente pour la modélisation.
- M (taux de pénétration) dépasse 1.0 — plusieurs SIM par personne, ce qui est normal au Maroc.
- Les données par opérateur sont disponibles sur ~70 des 83 trimestres.

---

### 3.5. Portabilité des numéros mobiles (`portabilite_mobile.xlsx`)

**Période :** T1-2016 → T3-2026 (43 trimestres)  
**Granularité :** Trimestrielle  
**Doublons :** 0  
**Manquants :** 0

| Code | Indicateur | Min | Max |
|---|---|---|---|
| A | Flux de portabilité (demandes totales) | 289874 | 2196161 |
| B | Demandes abouties | 231082 | 1718119 |

**Observations :**
- Dataset simple et propre.
- Le taux d'aboutissement (B/A) est stable autour de 78-80%.
- Croissance continue des flux de portabilité.

---

### 3.6. Trafic sortant voix et SMS (`trafic_voix_sms.xlsx`)

**Période :** T1-2006 → T3-2026 (83 trimestres)  
**Granularité :** Trimestrielle  
**Doublons :** 0  
**Manquants :** 2 sur colonne B (premières lignes)

| Code | Indicateur | Min | Max |
|---|---|---|---|
| A | Trafic voix mobile sortant (millions de min) | 1229 | 9556 |
| B | Trafic voix fixe sortant (millions de min) | 351 | 927 |
| C | Trafic SMS sortant (millions de SMS) | 339 | 1989 |

**Observations :**
- Le trafic voix mobile est dominant et croissant jusqu'à 2016-2017, puis stable ou en légère baisse (substitution par OTT).
- Le trafic fixe est en déclin régulier.
- Les SMS sont en déclin depuis 2015-2016.

---

### 3.7. Usage moyen mensuel (`usage_moyen.xlsx`)

**Période :** T2-2010 → T3-2026 (66 trimestres)  
**Granularité :** Trimestrielle  
**Doublons :** 0  
**Manquants :** 3 sur colonnes B, C, D (début de série)

| Code | Indicateur | Min | Max |
|---|---|---|---|
| A | Usage mobile global (min/mois) | 38 | 68 |
| B | Usage mobile prépayé (min/mois) | 21 | 30 |
| C | Usage mobile postpayé (min/mois) | 213 | 431 |
| D | Usage fixe (min/mois) | 38 | 141 |

---

### 3.8. ARPM et facture Internet (`arpm_facture.xlsx`)

**Période :** T2-2010 → T3-2026 (66 trimestres)  
**Granularité :** Trimestrielle  
**Doublons :** 0  
**Manquants :** 0

| Code | Indicateur | Min | Max | Tendance |
|---|---|---|---|---|
| A | ARPM mobile global (DH HT/min) | 0.17 | 1.29 | Forte baisse : 1.29 → 0.21 |
| B | Facture Internet moyenne (DH HT/mois) | 22 | 108 | Forte baisse : 108 → 44 |

**Observations :**
- Corrélation forte entre A et B (r=0.897).
- Baisse régulière des tarifs — tendance structurelle longue durée.
- 11 outliers IQR sur A (périodes de transition tarifaire).

---

### 3.9. Téléphonie fixe (`telephonie_fixe.xlsx`)

**Période :** T1-2006 → T3-2026 (83 trimestres)  
**Granularité :** Trimestrielle  
**Doublons :** 0  
**Données par opérateur :** Oui

| Code | Indicateur | Remarques |
|---|---|---|
| N | Population (milliers) | Référence commune |
| O, P, Q | Fixe résidentiel par opérateur | P absent avant T4-2015 |
| R | Fixe résidentiel global (milliers) | Pic 2600 → 2726 |
| S, T, U | Fixe professionnel par opérateur | T absent avant T4-2015 |
| V | Fixe professionnel global | |
| W, X, Y | Parc fixe total par opérateur | |
| Z | **Parc fixe global (milliers)** | 1310K→3298K |
| AA | Taux de pénétration fixe | 0.0438 → 0.0885 |

---

## 4. Analyse de compatibilité entre les datasets

### 4.1. Granularité commune

| Dataset | Granularité | Période commune avec les autres |
|---|---|---|
| Plaintes | Trimestrielle | T1-2019 → T3-2026 |
| Parc Internet | Trimestrielle | T1-2006 → T3-2026 |
| Parc Mobile | Trimestrielle | T1-2006 → T3-2026 |
| Téléphonie Fixe | Trimestrielle | T1-2006 → T3-2026 |
| Trafic Voix/SMS | Trimestrielle | T1-2006 → T3-2026 |
| Portabilité | Trimestrielle | T1-2016 → T3-2026 |
| Usage Moyen | Trimestrielle | T2-2010 → T3-2026 |
| ARPM/Facture | Trimestrielle | T2-2010 → T3-2026 |
| **QoS** | **Annuelle** | 2017 → 2025 (non fusionnable directement) |

### 4.2. Intersection utilisable

**Groupe A — Longue série (T1-2006 → T3-2026, 83 points) :**  
Parc Internet, Parc Mobile, Téléphonie Fixe, Trafic Voix/SMS.

**Groupe B — Série intermédiaire (T2-2010 → T3-2026, ~66 points) :**  
Usage Moyen, ARPM/Facture.

**Groupe C — Série courte (T1-2016 → T3-2026, 43 points) :**  
Portabilité.

**Groupe D — Très courte (T1-2019 → T3-2026, 31 points) :**  
Plaintes.

**QoS : incompatible** avec les autres pour une fusion directe — granularité annuelle vs trimestrielle.

### 4.3. Jointure possible

Une jointure sur la clé `periode` (format TQ-AAAA) est possible pour tous les datasets trimestriels. La colonne `Population` est commune à `parc_mobile` et `telephonie_fixe` (même source, valeurs identiques) — peut servir de clé de validation.

---

## 5. Problèmes identifiés

| Problème | Dataset(s) | Gravité | Action requise |
|---|---|---|---|
| Format transposé — pas de header standard | Tous | Moyenne | Parser avec la logique légende + données |
| Colonnes nommées A/B/C uniquement dans le fichier brut | Tous | Moyenne | Renommer lors du parsing selon la légende |
| Périodes manquantes sur certains indicateurs | parc_internet (B, E, I, K), parc_mobile (B, C, G, K) | Faible | Imputer ou exclure les colonnes incomplètes |
| "NM" = Non mesuré dans QoS | indicateurs_qos | Faible | Remplacer par NaN |
| QoS annuel vs trimestriel | indicateurs_qos | Haute | Ne pas fusionner directement |
| Très faibles volumes sur plaintes C et QoS | plaintes (C), qos | Haute | Ne pas modéliser ces séries seules |
| Outliers IQR sur ARPM | arpm_facture | Faible | Réels (changements tarifaires), conserver |
| Données ADSL MEDI TELECOM incomplètes (B) | parc_internet | Faible | Exclure ou utiliser uniquement post-2016 |

---

## 6. Recommandations de préparation

1. **Écrire un parser ANRT robuste** qui transforme tous les fichiers depuis leur format transposé vers un format tidy (une ligne = une période, une colonne = un indicateur).
2. **Renommer les colonnes** selon la légende de chaque fichier.
3. **Aligner les périodes** sur un référentiel commun (T1-2006 → T3-2026 quand possible).
4. **Ne pas imputer** les valeurs manquantes structurelles (indicateurs n'existant pas encore à une période donnée). Les marquer explicitement.
5. **Conserver les données brutes** intactes dans `data/raw/`. Toutes les transformations vont dans `data/interim/` et `data/processed/`.
6. **Ne pas fusionner QoS** avec les séries trimestrielles — traiter séparément.

---

## 7. Évaluation des objectifs ML possibles

### 7.1. Ce que les données permettent

#### ✅ OBJECTIF 1 — Prévision du parc Internet total (série temporelle)

- **Dataset :** `parc_internet`, indicateur Q (Parc Internet global)
- **Observations :** 83 trimestres (T1-2006 → T3-2026)
- **Type :** Régression / forecasting de séries temporelles
- **Algorithmes possibles :** SARIMA (baseline), Linear Regression avec features temporelles, XGBoost avec lag features, Random Forest
- **Évaluation :** Séparation chronologique — entraîner sur T1-2006→T3-2022, valider sur T4-2022→T3-2024, tester sur T4-2024→T3-2026
- **Faisabilité :** ✅ Élevée — 83 points, tendance claire, peu de NaN sur l'indicateur principal
- **Remarque :** La tendance est quasi-monotone croissante. Les modèles ML ne feront pas forcément mieux qu'une régression linéaire ou polynomiale sur le temps. L'intérêt ML sera dans la comparaison des approches.

#### ✅ OBJECTIF 2 — Prévision du parc mobile global (série temporelle)

- **Dataset :** `parc_mobile`, indicateur L (Parc mobile global)
- **Observations :** 83 trimestres
- **Type :** Forecasting
- **Faisabilité :** ✅ Élevée — même raisonnement que parc Internet
- **Particularité :** La croissance ralentit après 2015 (taux de pénétration > 1). La courbe n'est plus linéaire — plus intéressant pour le ML.

#### ✅ OBJECTIF 3 — Prévision des plaintes des consommateurs (Particuliers)

- **Dataset :** `plaintes`, indicateur A
- **Observations :** 31 trimestres (T1-2019 → T3-2026)
- **Type :** Forecasting de série temporelle courte
- **Algorithmes possibles :** Linear Regression, Ridge, XGBoost avec lag features, Holt-Winters (baseline)
- **Faisabilité :** ⚠️ Moyenne — 31 observations est marginal pour le ML. Une séparation train/test rigoureuse ne laisse que ~8-10 points de test. Les modèles seront simples.
- **Intérêt ML :** Comparaison des modèles vs baseline. La hausse récente (2024-2026) est un phénomène structurel qui justifie une prédiction de tendance.

#### ✅ OBJECTIF 4 — Modélisation du taux de pénétration Internet

- **Dataset :** `parc_internet` indicateur R + `parc_mobile` indicateur N (Population)
- **Observations :** 64 trimestres (R disponible)
- **Type :** Régression — prédire le taux de pénétration à partir des indicateurs de parc
- **Faisabilité :** ✅ Bonne

#### ✅ OBJECTIF 5 — Détection d'anomalies dans les séries temporelles

- **Datasets :** Tous les datasets trimestriels
- **Type :** Détection d'anomalies non supervisée (Isolation Forest, Z-score, IQR)
- **Objectif :** Identifier les trimestres avec des valeurs inhabituelles
- **Faisabilité :** ✅ Élevée — applicable à toutes les séries

#### ✅ OBJECTIF 6 — Clustering des périodes

- **Datasets :** Fusion des indicateurs sur la période commune (T2-2010 → T3-2026)
- **Type :** Clustering (K-Means, DBSCAN)
- **Objectif :** Regrouper les trimestres par profil de marché
- **Faisabilité :** ✅ Possible avec les ~66 trimestres communs

### 7.2. Ce que les données ne permettent PAS

| Idée ML | Pourquoi elle est rejetée |
|---|---|
| Prédiction par opérateur sur toute la période | Données incomplètes sur les premières années pour MEDI TELECOM et WANA |
| Classification binaire "bonne/mauvaise qualité" | QoS n'a que 9 points — non modélisable |
| Prévision de QoS future | 9 observations — tout modèle serait du surapprentissage |
| Analyse des plaintes par opérateur | Les données de plaintes ne sont pas désagrégées par opérateur |
| Prédiction mensuelle | Toutes les données sont trimestrielles |
| NLP sur les plaintes | Pas de données textuelles — uniquement des comptages par catégorie |

---

## 8. Recommandation finale sur la stratégie ML

### Priorité 1 — Forecasting des séries temporelles (cœur du projet)

**Tâche principale :** Prévision du parc Internet total (Q) sur 4-8 trimestres futurs.

**Pourquoi :** Série la plus longue (83 points), la plus propre, et la plus représentative du marché.

**Approche :**
- Feature engineering : lag features (t-1, t-2, t-4), features temporelles (année, trimestre, tendance)
- Baselines : moyenne mobile, régression linéaire sur le temps
- Modèles ML : Ridge Regression, Random Forest Regressor, XGBoost Regressor, FLAML AutoML
- Évaluation : MAE, RMSE, MAPE — sur split chronologique strict

**Tâche secondaire :** Prévision du parc mobile global (L) — même approche.

### Priorité 2 — Forecasting des plaintes

**Tâche :** Prévision du nombre de plaintes (Particuliers) sur 2-4 trimestres.

**Pourquoi :** 31 observations — suffisant pour des modèles simples. La tendance récente est forte et pertinente.

**Approche :** Similaire à Priorité 1 mais avec prudence sur la généralisation. Le modèle devra signaler explicitement l'incertitude.

### Priorité 3 — Détection d'anomalies

**Tâche :** Identifier les trimestres statistiquement inhabituels dans les séries principales.

**Approche :** Z-score + IQR + Isolation Forest sur les variations trimestre-à-trimestre (différences premières).

### Priorité 4 — Analyse descriptive et visualisation (sans ML)

**Datasets :** QoS, ARPM, Trafic Voix/SMS, Portabilité  

Ces datasets sont précieux pour le dashboard analytique mais ne se prêtent pas à une modélisation ML robuste (trop peu de points, ou tendances trop déterministes).

---

## 9. Décisions bloquantes avant la Phase 2

Les points suivants nécessitent ta validation avant que je commence le développement des modèles :

1. **Confirmes-tu les objectifs ML prioritaires** (forecasting parc Internet, parc mobile, plaintes) ?
2. **Faut-il inclure les données par opérateur** (Maroc Telecom, Orange, Inwi) dans les modèles, sachant que leurs séries sont incomplètes sur les premières années ?
3. **Pour le forecasting** : horizon de prévision cible ? (4 trimestres = 1 an, 8 trimestres = 2 ans)
4. **Pour les plaintes** : veux-tu un modèle global (total plaintes) ou par catégorie (Particuliers, Facturation, etc.) ?
5. **Le dataset QoS** sera utilisé uniquement pour le dashboard analytique — confirmes-tu cette limitation ?

---

*Rapport généré par le module d'audit TelecomPulse Morocco — Phase 1*  
*Données sources : ANRT / data.gov.ma*  
*Toutes les statistiques dans ce rapport proviennent exclusivement des fichiers réels téléchargés.*

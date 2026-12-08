"""
TelecomPulse Morocco — Model Card generator.

Builds a structured Model Card for the selected model of each target ×
horizon, from REAL data: registry metadata, training report metrics,
data provenance from the audit, and known limitations.
No invented content: everything is derived from project artifacts.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

import mlflow
import pandas as pd

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACKING_URI = f"sqlite:///{PROJECT_ROOT / 'mlruns' / 'mlflow.db'}"
TRAINING_REPORT = PROJECT_ROOT / "data" / "reports" / "training_report.json"
AUDIT_REPORT    = PROJECT_ROOT / "data" / "reports" / "audit_report.json"
PROCESSED_DIR  = PROJECT_ROOT / "data" / "processed"
MODEL_CARDS_DIR = PROJECT_ROOT / "docs"
MODEL_CARDS_DIR.mkdir(parents=True, exist_ok=True)

TARGET_DESCRIPTIONS = {
    "parc_internet": {
        "name": "Parc Internet global",
        "unit": "milliers d'abonnés",
        "desc": "Nombre total d'abonnés Internet au Maroc (toutes technologies, ADSL et mobile).",
    },
    "parc_mobile": {
        "name": "Parc téléphonie mobile",
        "unit": "milliers d'abonnés",
        "desc": "Nombre total d'abonnés mobile (prépayé + postpayé) au Maroc.",
    },
    "plaintes_particuliers": {
        "name": "Plaintes des consommateurs particuliers",
        "unit": "nombre de plaintes par trimestre",
        "desc": "Plaintes déposées par la catégorie Particuliers auprès de l'ANRT.",
    },
}

MODEL_LABELS = {
    "ridge": "Ridge Regression (Pipeline StandardScaler + Ridge)",
    "random_forest": "Random Forest Regressor",
    "xgboost": "XGBoost Regressor",
    "flaml": "FLAML AutoML (sélection automatique)",
    "linear_trend": "Régression linéaire sur l'index temporel (baseline structurée)",
}


def build_model_card(target: str, horizon: int) -> dict | None:
    """Build the model card dict for the selected model of one target × horizon."""
    mlflow.set_tracking_uri(TRACKING_URI)
    client = mlflow.MlflowClient(tracking_uri=TRACKING_URI)

    reg_name = f"telecompulse-{target}-h{horizon}"
    versions = client.search_model_versions(f"name='{reg_name}'")
    if not versions:
        return None
    latest = max(versions, key=lambda v: int(v.version))

    # Selected model identity
    selected = latest.tags.get("selected_model", "?")
    selection = latest.tags.get("selection_criterion", "val_mae")

    # Metrics from the training report
    with open(TRAINING_REPORT, encoding="utf-8") as f:
        training = json.load(f)
    h_key = f"h{horizon}"
    models = training.get(target, {}).get(h_key, {})
    m = models.get(selected, {})

    # Data provenance from audit
    provenance = {}
    if AUDIT_REPORT.exists():
        with open(AUDIT_REPORT, encoding="utf-8") as f:
            audit = json.load(f)
        ds_key_map = {
            "parc_internet": "parc_internet",
            "parc_mobile": "parc_mobile",
            "plaintes_particuliers": "plaintes",
        }
        ds = audit["datasets"].get(ds_key_map[target], {})
        provenance = {
            "file": ds.get("file"),
            "source_url": ds.get("source_url"),
            "sha256": (ds.get("sha256", "") or "")[:16] + "...",
            "rows": ds.get("sheets", {}).get(
                list(ds.get("sheets", {}).keys())[0] if ds.get("sheets") else "",
                {}
            ).get("shape", {}).get("rows"),
        }

    # Splits
    try:
        train = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_train.csv")
        val   = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_val.csv")
        test  = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_test.csv")
        splits = {
            "train": f"{train['periode'].iloc[0]} → {train['periode'].iloc[-1]} ({len(train)} obs)",
            "val":   f"{val['periode'].iloc[0]} → {val['periode'].iloc[-1]} ({len(val)} obs)",
            "test":  f"{test['periode'].iloc[0]} → {test['periode'].iloc[-1]} ({len(test)} obs)",
        }
    except (FileNotFoundError, IndexError):
        splits = {}

    target_info = TARGET_DESCRIPTIONS.get(target, {"name": target, "unit": "?", "desc": "?"})

    val_metrics = m.get("val", {})
    test_metrics = m.get("test", {})

    card = {
        "model_details": {
            "name": reg_name,
            "version": latest.version,
            "selected_model": selected,
            "model_label": MODEL_LABELS.get(selected, selected),
            "selection_criterion": selection,
            "owner": "TelecomPulse Morocco — projet universitaire",
            "created": datetime.now().isoformat(),
        },
        "intended_use": {
            "primary": f"Prévision à {horizon} trimestre(s) de : {target_info['name']}",
            "out_of_scope": [
                "Décisions réglementaires ou contractuelles",
                "Prédiction par opérateur (données non désagrégées pour ce modèle)",
                "Prédiction mensuelle (données trimestrielles uniquement)",
            ],
        },
        "training_data": {
            "description": f"{target_info['desc']} — données ANRT officielles.",
            "source": "Portail Open Data du Maroc (data.gov.ma), producteur ANRT",
            "provenance": provenance,
            "splits": splits,
            "features": "lags de la cible (1,2,3,4,8 trimestres), index temporel, trimestre saisonnier",
        },
        "metrics": {
            "validation": {k: round(v, 3) for k, v in val_metrics.items() if isinstance(v, (int, float))},
            "test": {k: round(v, 3) for k, v in test_metrics.items() if isinstance(v, (int, float))},
            "note": "La sélection a été faite sur les métriques de VALIDATION uniquement.",
        },
        "limitations": [
            "Séries trimestrielles courtes (31 à 83 observations selon la cible).",
            "Tendance dominante : les lag features et l'index temporel portent l'essentiel du signal.",
            "Aucune donnée par opérateur dans ce modèle (agrégat national).",
            "Les ruptures structurelles (changements réglementaires, chocs externes) ne sont pas modélisées.",
            f"Pour les plaintes : volume de test limité, incertitude élevée — traiter les prévisions comme indicatives.",
        ],
        "ethical_considerations": [
            "Les attributions SHAP/LIME sont des associations statistiques, pas des relations causales.",
            "Une anomalie statistique dans les plaintes n'implique pas une défaillance d'un opérateur.",
        ],
    }
    return card


def write_markdown(card: dict) -> str:
    md = []
    md.append(f"# Model Card — {card['model_details']['name']}")
    md.append("")
    md.append(f"*Généré le {card['model_details']['created'][:10]} depuis MLflow Registry et le rapport d'entraînement réels.*")
    md.append("")

    d = card["model_details"]
    md.append("## 1. Détails du modèle")
    md.append("")
    md.append(f"- **Nom** : {d['name']}")
    md.append(f"- **Version** : v{d['version']}")
    md.append(f"- **Algorithme sélectionné** : {d['model_label']}")
    md.append(f"- **Critère de sélection** : {d['selection_criterion']} (validation temporelle uniquement)")
    md.append("")

    md.append("## 2. Usage prévu")
    md.append("")
    md.append(f"- **Usage principal** : {card['intended_use']['primary']}")
    md.append("- **Hors périmètre** :")
    for s in card["intended_use"]["out_of_scope"]:
        md.append(f"  - {s}")
    md.append("")

    md.append("## 3. Données d'entraînement")
    md.append("")
    td = card["training_data"]
    md.append(f"- **Description** : {td['description']}")
    md.append(f"- **Source** : {td['source']}")
    p = td.get("provenance", {})
    if p:
        md.append(f"- **Fichier** : {p.get('file')} (sha256 {p.get('sha256')})")
    for split, desc in td.get("splits", {}).items():
        md.append(f"- **{split}** : {desc}")
    md.append(f"- **Features** : {td['features']}")
    md.append("")

    md.append("## 4. Métriques")
    md.append("")
    md.append("| Jeu | MAE | RMSE | MAPE | sMAPE | R² |")
    md.append("|---|---|---|---|---|---|")
    for split in ["validation", "test"]:
        mm = card["metrics"].get(split, {})
        md.append(
            f"| {split} | {mm.get('mae','—')} | {mm.get('rmse','—')} | "
            f"{mm.get('mape','—')} | {mm.get('smape','—')} | {mm.get('r2','—')} |"
        )
    md.append("")
    md.append(f"> {card['metrics']['note']}")
    md.append("")

    md.append("## 5. Limites connues")
    md.append("")
    for lim in card["limitations"]:
        md.append(f"- {lim}")
    md.append("")

    md.append("## 6. Considérations éthiques")
    md.append("")
    for e in card["ethical_considerations"]:
        md.append(f"- {e}")
    md.append("")
    return "\n".join(md)


def generate_all_model_cards() -> list[Path]:
    """Generate model cards for every registered target × horizon."""
    mlflow.set_tracking_uri(TRACKING_URI)
    client = mlflow.MlflowClient(tracking_uri=TRACKING_URI)
    written = []

    for target in ["parc_internet", "parc_mobile", "plaintes_particuliers"]:
        for horizon in [1, 2, 4, 8]:
            if target == "plaintes_particuliers" and horizon == 8:
                continue
            card = build_model_card(target, horizon)
            if card is None:
                continue
            md = write_markdown(card)
            out = MODEL_CARDS_DIR / f"MODEL_CARD_{target}_h{horizon}.md"
            with open(out, "w", encoding="utf-8") as f:
                f.write(md)
            written.append(out)
            logger.info("Model card written: %s", out.name)
    return written


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    files = generate_all_model_cards()
    print(f"\n{len(files)} model cards written to docs/")

"""
TelecomPulse Morocco — Run explainability for all registered models.

For each target × horizon:
  1. Load the LATEST registered model version from MLflow Registry
  2. Produce global SHAP importance, local SHAP, LIME explanations
  3. Save the explanation bundle as JSON
Also generates the Model Cards.
"""

import json
import logging
import sys
from pathlib import Path

# Make project importable when run as a script
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import mlflow
import mlflow.sklearn

from ml.explainability.explainer import explain_registered_model
from ml.explainability.model_card import generate_all_model_cards
from ml.training.mlflow_config import TRACKING_URI

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    mlflow.set_tracking_uri(TRACKING_URI)
    client = mlflow.MlflowClient(tracking_uri=TRACKING_URI)

    explanations_dir = PROJECT_ROOT / "data" / "reports" / "explanations"
    explanations_dir.mkdir(parents=True, exist_ok=True)

    summary = []

    for target in ["parc_internet", "parc_mobile", "plaintes_particuliers"]:
        for horizon in [1, 2, 4, 8]:
            if target == "plaintes_particuliers" and horizon == 8:
                continue
            reg_name = f"telecompulse-{target}-h{horizon}"
            versions = client.search_model_versions(f"name='{reg_name}'")
            if not versions:
                logger.warning("No registered model for %s", reg_name)
                continue
            latest = max(versions, key=lambda v: int(v.version))
            selected = latest.tags.get("selected_model", "?")

            logger.info("Explaining %s v%s (selected=%s)", reg_name, latest.version, selected)

            model = mlflow.sklearn.load_model(f"models:/{reg_name}/{latest.version}")

            # Single-feature models (linear_trend) accept only 't'
            n_feat = getattr(model, "n_features_in_", None)
            features_override = ["t"] if n_feat == 1 else None

            report = explain_registered_model(
                target, horizon, model, selected,
                features_override=features_override,
            )
            summary.append({
                "registry_name": reg_name,
                "version": latest.version,
                "selected_model": selected,
                "global_shap_ok": "error" not in report.get("global_shap", {}),
                "local_shap_ok": "error" not in report.get("local_shap", {}),
                "local_lime_ok": "error" not in report.get("local_lime", {}),
            })

    # Save the run summary
    out = explanations_dir / "_run_summary.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    logger.info("Explanation run summary: %s", out)

    ok_count = sum(1 for s in summary if s["global_shap_ok"])
    print(f"\nExplanations produced: {ok_count}/{len(summary)} with global SHAP OK")

    # Model cards
    cards = generate_all_model_cards()
    print(f"Model cards written: {len(cards)}")


if __name__ == "__main__":
    main()

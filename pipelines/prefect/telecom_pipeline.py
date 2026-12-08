"""
TelecomPulse Morocco — Prefect orchestration (TP6).

Full ML pipeline as Prefect flow:
  1. prepare_data  — parse raw XLSX, build features, chronological splits
  2. train_models  — baselines + ML + FLAML, MLflow tracking, Registry
  3. explain       — SHAP global/local + LIME for all registered models
  4. model_cards   — generate Model Cards from Registry + training report

Run (local, no server needed — ephemeral API):
  python -m pipelines.prefect.telecom_pipeline

With a local Prefect server + UI (optional):
  prefect server start          # UI on http://127.0.0.1:4200
  python -m pipelines.prefect.telecom_pipeline
"""

import logging
import sys
from pathlib import Path

# Make project importable when run as a module or script
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from prefect import flow, task, get_run_logger

from ml.preprocessing.data_pipeline import run_pipeline as run_data_pipeline
from ml.training.train import run_training
from ml.explainability.model_card import generate_all_model_cards

logger = logging.getLogger(__name__)


@task(name="prepare-data", retries=1, retry_delay_seconds=5)
def prepare_data() -> dict:
    """Parse raw ANRT files, build features, chronological splits."""
    log = get_run_logger()
    log.info("Task: preparing data (parse → features → splits)")
    summary = run_data_pipeline()
    n_datasets = len(summary["datasets"])
    n_ml = len(summary["ml_datasets"])
    log.info("Data ready: %d datasets, %d ML target/horizon groups", n_datasets, n_ml)
    if not summary["datasets"]:
        raise RuntimeError("No dataset was parsed — raw files missing?")
    return {"n_datasets": n_datasets, "ml_groups": n_ml}


@task(name="train-models", retries=1, retry_delay_seconds=10)
def train_models() -> dict:
    """Train all models, track in MLflow, register best per target×horizon."""
    log = get_run_logger()
    log.info("Task: training models (baselines + ML + FLAML)")
    report = run_training()
    n_combos = sum(len(h) for h in report.values())
    log.info("Training done: %d target×horizon combinations trained", n_combos)
    if n_combos == 0:
        raise RuntimeError("No model was trained")
    return {"n_combinations": n_combos}


@task(name="explain-models", retries=1, retry_delay_seconds=5)
def explain_models() -> dict:
    """SHAP + LIME explanations for every registered model."""
    log = get_run_logger()
    log.info("Task: generating SHAP/LIME explanations")

    import json
    import mlflow
    import mlflow.sklearn
    from ml.explainability.explainer import explain_registered_model
    from ml.training.mlflow_config import TRACKING_URI

    mlflow.set_tracking_uri(TRACKING_URI)
    client = mlflow.MlflowClient(tracking_uri=TRACKING_URI)

    expl_dir = (
        Path(__file__).resolve().parents[2] / "data" / "reports" / "explanations"
    )
    expl_dir.mkdir(parents=True, exist_ok=True)

    summary = []
    for target in ["parc_internet", "parc_mobile", "plaintes_particuliers"]:
        for horizon in [1, 2, 4, 8]:
            if target == "plaintes_particuliers" and horizon == 8:
                continue
            reg_name = f"telecompulse-{target}-h{horizon}"
            versions = client.search_model_versions(f"name='{reg_name}'")
            if not versions:
                log.warning("No registered model for %s", reg_name)
                continue
            latest = max(versions, key=lambda v: int(v.version))
            selected = latest.tags.get("selected_model", "?")
            model = mlflow.sklearn.load_model(
                f"models:/{reg_name}/{latest.version}"
            )
            n_feat = getattr(model, "n_features_in_", None)
            features_override = ["t"] if n_feat == 1 else None

            report = explain_registered_model(
                target, horizon, model, selected,
                features_override=features_override,
            )
            ok = "error" not in report.get("global_shap", {})
            summary.append({
                "registry_name": reg_name,
                "selected_model": selected,
                "global_shap_ok": ok,
            })

    out = expl_dir / "_run_summary.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    ok_count = sum(1 for s in summary if s["global_shap_ok"])
    log.info("Explanations: %d/%d OK", ok_count, len(summary))
    return {"ok": ok_count, "total": len(summary)}


@task(name="model-cards")
def model_cards() -> dict:
    """Generate Model Cards for all registered models."""
    log = get_run_logger()
    log.info("Task: generating Model Cards")
    files = generate_all_model_cards()
    log.info("Model cards written: %d", len(files))
    return {"n_cards": len(files)}


@flow(name="telecompulse-full-ml-pipeline", log_prints=True)
def telecom_pipeline(
    run_data: bool = True,
    run_train: bool = True,
    run_explain: bool = True,
    run_cards: bool = True,
) -> dict:
    """
    Full ML pipeline. Steps can be toggled for partial runs:
      telecom_pipeline(run_train=False)   # data only
      telecom_pipeline(run_data=False)    # reuse existing processed data
    """
    log = get_run_logger()
    log.info("TelecomPulse pipeline starting")

    result = {}

    if run_data:
        result["data"] = prepare_data()
    if run_train:
        result["training"] = train_models()
    if run_explain:
        result["explanations"] = explain_models()
    if run_cards:
        result["cards"] = model_cards()

    log.info("TelecomPulse pipeline finished: %s", result)
    return result


if __name__ == "__main__":
    import logging as _l
    _l.basicConfig(level=_l.INFO, format="%(levelname)s | %(message)s")
    telecom_pipeline()

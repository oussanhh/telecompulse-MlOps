"""
TelecomPulse Morocco — Prefect flows.

Two main flows:
1. data_pipeline_flow   — data preparation (parse, validate, split, save)
2. ml_pipeline_flow     — training, model registry, explainability

Run a flow locally:
    python -m pipelines.prefect.flows
"""

import logging
from typing import Any, Dict

from prefect import flow, task

from .tasks import (
    task_parse_and_prepare,
    task_train_models,
    task_generate_explanations,
    task_full_pipeline,
)

logger = logging.getLogger(__name__)


# ── Flow: data pipeline ──────────────────────────────────────────────────────

@flow(name="telecompulse-data-pipeline", log_prints=True)
def data_pipeline_flow() -> Dict[str, Any]:
    """
    Data preparation flow.

    Steps:
      1. Parse all raw ANRT XLSX files (read-only, never modifies raw)
      2. Validate data quality (duplicates, missing, outliers)
      3. Save interim tidy CSVs to data/interim/
      4. Build ML datasets with lag + time features
      5. Chronological train/val/test split (no data leakage)
      6. Save processed CSVs to data/processed/
      7. Write pipeline_summary.json to data/reports/
    """
    logger.info("=== Flow: telecompulse-data-pipeline starting ===")
    summary = task_parse_and_prepare()
    logger.info("=== Flow: telecompulse-data-pipeline complete ===")
    return summary


# ── Flow: ML pipeline ────────────────────────────────────────────────────────

@flow(name="telecompulse-ml-pipeline", log_prints=True)
def ml_pipeline_flow() -> Dict[str, Any]:
    """
    Machine Learning flow.

    Steps:
      1. Train baselines + ML models + FLAML AutoML for each target × horizon
      2. Log experiments to MLflow Tracking
      3. Select best model on validation MAE
      4. Register best model in MLflow Model Registry
      5. Generate SHAP + LIME explanations
      6. Generate Model Cards
    """
    logger.info("=== Flow: telecompulse-ml-pipeline starting ===")
    train_report = task_train_models()
    expl_summary = task_generate_explanations()
    logger.info("=== Flow: telecompulse-ml-pipeline complete ===")
    return {"training": train_report, "explanations": expl_summary}


# ── Flow: full end-to-end ────────────────────────────────────────────────────

@flow(name="telecompulse-full-pipeline", log_prints=True)
def full_pipeline_flow() -> Dict[str, Any]:
    """
    Full end-to-end flow: data preparation → ML training → explainability.

    This is the complete MLOps pipeline orchestrated by Prefect.
    """
    logger.info("=== Flow: telecompulse-full-pipeline starting ===")
    result = task_full_pipeline()
    logger.info("=== Flow: telecompulse-full-pipeline complete ===")
    return result


# ── Entrypoint ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    flow_name = sys.argv[1] if len(sys.argv) > 1 else "full"

    if flow_name == "data":
        data_pipeline_flow()
    elif flow_name == "ml":
        ml_pipeline_flow()
    else:
        full_pipeline_flow()

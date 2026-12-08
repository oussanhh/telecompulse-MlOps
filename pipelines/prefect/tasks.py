"""
TelecomPulse Morocco — Prefect tasks.

Wraps the existing data pipeline, training, and explainability scripts
into Prefect tasks so they can be orchestrated into flows.
"""

import logging
import sys
from pathlib import Path
from typing import Any, Dict, List

# Make the project importable when Prefect runs the flow from any directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import yaml  # noqa: E402

from ml.preprocessing.data_pipeline import run_pipeline as _run_data_pipeline  # noqa: E402
from ml.training.train import run_training as _run_training  # noqa: E402
from ml.training.mlflow_config import setup_mlflow  # noqa: E402

logger = logging.getLogger(__name__)


# ── Data pipeline tasks ────────────────────────────────────────────────────────

def task_parse_and_prepare() -> Dict[str, Any]:
    """
    Run the full data preparation pipeline:
      1. Parse all raw XLSX files
      2. Validate data quality
      3. Save interim tidy CSVs
      4. Build ML-ready datasets with lag + time features
      5. Chronological train/val/test split
      6. Save processed CSVs + pipeline summary

    Returns the pipeline summary dict.
    """
    logger.info("Prefect task: parse_and_prepare — starting data pipeline")
    summary = _run_data_pipeline()
    logger.info(
        "Prefect task: parse_and_prepare — done. "
        "%d ML dataset(s) produced.",
        len(summary.get("ml_datasets", {})),
    )
    return summary


# ── ML training tasks ─────────────────────────────────────────────────────────

def task_train_models() -> Dict[str, Any]:
    """
    Run the full ML training pipeline:
      - For each target × horizon:
        * Train baselines + Ridge + RandomForest + XGBoost + FLAML AutoML
        * Log experiments to MLflow Tracking
        * Select best model on validation MAE
        * Register best model in MLflow Model Registry

    Returns the training report dict.
    """
    logger.info("Prefect task: train_models — starting ML training")
    setup_mlflow()
    report = _run_training()
    logger.info("Prefect task: train_models — done.")
    return report


# ── Explainability tasks ─────────────────────────────────────────────────────

def task_generate_explanations() -> Dict[str, Any]:
    """
    Run explainability (SHAP + LIME) for all registered models
    and generate Model Cards.

    Returns a summary dict.
    """
    logger.info("Prefect task: generate_explanations — starting")
    # Import here to avoid heavy imports at module load
    from pipelines.scripts.run_explanations import main as _run_explanations  # noqa: E402

    _run_explanations()
    logger.info("Prefect task: generate_explanations — done.")
    return {"status": "ok"}


# ── Combined: run everything ─────────────────────────────────────────────────

def task_full_pipeline() -> Dict[str, Any]:
    """Run data prep → training → explanations in sequence."""
    data_summary = task_parse_and_prepare()
    train_report = task_train_models()
    expl_summary = task_generate_explanations()
    return {
        "data": data_summary,
        "training": train_report,
        "explanations": expl_summary,
    }

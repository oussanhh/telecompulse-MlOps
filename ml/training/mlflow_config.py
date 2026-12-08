"""
TelecomPulse Morocco — MLflow configuration helpers.

Centralises all MLflow setup so every training script uses
the same tracking URI, experiment name, and artifact storage.
"""

import logging
import os
from pathlib import Path

import mlflow
import mlflow.sklearn

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TRACKING_URI = f"sqlite:///{PROJECT_ROOT / 'mlruns' / 'mlflow.db'}"
ARTIFACT_ROOT = str(PROJECT_ROOT / "mlartifacts")
EXPERIMENT_NAME = "telecompulse-morocco"


def setup_mlflow() -> mlflow.MlflowClient:
    """Configure MLflow tracking and return a client."""
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT_NAME)
    logger.info("MLflow tracking URI: %s", TRACKING_URI)
    logger.info("MLflow experiment: %s", EXPERIMENT_NAME)
    client = mlflow.MlflowClient(tracking_uri=TRACKING_URI)
    return client


def get_or_create_experiment() -> str:
    """Return experiment ID, creating it if it does not exist."""
    mlflow.set_tracking_uri(TRACKING_URI)
    exp = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
    if exp is None:
        exp_id = mlflow.create_experiment(
            EXPERIMENT_NAME,
            artifact_location=ARTIFACT_ROOT,
        )
        logger.info("Created experiment '%s' (id=%s)", EXPERIMENT_NAME, exp_id)
    else:
        exp_id = exp.experiment_id
        logger.info("Using existing experiment '%s' (id=%s)", EXPERIMENT_NAME, exp_id)
    return exp_id

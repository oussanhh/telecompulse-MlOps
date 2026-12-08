"""
TelecomPulse Morocco — MLflow service layer.

Wraps the MLflow client to provide:
- Listing registered models and their versions
- Listing experiments and runs
- Loading a model from the Model Registry for inference
- Reading metrics from runs
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient

from app.core.config import settings

logger = logging.getLogger(__name__)


class MLflowService:
    """Wrapper around MLflow tracking + registry."""

    def __init__(self) -> None:
        self._client: Optional[MlflowClient] = None

    def _ensure_uri(self) -> None:
        uri = settings.resolved_mlflow_uri
        mlflow.set_tracking_uri(uri)

    @property
    def client(self) -> MlflowClient:
        if self._client is None:
            uri = settings.resolved_mlflow_uri
            mlflow.set_tracking_uri(uri)
            mlflow.set_experiment(settings.mlflow_experiment_name)
            self._client = MlflowClient(tracking_uri=uri)
        return self._client

    # ── Models / Registry ───────────────────────────────────────────────

    def list_registered_models(self) -> List[dict]:
        models: List[dict] = []
        try:
            for rm in self.client.search_registered_models():
                # Use search_model_versions (get_latest_versions deprecated MLflow 2.9)
                versions = self.client.search_model_versions(f"name='{rm.name}'")
                mv = max(versions, key=lambda v: int(v.version)) if versions else None
                models.append({
                    "name": rm.name,
                    "version": str(mv.version) if mv else None,
                    "stage": mv.current_stage if mv else None,
                    "selected_model": mv.tags.get("selected_model") if mv else None,
                    "description": rm.description,
                    "creation_timestamp": str(rm.creation_timestamp) if rm.creation_timestamp else None,
                    "last_updated_timestamp": str(rm.last_updated_timestamp) if rm.last_updated_timestamp else None,
                })
        except Exception as exc:
            logger.warning("Failed to list registered models: %s", exc)
        return models

    def get_model_version_detail(self, name: str, version: str) -> Optional[dict]:
        try:
            mv = self.client.get_model_version(name=name, version=str(version))
            run = self.client.get_run(mv.run_id)
            return {
                "name": mv.name,
                "version": str(mv.version),
                "stage": mv.current_stage,
                "run_id": mv.run_id,
                "metrics": dict(run.data.metrics) if run.data.metrics else None,
                "params": dict(run.data.params) if run.data.params else None,
                "tags": dict(mv.tags) if mv.tags else None,
                "creation_timestamp": str(mv.creation_timestamp) if mv.creation_timestamp else None,
            }
        except Exception as exc:
            logger.warning("Failed to get model version %s v%s: %s", name, version, exc)
            return None

    def load_model(self, name: str, version: str) -> Any:
        self._ensure_uri()
        model_uri = f"models:/{name}/{version}"
        logger.info("Loading model from %s", model_uri)
        return mlflow.sklearn.load_model(model_uri)

    # ── Experiments / Runs ──────────────────────────────────────────────

    def get_experiment(self) -> Optional[dict]:
        try:
            self._ensure_uri()
            exp = mlflow.get_experiment_by_name(settings.mlflow_experiment_name)
            if exp is None:
                return None
            return {
                "experiment_id": exp.experiment_id,
                "name": exp.name,
                "artifact_location": exp.artifact_location,
                "lifecycle_stage": exp.lifecycle_stage,
            }
        except Exception as exc:
            logger.warning("Failed to get experiment: %s", exc)
            return None

    def list_runs(self, max_results: int = 5000) -> List[dict]:
        runs: List[dict] = []
        try:
            self._ensure_uri()
            exp = mlflow.get_experiment_by_name(settings.mlflow_experiment_name)
            if exp is None:
                return runs
            for run in self.client.search_runs(
                experiment_ids=[exp.experiment_id],
                order_by=["start_time DESC"],
                max_results=max_results,
            ):
                # Exclude FLAML child runs (they have a parent run tag)
                if run.data.tags.get("mlflow.parentRunId"):
                    continue
                runs.append({
                    "run_id": run.info.run_id,
                    "run_name": run.data.tags.get("mlflow.runName"),
                    "status": run.info.status,
                    "start_time": str(run.info.start_time),
                    "end_time": str(run.info.end_time) if run.info.end_time else None,
                    "metrics": dict(run.data.metrics) if run.data.metrics else None,
                    "params": dict(run.data.params) if run.data.params else None,
                    "tags": dict(run.data.tags) if run.data.tags else None,
                })
        except Exception as exc:
            logger.warning("Failed to list runs: %s", exc)
        return runs

    # ── Metrics from comparison report ──────────────────────────────────

    def get_comparison_metrics(self) -> List[dict]:
        import csv

        report_path = Path(settings.reports_dir) / "model_comparison.csv"
        if not report_path.exists():
            return []

        metrics: List[dict] = []
        try:
            with open(report_path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    h_val = row.get("horizon", "0")
                    if isinstance(h_val, str) and h_val.startswith("h"):
                        h_val = h_val[1:]
                    def _f(key, default=0.0):
                        v = row.get(key, default)
                        try:
                            return float(v)
                        except (TypeError, ValueError):
                            return default
                    metrics.append({
                        "target": row.get("target", ""),
                        "horizon": int(h_val) if h_val else 0,
                        "model": row.get("model", ""),
                        "val_metrics": {
                            "mae": _f("val_mae"),
                            "rmse": _f("val_rmse"),
                            "smape": _f("val_smape"),
                        },
                        "test_metrics": {
                            "mae": _f("test_mae"),
                            "rmse": _f("test_rmse"),
                            "smape": _f("test_smape"),
                            "r2": _f("test_r2"),
                        },
                        "selected_by_val": row.get("selected_by_val", "False") == "True",
                    })
        except Exception as exc:
            logger.warning("Failed to read comparison metrics: %s", exc)
        return metrics


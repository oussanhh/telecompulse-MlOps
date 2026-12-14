"""
TelecomPulse Morocco — Model loading with EXACT preprocessing parity.

The forecasting models were trained on features built by
ml.preprocessing.data_pipeline.build_ml_dataset:
  - lags of the target (1,2,3,4,8)
  - t (quarters since 2000Q1), t_norm (normalized over the FULL series),
    quarter dummies, annee, trimestre

This module rebuilds the anchor feature row (latest observed quarter)
using the SAME code path, so no feature drift can occur between
training and serving. linear_trend models use only ['t'] (checked
via n_features_in_).

Models are loaded from MLflow Registry (latest version) and cached
per (target, horizon). No retraining at request time.
"""

import logging
from pathlib import Path
from typing import Any

import mlflow
import mlflow.sklearn
import pandas as pd
import yaml

from ml.preprocessing.anrt_parser import parse_anrt_file

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Registry naming convention (validated in Phase 3)
def registry_name(target: str, horizon: int) -> str:
    return f"telecompulse-{target}-h{horizon}"

# Where each target's source data lives
TARGET_SOURCES = {
    "parc_internet": {"dataset": "parc_internet", "column": "parc_internet_global"},
    "parc_mobile": {"dataset": "parc_mobile", "column": "parc_mobile_global"},
    "plaintes_particuliers": {"dataset": "plaintes", "column": "plaintes_particuliers"},
}

# Horizons actually trained and registered (validated in Phase 3)
AVAILABLE_HORIZONS = {"parc_internet": [1, 2, 4, 8],
                      "parc_mobile": [1, 2, 4, 8],
                      "plaintes_particuliers": [1, 2, 4]}

LAGS = [1, 2, 3, 4, 8]

_model_cache: dict[tuple[str, int], Any] = {}
_tidy_cache: dict[str, pd.DataFrame] = {}


# ── Tidy series access ───────────────────────────────────────────────────────

def get_tidy_series(target: str) -> pd.DataFrame | None:
    """Load the tidy quarterly series for a target (cached)."""
    if target in _tidy_cache:
        return _tidy_cache[target]

    src = TARGET_SOURCES.get(target)
    if src is None:
        return None

    interim = INTERIM_DIR / f"{src['dataset']}_tidy.csv"
    if interim.exists():
        df = pd.read_csv(interim)
    else:
        # Rebuild from raw (read-only) if interim missing
        raw = RAW_DIR / f"{src['dataset']}.xlsx"
        if not raw.exists():
            return None
        df = parse_anrt_file(raw, src["dataset"])

    if src["column"] not in df.columns:
        logger.error("Column %s missing for target %s", src["column"], target)
        return None

    _tidy_cache[target] = df
    return df


# ── Anchor feature row (exact training parity) ───────────────────────────────

def build_anchor_row(target: str) -> dict | None:
    """
    Build the feature row for the LATEST observed quarter, exactly as
    build_ml_dataset would (same t/t_norm normalization over the full
    series, same lag construction), so it can be fed to any h{horizon}
    direct model to forecast the value `horizon` quarters ahead.
    The anchor is horizon-independent (all direct models share the
    same feature construction).
    """
    from ml.preprocessing.data_pipeline import build_time_features

    df = get_tidy_series(target)
    if df is None or df.empty:
        return None

    src = TARGET_SOURCES[target]
    y = df[src["column"]]
    n = len(df)

    # Need at least max(LAGS) + 1 observations
    if n < max(LAGS) + 1:
        return None

    # Lag features at the last observed row (t = last quarter)
    row: dict = {}
    for lag in LAGS:
        row[f"y_lag_{lag}"] = float(y.iloc[-1 - lag])

    # Time features: replicate build_time_features on the full df
    tf = build_time_features(df[["t", "trimestre", "annee"]].copy())
    last = tf.iloc[-1]
    row["t"] = float(last["t"])
    row["t_norm"] = float(last["t_norm"])
    for q in ("q2", "q3", "q4"):
        row[q] = int(last[q])
    row["annee"] = int(last["annee"])
    row["trimestre"] = int(last["trimestre"])
    row["_periode"] = str(df["periode"].iloc[-1])

    return row


# ── Model loading from Registry ──────────────────────────────────────────────

def _set_tracking() -> None:
    """Point MLflow at the project's SQLite registry (idempotent)."""
    from app.core.config import settings
    mlflow.set_tracking_uri(settings.resolved_mlflow_uri)


def _load_registered_artifact(name: str, latest: Any) -> Any:
    """
    Load a model from the MLflow Model Registry URI.
    If the Registry SQLite DB stores a host-absolute `file:...mlruns/...` URI
    from another OS (e.g. Windows -> Linux container), resolve it cleanly
    against PROJECT_ROOT / 'mlruns' without mutating the Registry DB.
    """
    try:
        return mlflow.sklearn.load_model(f"models:/{name}/{latest.version}")
    except Exception as primary_exc:
        source = (getattr(latest, "source", "") or "").replace("\\", "/")
        marker = "mlruns/"
        idx = source.find(marker)
        if idx != -1:
            rel_path = source[idx + len(marker):]
            local_dir = PROJECT_ROOT / "mlruns" / rel_path
            if local_dir.exists():
                logger.info(
                    "Resolved cross-host Registry artifact for %s v%s -> %s",
                    name, latest.version, local_dir,
                )
                return mlflow.sklearn.load_model(str(local_dir))
        raise primary_exc


def load_model(target: str, horizon: int) -> tuple[Any, str, str] | None:
    """
    Load the latest registered model for target × horizon.
    Returns (model, version, selected_model_tag) or None.
    Cached — loaded once per process.
    """
    key = (target, horizon)
    if key in _model_cache:
        return _model_cache[key]

    _set_tracking()
    name = registry_name(target, horizon)
    try:
        client = mlflow.MlflowClient()
        versions = client.search_model_versions(f"name='{name}'")
        if not versions:
            logger.warning("No registered model %s", name)
            return None
        latest = max(versions, key=lambda v: int(v.version))
        model = _load_registered_artifact(name, latest)
        selected = latest.tags.get("selected_model", "unknown")
        entry = (model, str(latest.version), selected)
        _model_cache[key] = entry
        logger.info("Loaded %s v%s (%s)", name, latest.version, selected)
        return entry
    except Exception as exc:
        logger.error("Failed to load model %s: %s", name, exc)
        return None


def model_feature_names(model: Any, full_features: list[str]) -> list[str]:
    """
    Return the feature list this model expects.
    linear_trend artifacts accept only ['t'] (n_features_in_ == 1);
    ML models accept the full feature set.
    """
    n = getattr(model, "n_features_in_", None)
    if n == 1:
        return ["t"]
    return full_features


FULL_FEATURES = ["y_lag_1", "y_lag_2", "y_lag_3", "y_lag_4", "y_lag_8",
                 "t", "t_norm", "q2", "q3", "q4", "annee", "trimestre"]

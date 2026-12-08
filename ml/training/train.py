"""
TelecomPulse Morocco — Model training with MLflow tracking.

For each target × horizon:
  1. Load the processed train/val/test CSV files
  2. Train baselines and ML models
  3. Log every experiment to MLflow
  4. Select the best model on the validation set (by MAE)
  5. Register the best model in MLflow Model Registry
  6. Save a training report

Models trained:
  Baselines : NaiveLast, NaiveSeasonal, LinearTrend
  ML        : Ridge, RandomForest, XGBoost
  AutoML    : FLAML (time-boxed to 60s per target×horizon)

Strict rules followed:
  - Hyperparameters tuned on VALIDATION set only
  - Final metrics reported on TEST set
  - No future data ever touches the training set
  - Scaler fitted on TRAIN set, applied to val/test
"""

import json
import logging
from pathlib import Path
from typing import Any

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
import yaml
from flaml import AutoML
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from ml.evaluation.metrics import compute_all
from ml.training.baselines import get_all_baselines
from ml.training.mlflow_config import setup_mlflow, get_or_create_experiment

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "data" / "reports"
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLS = ["y_lag_1", "y_lag_2", "y_lag_3", "y_lag_4", "y_lag_8",
                "t", "t_norm", "q2", "q3", "q4", "annee", "trimestre"]
TARGET_COL = "target"


# ── Data loading ──────────────────────────────────────────────────────────────

def load_split(target_name: str, horizon: int) -> tuple[
    pd.DataFrame, pd.DataFrame, pd.DataFrame
]:
    """Load train/val/test CSVs for a given target and horizon."""
    prefix = PROCESSED_DIR / f"{target_name}_h{horizon}"
    train = pd.read_csv(f"{prefix}_train.csv")
    val   = pd.read_csv(f"{prefix}_val.csv")
    test  = pd.read_csv(f"{prefix}_test.csv")
    return train, val, test


def extract_xy(
    df: pd.DataFrame,
    feature_cols: list[str],
    target_col: str = TARGET_COL,
) -> tuple[pd.DataFrame, pd.Series]:
    """Extract feature matrix and target vector from a split DataFrame."""
    # Use only the feature columns that exist in this split
    available = [c for c in feature_cols if c in df.columns]
    return df[available], df[target_col]


# ── ML model factory ─────────────────────────────────────────────────────────

def get_ml_models() -> dict[str, Any]:
    """
    All models are self-contained: Ridge is wrapped in a Pipeline with its
    scaler so the registered artifact performs its own preprocessing.
    Tree models do not need feature scaling.
    """
    return {
        "ridge": Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]),
        "random_forest": RandomForestRegressor(
            n_estimators=200, max_depth=6, random_state=42, n_jobs=-1
        ),
        "xgboost": XGBRegressor(
            n_estimators=200, max_depth=4, learning_rate=0.05,
            random_state=42, verbosity=0,
        ),
    }


# ── FLAML AutoML ─────────────────────────────────────────────────────────────

def run_flaml(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    time_budget: int = 60,
) -> tuple[Any, dict[str, Any]]:
    """
    Run FLAML AutoML. Returns (best_estimator, flaml_config).

    NOTE on learner list (FLAML 2.3.4 fix):
    'lgbm' must be excluded because lightgbm is not installed in this env,
    and FLAML's LGBMEstimator silently resolves LGBMRegressor to None,
    causing "'NoneType' object is not callable" during the search.
    Available learners verified: xgboost, rf, extra_tree, histgb.
    """
    automl = AutoML()
    X_tr = X_train.reset_index(drop=True)
    y_tr = y_train.reset_index(drop=True)
    automl.fit(
        X_train=X_tr,
        y_train=y_tr,
        task="regression",
        metric="mae",
        time_budget=time_budget,
        verbose=0,
        seed=42,
        estimator_list=["rf", "extra_tree", "xgboost", "histgb"],
    )
    config = {
        "best_estimator": automl.best_estimator,
        "best_config": automl.best_config,
        "best_loss": float(automl.best_loss) if automl.best_loss is not None else None,
    }
    # FLAML wraps the fitted sklearn estimator at automl.model.estimator
    estimator = automl.model.estimator
    if estimator is None:
        raise ValueError("FLAML did not produce a fitted estimator")
    return estimator, config


# ── Scaler helper (kept for external reuse; training now uses Pipelines) ────

def scale_data(
    X_train: pd.DataFrame,
    X_val: pd.DataFrame,
    X_test: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, StandardScaler]:
    """Fit scaler on train, apply to val and test. No leakage."""
    scaler = StandardScaler()
    cols = X_train.columns.tolist()
    X_train_s = pd.DataFrame(scaler.fit_transform(X_train), columns=cols, index=X_train.index)
    X_val_s   = pd.DataFrame(scaler.transform(X_val),   columns=cols, index=X_val.index)
    X_test_s  = pd.DataFrame(scaler.transform(X_test),  columns=cols, index=X_test.index)
    return X_train_s, X_val_s, X_test_s, scaler


# ── Training loop ─────────────────────────────────────────────────────────────

def train_target(
    target_name: str,
    horizon: int,
    params: dict,
) -> dict:
    """
    Train all models for one target × horizon combination.
    Returns a results dict with metrics for every model.
    """
    logger.info("=" * 60)
    logger.info("Target: %s  |  Horizon: h%d", target_name, horizon)

    # Load data
    try:
        train_df, val_df, test_df = load_split(target_name, horizon)
    except FileNotFoundError:
        logger.warning("No processed data for %s h%d — skipping", target_name, horizon)
        return {}

    if len(train_df) < 5:
        logger.warning("Train set too small (%d) for %s h%d", len(train_df), target_name, horizon)
        return {}

    avail_features = [c for c in FEATURE_COLS if c in train_df.columns]

    X_train, y_train = extract_xy(train_df, avail_features)
    X_val,   y_val   = extract_xy(val_df,   avail_features)
    X_test,  y_test  = extract_xy(test_df,  avail_features)

    # All models are trained on the same unscaled features.
    # Ridge embeds its own scaler in a Pipeline; trees need no scaling.
    X_train_s, X_val_s, X_test_s = X_train, X_val, X_test

    logger.info(
        "Data loaded — train=%d, val=%d, test=%d | features=%d",
        len(X_train), len(X_val), len(X_test), len(avail_features)
    )

    results: dict[str, dict] = {}
    # Feature list used by each model family, logged for later inference
    import json as _json
    features_simplified = ["t"]           # linear_trend uses only this
    features_full = avail_features         # ML models: self-contained (Pipeline)

    setup_mlflow()
    exp_id = get_or_create_experiment()
    run_name_base = f"{target_name}_h{horizon}"

    # ── Baselines (use unscaled X since they only use specific columns)
    for baseline in get_all_baselines():
        with mlflow.start_run(
            experiment_id=exp_id,
            run_name=f"{run_name_base}_{baseline.name}",
        ):
            mlflow.set_tag("model_type", "baseline")
            mlflow.set_tag("target", target_name)
            mlflow.set_tag("horizon", str(horizon))

            try:
                baseline.fit(X_train, y_train)
                val_pred  = baseline.predict(X_val)
                test_pred = baseline.predict(X_test)
            except Exception as exc:
                logger.warning("Baseline %s failed: %s", baseline.name, exc)
                mlflow.end_run(status="FAILED")
                continue

            val_metrics  = compute_all(y_val.values,  val_pred)
            test_metrics = compute_all(y_test.values, test_pred)

            mlflow.log_params({"model": baseline.name, "horizon": horizon})
            mlflow.set_tag("features", _json.dumps(features_simplified if baseline.name == "linear_trend" else []))
            mlflow.log_metrics({f"val_{k}": v for k, v in val_metrics.items()})
            mlflow.log_metrics({f"test_{k}": v for k, v in test_metrics.items()})

            # Log the underlying sklearn model for linear_trend so it can be
            # registered in the Model Registry if selected (user decision:
            # a simple model beating complex ones is preferred).
            if baseline.name == "linear_trend":
                mlflow.sklearn.log_model(
                    baseline._model, artifact_path="model",
                    input_example=X_train.head(3)[["t"]],
                )

            results[baseline.name] = {
                "val": val_metrics, "test": test_metrics,
                "val_pred": val_pred.tolist(), "test_pred": test_pred.tolist(),
            }
            logger.info(
                "  %-20s | val_MAE=%8.2f | test_MAE=%8.2f",
                baseline.name, val_metrics["mae"], test_metrics["mae"]
            )

    # ── ML models (use scaled X)
    ml_models = get_ml_models()
    for model_name, model in ml_models.items():
        with mlflow.start_run(
            experiment_id=exp_id,
            run_name=f"{run_name_base}_{model_name}",
        ):
            mlflow.set_tag("model_type", "ml")
            mlflow.set_tag("target", target_name)
            mlflow.set_tag("horizon", str(horizon))

            try:
                model.fit(X_train_s, y_train)
                val_pred  = model.predict(X_val_s)
                test_pred = model.predict(X_test_s)
            except Exception as exc:
                logger.warning("Model %s failed: %s", model_name, exc)
                mlflow.end_run(status="FAILED")
                continue

            val_metrics  = compute_all(y_val.values,  val_pred)
            test_metrics = compute_all(y_test.values, test_pred)

            # Log hyperparameters
            if hasattr(model, "get_params"):
                mlflow.log_params(model.get_params())
            mlflow.log_params({"model": model_name, "horizon": horizon})
            mlflow.set_tag("features", _json.dumps(features_full))
            mlflow.set_tag("preprocessing",
                          "pipeline(standard_scaler+ridge)" if model_name == "ridge" else "none")
            mlflow.log_metrics({f"val_{k}": v for k, v in val_metrics.items()})
            mlflow.log_metrics({f"test_{k}": v for k, v in test_metrics.items()})

            # Log the fitted model as an artifact
            mlflow.sklearn.log_model(model, artifact_path="model")

            results[model_name] = {
                "val": val_metrics, "test": test_metrics,
                "val_pred": val_pred.tolist(), "test_pred": test_pred.tolist(),
            }
            logger.info(
                "  %-20s | val_MAE=%8.2f | test_MAE=%8.2f",
                model_name, val_metrics["mae"], test_metrics["mae"]
            )

    # ── FLAML AutoML
    flaml_time = params.get("flaml_time_budget_seconds", 60)
    with mlflow.start_run(
        experiment_id=exp_id,
        run_name=f"{run_name_base}_flaml",
    ):
        mlflow.set_tag("model_type", "automl")
        mlflow.set_tag("target", target_name)
        mlflow.set_tag("horizon", str(horizon))

        try:
            flaml_model, flaml_config = run_flaml(
                X_train_s, y_train, X_val_s, y_val,
                time_budget=flaml_time
            )
            val_pred  = flaml_model.predict(X_val_s)
            test_pred = flaml_model.predict(X_test_s)

            val_metrics  = compute_all(y_val.values,  val_pred)
            test_metrics = compute_all(y_test.values, test_pred)

            mlflow.log_params({
                "model": "flaml",
                "horizon": horizon,
                "flaml_best_estimator": flaml_config["best_estimator"],
                "flaml_time_budget": flaml_time,
            })
            mlflow.log_params(flaml_config.get("best_config", {}))
            mlflow.log_metrics({f"val_{k}": v for k, v in val_metrics.items()})
            mlflow.log_metrics({f"test_{k}": v for k, v in test_metrics.items()})
            mlflow.sklearn.log_model(flaml_model, artifact_path="model")

            results["flaml"] = {
                "val": val_metrics, "test": test_metrics,
                "val_pred": val_pred.tolist(), "test_pred": test_pred.tolist(),
                "flaml_config": flaml_config,
            }
            logger.info(
                "  %-20s | val_MAE=%8.2f | test_MAE=%8.2f | best=%s",
                "flaml", val_metrics["mae"], test_metrics["mae"],
                flaml_config["best_estimator"]
            )
        except Exception as exc:
            logger.warning("FLAML failed: %s", exc)
            mlflow.end_run(status="FAILED")

    return results


# ── Best model selection and registration ────────────────────────────────────

# Models that can be registered (have a loggable sklearn artifact)
REGISTERABLE = {"linear_trend", "ridge", "random_forest", "xgboost", "flaml"}


def select_and_register_best(
    target_name: str,
    horizon: int,
    results: dict,
    client: mlflow.MlflowClient,
) -> str | None:
    """
    Select the model with lowest val_MAE among ALL registerable models
    (baselines included — user decision: a simple model that beats complex
    ones is preferred). naive_last / naive_seasonal are excluded from
    registration because they carry no learnable artifact; they remain
    in MLflow runs as comparison benchmarks.

    The selection uses VALIDATION metrics only. The test set is never
    used for selection.
    Returns the registered model name, or None if registration fails.
    """
    if not results:
        return None

    candidates = {
        k: v for k, v in results.items()
        if k in REGISTERABLE and "val" in v
    }
    if not candidates:
        return None

    best_name = min(candidates, key=lambda k: candidates[k]["val"]["mae"])
    best_val_mae  = candidates[best_name]["val"]["mae"]
    best_test_mae = candidates[best_name]["test"]["mae"]

    logger.info(
        "Best model for %s h%d: %s (val_MAE=%.2f, test_MAE=%.2f)",
        target_name, horizon, best_name, best_val_mae, best_test_mae
    )

    # Find the MLflow run for the best model
    exp = mlflow.get_experiment_by_name("telecompulse-morocco")
    if exp is None:
        return None

    run_name = f"{target_name}_h{horizon}_{best_name}"
    runs = client.search_runs(
        experiment_ids=[exp.experiment_id],
        filter_string=f"tags.mlflow.runName = '{run_name}'",
        order_by=["start_time DESC"],
        max_results=1,
    )
    if not runs:
        logger.warning("Could not find MLflow run for %s", run_name)
        return None

    run_id = runs[0].info.run_id
    model_uri = f"runs:/{run_id}/model"
    registered_name = f"telecompulse-{target_name}-h{horizon}"

    try:
        mv = mlflow.register_model(model_uri=model_uri, name=registered_name)
        # Annotate the version with the selected model identity
        client.set_model_version_tag(
            name=registered_name,
            version=str(mv.version),
            key="selected_model",
            value=best_name,
        )
        client.set_model_version_tag(
            name=registered_name,
            version=str(mv.version),
            key="selection_criterion",
            value="val_mae_all_registerable",
        )
        logger.info("Registered model: %s v%s (selected=%s)",
                    registered_name, mv.version, best_name)
    except Exception as exc:
        logger.warning("Model registration failed: %s", exc)

    return registered_name


# ── Full training run ─────────────────────────────────────────────────────────

def run_training(params_path: Path | None = None) -> dict:
    """
    Train all targets × horizons.
    Returns a full training report dict.
    """
    if params_path is None:
        params_path = PROJECT_ROOT / "params.yaml"

    with open(params_path, encoding="utf-8") as f:
        params = yaml.safe_load(f)

    targets = [t["name"] for t in params["targets"]]
    horizons = params["forecasting"]["horizons"]
    extra_params = {
        "flaml_time_budget_seconds": 30,
    }

    setup_mlflow()
    client = mlflow.MlflowClient()
    full_report: dict = {}

    for target_name in targets:
        full_report[target_name] = {}
        for horizon in horizons:
            results = train_target(target_name, horizon, extra_params)
            if results:
                full_report[target_name][f"h{horizon}"] = results
                select_and_register_best(target_name, horizon, results, client)

    # Save training report
    report_path = REPORTS_DIR / "training_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(full_report, f, ensure_ascii=False, indent=2, default=str)
    logger.info("Training report saved: %s", report_path)

    return full_report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    report = run_training()

    # Print summary table
    print("\n" + "=" * 80)
    print("TRAINING SUMMARY — Best test MAE per target × horizon")
    print("=" * 80)
    for target, horizons_data in report.items():
        for h, models in horizons_data.items():
            if not models:
                continue
            ml_only = {
                k: v for k, v in models.items()
                if "test" in v and k not in ("naive_last", "naive_seasonal")
            }
            if ml_only:
                best = min(ml_only, key=lambda k: ml_only[k]["test"]["mae"])
                print(
                    f"  {target:30s} {h:4s} | best={best:20s} | "
                    f"test_MAE={ml_only[best]['test']['mae']:8.2f}"
                )

"""
TelecomPulse Morocco — Explainability module (SHAP + LIME).

IMPORTANT — SCOPE OF THE EXPLANATIONS
-------------------------------------
SHAP and LIME produce *attributions of the model's output to its input
features*. They are NOT causal statements: a feature with high importance
means the model relied on it, not that it drives the phenomenon in reality.
For forecasting on trend series, the dominant features are lagged values of
the target and the time index, which is expected.

Explainer selection by model type:
  - Linear / Pipeline(scaler + linear)  -> shap.LinearExplainer
  - Tree ensembles (RF, XGBoost, etc.)  -> shap.TreeExplainer
  - Fallback (FLAML-wrapped, unknown)    -> shap.KernelExplainer (sampled)

LIME is used only for LOCAL explanations (individual predictions),
SHAP provides both GLOBAL (mean |SHAP|) and LOCAL explanations.
"""

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

import shap
from lime.lime_tabular import LimeTabularExplainer

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
EXPL_OUT_DIR  = PROJECT_ROOT / "data" / "reports" / "explanations"
EXPL_OUT_DIR.mkdir(parents=True, exist_ok=True)


# ── Explainer selection ───────────────────────────────────────────────────────

def _unwrap_pipeline(model: Any) -> tuple[Any, Any | None]:
    """
    If the model is a sklearn Pipeline ending in a linear estimator,
    return (linear_estimator, scaler). Otherwise (model, None).
    """
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    if isinstance(model, Pipeline):
        names = [s for _, s in model.steps]
        if len(names) == 2 and isinstance(names[0], StandardScaler):
            return names[1], names[0]
    return model, None


def make_shap_explainer(
    model: Any,
    X_background: pd.DataFrame,
):
    """
    Build the SHAP explainer adapted to the model type.
    X_background: training features (used as background distribution).
    """
    est, scaler = _unwrap_pipeline(model)

    # Tree ensembles
    tree_types = ("RandomForest", "XGB", "ExtraTrees", "GradientBoosting",
                  "HistGradientBoosting", "LGBM")
    if any(t in type(est).__name__ for t in tree_types):
        return shap.TreeExplainer(est), "tree", None

    # Linear models (possibly wrapped in a scaling pipeline)
    lin_types = ("Ridge", "LinearRegression", "Lasso", "ElasticNet")
    if any(t in type(est).__name__ for t in lin_types):
        if scaler is not None:
            Xb = pd.DataFrame(
                scaler.transform(X_background),
                columns=X_background.columns,
                index=X_background.index,
            )
        else:
            Xb = X_background
        return shap.LinearExplainer(est, Xb.values), "linear", scaler

    # Fallback: KernelExplainer on a subsample (model-agnostic)
    bg_sample = shap.sample(X_background, min(len(X_background), 30), random_state=42)
    f = lambda arr: model.predict(pd.DataFrame(arr, columns=X_background.columns))
    return shap.KernelExplainer(f, bg_sample), "kernel", None


# ── Global explanations ───────────────────────────────────────────────────────

def global_shap_importance(
    model: Any,
    X_explain: pd.DataFrame,
    X_background: pd.DataFrame,
    top_k: int = 12,
) -> dict:
    """
    Compute global feature importance = mean(|SHAP value|) over X_explain.
    Returns dict with importance ranking and raw values.
    """
    explainer, kind, scaler = make_shap_explainer(model, X_background)

    if kind == "linear" and scaler is not None:
        Xe = pd.DataFrame(
            scaler.transform(X_explain),
            columns=X_explain.columns,
            index=X_explain.index,
        )
    else:
        Xe = X_explain

    if kind == "tree":
        sv = explainer.shap_values(Xe)
    elif kind == "linear":
        sv = explainer.shap_values(Xe.values)
    else:
        sv = explainer.shap_values(Xe.values)

    sv = np.asarray(sv)
    if sv.ndim == 3:  # some versions return (n, features, outputs)
        sv = sv.squeeze(-1)

    mean_abs = np.abs(sv).mean(axis=0)
    order = np.argsort(mean_abs)[::-1]

    result = {
        "explainer_kind": kind,
        "n_explained": len(X_explain),
        "features": X_explain.columns.tolist(),
        "importance": {
            X_explain.columns[i]: float(mean_abs[i]) for i in order[:top_k]
        },
        "raw_shap_abs_mean": [float(v) for v in mean_abs],
    }
    return result


# ── Local explanations ────────────────────────────────────────────────────────

def local_shap_explanation(
    model: Any,
    X_row: pd.DataFrame,          # single or few rows
    X_background: pd.DataFrame,
) -> dict:
    """
    SHAP explanation for specific rows (local).
    Returns per-row feature attributions.
    """
    explainer, kind, scaler = make_shap_explainer(model, X_background)

    if kind == "linear" and scaler is not None:
        Xe = pd.DataFrame(
            scaler.transform(X_row),
            columns=X_row.columns,
            index=X_row.index,
        )
    else:
        Xe = X_row

    if kind == "tree":
        sv = np.asarray(explainer.shap_values(Xe))
    else:
        sv = np.asarray(explainer.shap_values(Xe.values))
    if sv.ndim == 3:
        sv = sv.squeeze(-1)

    base = explainer.expected_value
    if isinstance(base, (list, np.ndarray)):
        base = float(np.ravel(base)[0])

    out = {
        "base_value": float(base) if base is not None else None,
        "predictions": [float(v) for v in model.predict(X_row)],
        "rows": [],
    }
    for i in range(len(X_row)):
        contributions = {
            c: float(sv[i, j]) for j, c in enumerate(X_row.columns)
        }
        top = sorted(contributions.items(), key=lambda kv: abs(kv[1]), reverse=True)
        out["rows"].append({
            "index": i,
            "contributions": dict(top),
        })
    return out


def local_lime_explanation(
    model: Any,
    X_row: pd.DataFrame,
    X_background: pd.DataFrame,
    num_features: int = 6,
) -> dict:
    """
    LIME local explanation for the FIRST row of X_row.
    LIME fits a local surrogate on perturbed samples.
    """
    lime = LimeTabularExplainer(
        training_data=X_background.values,
        feature_names=X_background.columns.tolist(),
        mode="regression",
        discretize_continuous=False,
        random_state=42,
    )
    row = X_row.iloc[0].values
    pred = float(model.predict(X_row.head(1))[0])

    exp = lime.explain_instance(
        data_row=row,
        predict_fn=lambda arr: np.asarray(
            model.predict(pd.DataFrame(arr, columns=X_background.columns))
        ).ravel(),
        num_features=num_features,
    )

    weights = [
        {"feature": f, "weight": float(w), "sign": "+" if w > 0 else "-"}
        for f, w in exp.as_list()
    ]
    return {
        "prediction": pred,
        "lime_weights": weights,
        "note": "LIME surrogate local weights — correlation, not causation",
    }


# ── Full explanation for a registered model ───────────────────────────────────

def explain_registered_model(
    target_name: str,
    horizon: int,
    model: Any,
    model_label: str,
    features_override: list[str] | None = None,
) -> dict:
    """
    Produce the full explanation bundle for one target × horizon:
      - Global SHAP importance
      - Local SHAP for the last 3 test points
      - LIME for the last test point
    Saved as JSON in data/reports/explanations/.

    features_override: for single-feature models (e.g. linear_trend
    registered on ['t'] only), pass ['t'] so the feature set matches.
    """
    from ml.training.train import load_split, extract_xy, FEATURE_COLS

    train_df = pd.read_csv(PROCESSED_DIR / f"{target_name}_h{horizon}_train.csv")
    test_df  = pd.read_csv(PROCESSED_DIR / f"{target_name}_h{horizon}_test.csv")

    if features_override is not None:
        avail = [c for c in features_override if c in train_df.columns]
    else:
        avail = [c for c in FEATURE_COLS if c in train_df.columns]
    X_train, _ = extract_xy(train_df, avail)
    X_test,  _ = extract_xy(test_df, avail)

    report: dict = {
        "target": target_name,
        "horizon": horizon,
        "model": model_label,
        "disclaimer": (
            "SHAP/LIME attributions describe which inputs the model relied on. "
            "They are statistical associations, NOT causal effects."
        ),
    }

    # Global importance
    try:
        gi = global_shap_importance(model, X_test, X_train)
        report["global_shap"] = gi
    except Exception as exc:
        logger.warning("Global SHAP failed for %s h%d: %s", target_name, horizon, exc)
        report["global_shap"] = {"error": str(exc)}

    # Local SHAP — last 3 test rows
    try:
        last_rows = X_test.tail(3)
        li = local_shap_explanation(model, last_rows, X_train)
        li["periods"] = test_df["periode"].tail(3).tolist()
        report["local_shap"] = li
    except Exception as exc:
        logger.warning("Local SHAP failed for %s h%d: %s", target_name, horizon, exc)
        report["local_shap"] = {"error": str(exc)}

    # LIME — last test row
    try:
        lime_exp = local_lime_explanation(model, X_test.tail(1), X_train)
        lime_exp["period"] = test_df["periode"].iloc[-1]
        report["local_lime"] = lime_exp
    except Exception as exc:
        logger.warning("LIME failed for %s h%d: %s", target_name, horizon, exc)
        report["local_lime"] = {"error": str(exc)}

    # Save
    out_path = EXPL_OUT_DIR / f"{target_name}_h{horizon}_explanation.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    logger.info("Explanation saved: %s", out_path.name)

    return report

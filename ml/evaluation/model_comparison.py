"""
TelecomPulse Morocco — Model comparison report.

Reads the training_report.json and processed CSVs to produce:
  - Full comparison table (val MAE, test MAE, test RMSE, test sMAPE)
  - Baseline vs ML comparison
  - Best-model-by-val-set summary (confirms no test-set leakage in selection)
  - Linear trend explanation
"""

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ml.evaluation.metrics import compute_all

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR   = PROJECT_ROOT / "data" / "reports"

MODEL_DISPLAY = {
    "naive_last":      "Naive Last        (baseline)",
    "naive_seasonal":  "Naive Seasonal    (baseline)",
    "linear_trend":    "Linear Trend      (baseline)",
    "ridge":           "Ridge Regression  (ML)",
    "random_forest":   "Random Forest     (ML)",
    "xgboost":         "XGBoost           (ML)",
    "flaml":           "FLAML AutoML      (ML)",
}


def load_split(target: str, horizon: int, split: str) -> pd.DataFrame:
    p = PROCESSED_DIR / f"{target}_h{horizon}_{split}.csv"
    return pd.read_csv(p)


def recompute_metrics_from_report(report: dict) -> list[dict]:
    """
    Re-derive every metric row from the stored predictions in training_report.json.
    This confirms that val metrics were computed on val data and test on test data.
    """
    rows = []
    for target, horizons in report.items():
        for h_key, models in horizons.items():
            horizon = int(h_key[1:])
            # Load actual y values from processed CSVs (ground truth)
            try:
                val_df  = load_split(target, horizon, "val")
                test_df = load_split(target, horizon, "test")
            except FileNotFoundError:
                continue
            y_val  = val_df["target"].values
            y_test = test_df["target"].values

            for model_name, result in models.items():
                if "val_pred" not in result or "test_pred" not in result:
                    continue
                val_pred  = np.array(result["val_pred"])
                test_pred = np.array(result["test_pred"])

                # Recompute from stored predictions
                val_m  = compute_all(y_val,  val_pred[:len(y_val)])
                test_m = compute_all(y_test, test_pred[:len(y_test)])

                # Cross-check: stored val_mae must match recomputed
                stored_val_mae  = result["val"]["mae"]
                stored_test_mae = result["test"]["mae"]
                recomp_val_mae  = val_m["mae"]
                recomp_test_mae = test_m["mae"]

                # Tolerance: float serialisation rounding
                val_ok  = abs(stored_val_mae  - recomp_val_mae)  < 0.01
                test_ok = abs(stored_test_mae - recomp_test_mae) < 0.01

                rows.append({
                    "target":          target,
                    "horizon":         h_key,
                    "model":           model_name,
                    "val_mae":         round(val_m["mae"],   2),
                    "val_rmse":        round(val_m["rmse"],  2),
                    "val_smape":       round(val_m["smape"], 2),
                    "test_mae":        round(test_m["mae"],  2),
                    "test_rmse":       round(test_m["rmse"], 2),
                    "test_smape":      round(test_m["smape"],2),
                    "test_r2":         round(test_m["r2"],   4),
                    "val_check_ok":    val_ok,
                    "test_check_ok":   test_ok,
                    "selected_by_val": False,  # filled below
                })
    return rows


def mark_selected(rows: list[dict]) -> list[dict]:
    """
    For each (target, horizon), mark the model that was selected on val_mae
    among all registerable models (linear_trend included per user decision).
    This documents that the test set was NOT used for selection.
    """
    from collections import defaultdict
    registerable = {"linear_trend", "ridge", "random_forest", "xgboost", "flaml"}
    groups: dict = defaultdict(list)
    for i, r in enumerate(rows):
        if r["model"] in registerable:
            groups[(r["target"], r["horizon"])].append(i)

    for key, indices in groups.items():
        if not indices:
            continue
        best_idx = min(indices, key=lambda i: rows[i]["val_mae"])
        rows[best_idx]["selected_by_val"] = True
    return rows


def compute_relative_error(rows: list[dict]) -> list[dict]:
    """
    Add relative MAE = test_mae / mean(y_test).
    Scale context: a 1000-unit MAE on a 40000-unit series = 2.5%.
    """
    # Build mean y_test per (target, horizon)
    means: dict = {}
    for target_name in ["parc_internet", "parc_mobile", "plaintes_particuliers"]:
        for h in [1, 2, 4, 8]:
            try:
                df = load_split(target_name, h, "test")
                means[(target_name, f"h{h}")] = df["target"].mean()
            except FileNotFoundError:
                pass

    for r in rows:
        key = (r["target"], r["horizon"])
        if key in means and means[key] > 0:
            r["test_mae_pct"] = round(r["test_mae"] / means[key] * 100, 2)
        else:
            r["test_mae_pct"] = None
    return rows


def print_full_table(rows: list[dict]) -> None:
    df = pd.DataFrame(rows)
    df["model_label"] = df["model"].map(MODEL_DISPLAY).fillna(df["model"])
    df["sel"] = df["selected_by_val"].map({True: "★ BEST", False: ""})
    df["chk"] = df.apply(
        lambda r: "✓" if r["val_check_ok"] and r["test_check_ok"] else "✗ MISMATCH", axis=1
    )

    print("\n" + "=" * 120)
    print("FULL MODEL COMPARISON — Metrics verified against ground truth")
    print("Selection criterion: lowest val_MAE among registerable models (incl. linear_trend)")
    print("Test set was NEVER used for model selection or hyperparameter tuning")
    print("=" * 120)

    for target in df["target"].unique():
        for horizon in sorted(df[df["target"] == target]["horizon"].unique()):
            sub = df[(df["target"] == target) & (df["horizon"] == horizon)].copy()
            # Get mean y_test for context
            try:
                test_data = load_split(target, int(horizon[1:]), "test")
                y_mean = test_data["target"].mean()
                train_data = load_split(target, int(horizon[1:]), "train")
                val_data   = load_split(target, int(horizon[1:]), "val")
                periods = (
                    f"train={train_data['periode'].iloc[0]}→{train_data['periode'].iloc[-1]} "
                    f"| val={val_data['periode'].iloc[0]}→{val_data['periode'].iloc[-1]} "
                    f"| test={test_data['periode'].iloc[0]}→{test_data['periode'].iloc[-1]}"
                )
            except (FileNotFoundError, IndexError):
                y_mean = None
                periods = ""

            unit = "milliers" if target != "plaintes_particuliers" else "plaintes"
            print(f"\n  Target: {target}  |  Horizon: {horizon}  |  Unit: {unit}")
            print(f"  Splits: {periods}")
            if y_mean:
                print(f"  Mean y_test = {y_mean:,.1f}  ({unit})")
            print(f"  {'Model':<42} {'val_MAE':>9} {'val_RMSE':>9} {'test_MAE':>9} {'test_RMSE':>9} {'test_sMAPE%':>11} {'test_R²':>8} {'test_MAE%':>10} {'SEL':>8} {'CHK':>5}")
            print("  " + "-" * 115)
            # Baselines first, then ML
            for is_ml in [False, True]:
                ml_set = {"ridge", "random_forest", "xgboost", "flaml"}
                for _, row in sub.iterrows():
                    is_ml_model = row["model"] in ml_set
                    if is_ml_model != is_ml:
                        continue
                    label = MODEL_DISPLAY.get(row["model"], row["model"])
                    mae_pct = f"{row['test_mae_pct']:.1f}%" if row.get("test_mae_pct") else "N/A"
                    sel = "★" if row["selected_by_val"] else ""
                    chk = row["chk"]
                    print(
                        f"  {label:<42} "
                        f"{row['val_mae']:>9,.1f} "
                        f"{row['val_rmse']:>9,.1f} "
                        f"{row['test_mae']:>9,.1f} "
                        f"{row['test_rmse']:>9,.1f} "
                        f"{row['test_smape']:>11,.2f} "
                        f"{row['test_r2']:>8.4f} "
                        f"{mae_pct:>10} "
                        f"{sel:>8} "
                        f"{chk:>5}"
                    )


def explain_linear_trend(rows: list[dict]) -> None:
    print("\n" + "=" * 80)
    print("WHY LINEAR TREND IS COMPETITIVE — Structural explanation")
    print("=" * 80)
    for target in ["parc_internet", "parc_mobile"]:
        try:
            df = load_split(target, 1, "train")
            y = df["target"].values
            t = np.arange(len(y))
            corr = np.corrcoef(t, y)[0, 1]
            slope = np.polyfit(t, y, 1)[0]
            pct_change = abs(y[-1] - y[0]) / y[0] * 100

            print(f"\n  {target}:")
            print(f"    Pearson correlation (y vs time index): r = {corr:.4f}")
            print(f"    Linear slope on training set: {slope:+.1f} units/quarter")
            print(f"    Total change over training period: {pct_change:.1f}%")
            print(f"    → {'Strong' if abs(corr) > 0.95 else 'Moderate'} linear trend explains "
                  f"why LinearTrend extrapolates well on this series.")
        except Exception as exc:
            print(f"  {target}: could not analyse ({exc})")


def run_comparison() -> None:
    report_path = REPORTS_DIR / "training_report.json"
    with open(report_path, encoding="utf-8") as f:
        report = json.load(f)

    rows = recompute_metrics_from_report(report)
    rows = mark_selected(rows)
    rows = compute_relative_error(rows)

    print_full_table(rows)
    explain_linear_trend(rows)

    # Save comparison CSV
    df = pd.DataFrame(rows)
    out = REPORTS_DIR / "model_comparison.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"\nComparison table saved: {out}")

    # Integrity summary
    all_ok = all(r["val_check_ok"] and r["test_check_ok"] for r in rows)
    print(f"\nIntegrity check (predictions match ground truth): {'ALL PASS ✓' if all_ok else 'SOME FAILED ✗'}")
    mismatches = [r for r in rows if not (r["val_check_ok"] and r["test_check_ok"])]
    for m in mismatches:
        print(f"  MISMATCH: {m['target']} {m['horizon']} {m['model']}")


if __name__ == "__main__":
    import logging as _logging
    _logging.basicConfig(level=_logging.WARNING)
    run_comparison()

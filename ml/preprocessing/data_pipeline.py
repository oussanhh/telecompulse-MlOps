"""
TelecomPulse Morocco — Data preparation pipeline.

Steps:
  1. Parse all raw XLSX files via anrt_parser
  2. Validate data quality
  3. Save interim tidy files (one per dataset)
  4. Build processed datasets ready for ML (with feature engineering)
  5. Save processed datasets
"""

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from ml.preprocessing.anrt_parser import parse_anrt_file, INDICATOR_REGISTRY

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "data" / "reports"


# ── File manifest ─────────────────────────────────────────────────────────────

DATASETS: dict[str, str] = {
    "plaintes":           "plaintes.xlsx",
    "parc_internet":      "parc_internet.xlsx",
    "indicateurs_qos":    "indicateurs_qos.xlsx",
    "parc_mobile":        "parc_mobile.xlsx",
    "portabilite_mobile": "portabilite_mobile.xlsx",
    "trafic_voix_sms":    "trafic_voix_sms.xlsx",
    "usage_moyen":        "usage_moyen.xlsx",
    "arpm_facture":       "arpm_facture.xlsx",
    "telephonie_fixe":    "telephonie_fixe.xlsx",
}

# ML target definitions — column name + source dataset
ML_TARGETS = {
    "parc_internet": {
        "dataset": "parc_internet",
        "column": "parc_internet_global",
        "description": "Parc Internet global (milliers)",
    },
    "parc_mobile": {
        "dataset": "parc_mobile",
        "column": "parc_mobile_global",
        "description": "Parc téléphonie mobile global (milliers)",
    },
    "plaintes_particuliers": {
        "dataset": "plaintes",
        "column": "plaintes_particuliers",
        "description": "Plaintes des consommateurs particuliers",
    },
}


# ── Step 1 — Parse raw files ──────────────────────────────────────────────────

def parse_all_raw() -> dict[str, pd.DataFrame]:
    """Parse every raw XLSX into a tidy DataFrame. Never modifies raw files."""
    parsed: dict[str, pd.DataFrame] = {}
    for key, filename in DATASETS.items():
        path = RAW_DIR / filename
        if not path.exists():
            logger.warning("Raw file not found: %s", path)
            continue
        try:
            df = parse_anrt_file(path, key)
            parsed[key] = df
        except Exception as exc:
            logger.error("Failed to parse %s: %s", filename, exc)
            raise
    return parsed


# ── Step 2 — Validation ───────────────────────────────────────────────────────

def validate_dataset(df: pd.DataFrame, key: str) -> list[str]:
    """
    Validate a tidy DataFrame. Returns list of warning strings.
    Raises ValueError for critical problems.
    """
    warnings: list[str] = []

    if df.empty:
        raise ValueError(f"{key}: DataFrame is empty after parsing")

    # Check period column exists
    if key != "indicateurs_qos" and "periode" not in df.columns:
        raise ValueError(f"{key}: 'periode' column missing")

    # Check for duplicate periods
    if "periode" in df.columns:
        dups = df["periode"].duplicated().sum()
        if dups > 0:
            raise ValueError(f"{key}: {dups} duplicate periods found")

    # Check numeric columns are actually numeric
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in num_cols:
        all_nan = df[col].isna().all()
        if all_nan:
            warnings.append(f"{key}.{col}: column is entirely NaN")

    return warnings


# ── Step 3 — Save interim ─────────────────────────────────────────────────────

def save_interim(parsed: dict[str, pd.DataFrame]) -> None:
    """Save tidy intermediate CSVs to data/interim/."""
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    for key, df in parsed.items():
        out = INTERIM_DIR / f"{key}_tidy.csv"
        df.to_csv(out, index=False, encoding="utf-8-sig")
        logger.info("Saved interim: %s (%d rows)", out.name, len(df))


# ── Step 4 — Feature engineering ─────────────────────────────────────────────

def build_lag_features(series: pd.Series, lags: list[int]) -> pd.DataFrame:
    """
    Build lag features for a univariate time series.
    Returns a DataFrame with the original series + lag columns.
    No data leakage: lags are strictly past values.
    """
    df = pd.DataFrame({"y": series.values})
    df.index = series.index
    for lag in lags:
        df[f"y_lag_{lag}"] = df["y"].shift(lag)
    return df


def build_time_features(df_tidy: pd.DataFrame) -> pd.DataFrame:
    """Add seasonal and trend features from 'trimestre' and 't' columns."""
    df = df_tidy.copy()
    # Quarter dummies (Q1=base)
    for q in [2, 3, 4]:
        df[f"q{q}"] = (df["trimestre"] == q).astype(int)
    # Trend normalized [0,1]
    t_min, t_max = df["t"].min(), df["t"].max()
    if t_max > t_min:
        df["t_norm"] = (df["t"] - t_min) / (t_max - t_min)
    else:
        df["t_norm"] = 0.0
    return df


def build_ml_dataset(
    df_tidy: pd.DataFrame,
    target_col: str,
    lags: list[int],
    horizon: int = 1,
) -> pd.DataFrame:
    """
    Build the supervised ML dataset for a given target.

    For one-step-ahead forecasting:
        X = [lag features, time features] at time t
        y = target value at time t + horizon

    horizon=1 means predict next quarter.
    horizon=4 means predict 4 quarters ahead (direct strategy).
    """
    df = df_tidy.copy()
    target = df[target_col].copy()

    # Shift target forward by horizon (direct multi-step)
    df["target"] = target.shift(-horizon)

    # Build lag features (based on t, not on t+horizon to avoid leakage)
    for lag in lags:
        df[f"y_lag_{lag}"] = target.shift(lag)

    # Time features
    df = build_time_features(df)

    # Drop rows where target is NaN (end of series) or any lag is NaN (start)
    lag_cols = [f"y_lag_{l}" for l in lags]
    feature_cols = lag_cols + ["t", "t_norm", "q2", "q3", "q4", "annee", "trimestre"]

    # Keep only rows where all features AND target are available
    df_ml = df[feature_cols + ["target", "periode"]].dropna()

    return df_ml


# ── Step 5 — Train/val/test split ─────────────────────────────────────────────

def chronological_split(
    df_ml: pd.DataFrame,
    train_end: str,
    val_end: str,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Split by period label. Strictly chronological — no random shuffling.

    train_end / val_end : e.g. "T4-2021"
    Returns (train, val, test) DataFrames.
    """

    def period_to_int(p: str) -> int:
        """Convert 'TQ-YYYY' to a sortable integer."""
        parts = p.split("-")
        return int(parts[1]) * 10 + int(parts[0][1:])

    train_end_int = period_to_int(train_end)
    val_end_int = period_to_int(val_end)

    df_ml = df_ml.copy()
    df_ml["_p"] = df_ml["periode"].apply(period_to_int)

    train = df_ml[df_ml["_p"] <= train_end_int].drop(columns=["_p"])
    val   = df_ml[(df_ml["_p"] > train_end_int) & (df_ml["_p"] <= val_end_int)].drop(columns=["_p"])
    test  = df_ml[df_ml["_p"] > val_end_int].drop(columns=["_p"])

    logger.info(
        "Split — train: %d, val: %d, test: %d (total: %d)",
        len(train), len(val), len(test), len(df_ml)
    )
    return train, val, test


# ── Step 6 — Save processed ───────────────────────────────────────────────────

def save_processed(
    df_ml: pd.DataFrame,
    target_name: str,
    horizon: int,
    split: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    """Save ML-ready datasets to data/processed/."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    prefix = f"{target_name}_h{horizon}"
    df_ml.to_csv(PROCESSED_DIR / f"{prefix}_full.csv", index=False, encoding="utf-8-sig")
    split[0].to_csv(PROCESSED_DIR / f"{prefix}_train.csv", index=False, encoding="utf-8-sig")
    split[1].to_csv(PROCESSED_DIR / f"{prefix}_val.csv",   index=False, encoding="utf-8-sig")
    split[2].to_csv(PROCESSED_DIR / f"{prefix}_test.csv",  index=False, encoding="utf-8-sig")
    logger.info(
        "Saved processed: %s — train=%d, val=%d, test=%d",
        prefix, len(split[0]), len(split[1]), len(split[2])
    )


# ── Main pipeline ─────────────────────────────────────────────────────────────

def run_pipeline(params_path: Path | None = None) -> dict:
    """
    Full data preparation pipeline.
    Returns a summary dict describing what was produced.
    """
    if params_path is None:
        params_path = PROJECT_ROOT / "params.yaml"

    with open(params_path, encoding="utf-8") as f:
        params = yaml.safe_load(f)

    split_params = params["split"]
    lag_features = params["forecasting"]["lag_features"]
    horizons = params["forecasting"]["horizons"]

    summary = {"datasets": {}, "ml_datasets": {}, "warnings": []}

    # ── Parse all raw files
    logger.info("Step 1: Parsing raw files...")
    parsed = parse_all_raw()
    summary["datasets"] = {k: {"rows": len(v), "cols": v.shape[1]} for k, v in parsed.items()}

    # ── Validate
    logger.info("Step 2: Validating...")
    all_warnings = []
    for key, df in parsed.items():
        try:
            warnings = validate_dataset(df, key)
            all_warnings.extend(warnings)
        except ValueError as exc:
            logger.error("Validation failed for %s: %s", key, exc)
            raise
    summary["warnings"] = all_warnings

    # ── Save interim
    logger.info("Step 3: Saving interim files...")
    save_interim(parsed)

    # ── Build ML datasets for each target × each horizon
    logger.info("Step 4: Building ML datasets...")
    for target_name, target_meta in ML_TARGETS.items():
        ds_key = target_meta["dataset"]
        col = target_meta["column"]
        df_tidy = parsed[ds_key]

        if col not in df_tidy.columns:
            logger.error("Column '%s' not found in %s", col, ds_key)
            continue

        sp = split_params.get(target_name, split_params.get(ds_key, {}))
        if not sp:
            logger.warning("No split params for %s, skipping", target_name)
            continue

        train_end = sp["train_end"]
        val_end = sp["val_end"]

        summary["ml_datasets"][target_name] = {}

        for horizon in horizons:
            df_ml = build_ml_dataset(df_tidy, col, lag_features, horizon=horizon)
            if len(df_ml) < 10:
                logger.warning(
                    "Only %d usable samples for %s h=%d — skipping",
                    len(df_ml), target_name, horizon
                )
                continue
            split = chronological_split(df_ml, train_end, val_end)
            if len(split[0]) < 5 or len(split[2]) < 2:
                logger.warning(
                    "Insufficient train/test size for %s h=%d — skipping",
                    target_name, horizon
                )
                continue
            save_processed(df_ml, target_name, horizon, split)
            summary["ml_datasets"][target_name][f"h{horizon}"] = {
                "total_samples": len(df_ml),
                "train": len(split[0]),
                "val": len(split[1]),
                "test": len(split[2]),
                "train_period": f"{split[0]['periode'].iloc[0]} → {split[0]['periode'].iloc[-1]}",
                "val_period":   f"{split[1]['periode'].iloc[0]} → {split[1]['periode'].iloc[-1]}" if len(split[1]) else "empty",
                "test_period":  f"{split[2]['periode'].iloc[0]} → {split[2]['periode'].iloc[-1]}" if len(split[2]) else "empty",
            }

    # Save summary
    summary_path = REPORTS_DIR / "pipeline_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=str)
    logger.info("Pipeline summary saved to %s", summary_path)

    return summary


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    result = run_pipeline()
    print("\n=== Pipeline Summary ===")
    print(json.dumps(result, indent=2, default=str))

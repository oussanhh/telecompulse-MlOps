"""
Tests for the data preparation pipeline.
Verifies the processed outputs without re-running the full pipeline.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path

from ml.preprocessing.data_pipeline import (
    chronological_split,
    build_ml_dataset,
    build_time_features,
    build_lag_features,
    validate_dataset,
)

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
INTERIM_DIR   = Path(__file__).resolve().parents[2] / "data" / "interim"

pytestmark = pytest.mark.skipif(
    not (PROCESSED_DIR / "parc_internet_h1_train.csv").exists(),
    reason="Processed files not present — run data_pipeline.py first"
)


class TestChronologicalSplit:
    def _make_df(self, periods):
        return pd.DataFrame({
            "periode": periods,
            "target": range(len(periods)),
            "y_lag_1": range(len(periods)),
        })

    def test_no_overlap(self):
        periods = [f"T{(i%4)+1}-{2006 + i//4}" for i in range(40)]
        df = self._make_df(periods)
        train, val, test = chronological_split(df, "T4-2011", "T4-2013")
        train_set = set(train["periode"])
        val_set   = set(val["periode"])
        test_set  = set(test["periode"])
        assert train_set.isdisjoint(val_set), "Train and val overlap!"
        assert train_set.isdisjoint(test_set), "Train and test overlap!"
        assert val_set.isdisjoint(test_set), "Val and test overlap!"

    def test_temporal_order(self):
        """All train periods must come before all val periods."""
        periods = [f"T{(i%4)+1}-{2010 + i//4}" for i in range(24)]
        df = self._make_df(periods)
        train, val, _ = chronological_split(df, "T4-2013", "T4-2015")

        def to_int(p):
            parts = p.split("-")
            return int(parts[1]) * 10 + int(parts[0][1:])

        if len(train) > 0 and len(val) > 0:
            max_train = max(to_int(p) for p in train["periode"])
            min_val   = min(to_int(p) for p in val["periode"])
            assert max_train < min_val, "Train period extends beyond val start"

    def test_complete_coverage(self):
        """All rows must end up in exactly one split."""
        periods = [f"T{(i%4)+1}-{2010 + i//4}" for i in range(24)]
        df = self._make_df(periods)
        train, val, test = chronological_split(df, "T4-2013", "T4-2015")
        assert len(train) + len(val) + len(test) == len(df)


class TestBuildLagFeatures:
    def test_lag_values(self):
        s = pd.Series([10.0, 20.0, 30.0, 40.0, 50.0])
        result = build_lag_features(s, lags=[1, 2])
        assert result["y_lag_1"].iloc[2] == 20.0
        assert result["y_lag_2"].iloc[2] == 10.0

    def test_lag_introduces_nan_at_start(self):
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        result = build_lag_features(s, lags=[1])
        assert pd.isna(result["y_lag_1"].iloc[0])

    def test_no_leakage(self):
        """Lag-1 at position t must equal y at position t-1, not t."""
        s = pd.Series(list(range(10)), dtype=float)
        result = build_lag_features(s, lags=[1])
        for i in range(1, len(s)):
            assert result["y_lag_1"].iloc[i] == s.iloc[i - 1]


class TestBuildTimeFeatures:
    def _make_tidy(self):
        return pd.DataFrame({
            "periode": ["T1-2010", "T2-2010", "T3-2010", "T4-2010"],
            "annee":    [2010, 2010, 2010, 2010],
            "trimestre":[1, 2, 3, 4],
            "t":        [40, 41, 42, 43],
        })

    def test_quarter_dummies_created(self):
        df = build_time_features(self._make_tidy())
        assert "q2" in df.columns
        assert "q3" in df.columns
        assert "q4" in df.columns

    def test_q1_is_base(self):
        df = build_time_features(self._make_tidy())
        # Q1 row: q2=q3=q4=0
        q1_row = df[df["trimestre"] == 1].iloc[0]
        assert q1_row["q2"] == 0
        assert q1_row["q3"] == 0
        assert q1_row["q4"] == 0

    def test_q2_flag(self):
        df = build_time_features(self._make_tidy())
        q2_row = df[df["trimestre"] == 2].iloc[0]
        assert q2_row["q2"] == 1

    def test_t_norm_range(self):
        df = build_time_features(self._make_tidy())
        assert df["t_norm"].between(0, 1).all()


class TestProcessedFiles:
    @pytest.mark.parametrize("target,horizon", [
        ("parc_internet", 1),
        ("parc_internet", 4),
        ("parc_mobile",   1),
        ("parc_mobile",   4),
        ("plaintes_particuliers", 1),
    ])
    def test_files_exist(self, target, horizon):
        for split in ["train", "val", "test"]:
            p = PROCESSED_DIR / f"{target}_h{horizon}_{split}.csv"
            assert p.exists(), f"Missing: {p.name}"

    @pytest.mark.parametrize("target,horizon", [
        ("parc_internet", 1),
        ("parc_mobile", 1),
    ])
    def test_no_data_leakage(self, target, horizon):
        """Test periods in test set must not appear in train set."""
        train = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_train.csv")
        test  = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_test.csv")
        overlap = set(train["periode"]) & set(test["periode"])
        assert len(overlap) == 0, f"Data leakage: {overlap}"

    @pytest.mark.parametrize("target,horizon", [
        ("parc_internet", 1),
        ("parc_mobile", 1),
    ])
    def test_target_not_nan(self, target, horizon):
        for split in ["train", "val", "test"]:
            df = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_{split}.csv")
            nan_count = df["target"].isna().sum()
            assert nan_count == 0, f"{target} h{horizon} {split}: {nan_count} NaN targets"

    @pytest.mark.parametrize("target,horizon", [
        ("parc_internet", 1),
        ("parc_mobile", 1),
    ])
    def test_chronological_order(self, target, horizon):
        """Periods within each split must be in ascending order."""
        def to_int(p):
            parts = p.split("-")
            return int(parts[1]) * 10 + int(parts[0][1:])

        for split in ["train", "val", "test"]:
            df = pd.read_csv(PROCESSED_DIR / f"{target}_h{horizon}_{split}.csv")
            if len(df) < 2:
                continue
            ints = df["periode"].apply(to_int).tolist()
            assert ints == sorted(ints), f"{target} h{horizon} {split}: periods not in order"

    def test_interim_files_exist(self):
        for key in ["plaintes", "parc_internet", "parc_mobile",
                    "indicateurs_qos", "telephonie_fixe"]:
            p = INTERIM_DIR / f"{key}_tidy.csv"
            assert p.exists(), f"Missing interim file: {p.name}"


class TestValidateDataset:
    def test_empty_raises(self):
        df_empty = pd.DataFrame()
        with pytest.raises(ValueError, match="empty"):
            validate_dataset(df_empty, "test")

    def test_duplicate_periods_raises(self):
        df = pd.DataFrame({
            "periode": ["T1-2020", "T1-2020"],
            "value": [1, 2],
        })
        with pytest.raises(ValueError, match="duplicate"):
            validate_dataset(df, "test")

    def test_valid_dataset_passes(self):
        df = pd.DataFrame({
            "periode": ["T1-2020", "T2-2020"],
            "value": [1.0, 2.0],
        })
        warnings = validate_dataset(df, "test")
        assert isinstance(warnings, list)

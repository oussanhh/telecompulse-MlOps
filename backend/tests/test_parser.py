"""
Tests for the ANRT parser.
Verifies that every raw XLSX file is parsed into a correctly-structured
tidy DataFrame. Tests run against the actual downloaded files.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path

from ml.preprocessing.anrt_parser import parse_anrt_file, _is_valid_period

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

# Skip all tests if raw files are not present (CI without data)
pytestmark = pytest.mark.skipif(
    not (RAW_DIR / "plaintes.xlsx").exists(),
    reason="Raw data files not present"
)


class TestPeriodValidator:
    def test_valid_periods(self):
        for p in ["T1-2006", "T4-2026", "T2-2019", "T3-2010"]:
            assert _is_valid_period(p), f"{p} should be valid"

    def test_invalid_periods(self):
        for p in ["T5-2006", "2006", "T1-199", "X1-2006", "", "NaN"]:
            assert not _is_valid_period(p), f"{p} should be invalid"


class TestPlaintesParser:
    @pytest.fixture(scope="class")
    def df(self):
        return parse_anrt_file(RAW_DIR / "plaintes.xlsx", "plaintes")

    def test_shape(self, df):
        assert len(df) == 31, f"Expected 31 rows, got {len(df)}"
        assert "plaintes_particuliers" in df.columns

    def test_no_duplicate_periods(self, df):
        assert df["periode"].duplicated().sum() == 0

    def test_period_format(self, df):
        for p in df["periode"]:
            assert _is_valid_period(p), f"Invalid period: {p}"

    def test_time_features_present(self, df):
        for col in ["annee", "trimestre", "t"]:
            assert col in df.columns, f"Missing time feature: {col}"

    def test_annee_range(self, df):
        assert df["annee"].min() >= 2019
        assert df["annee"].max() <= 2026

    def test_trimestre_range(self, df):
        assert df["trimestre"].between(1, 4).all()

    def test_target_column_no_all_nan(self, df):
        assert df["plaintes_particuliers"].notna().sum() > 0

    def test_target_values_positive(self, df):
        vals = df["plaintes_particuliers"].dropna()
        assert (vals >= 0).all(), "Plaintes should be non-negative"


class TestParcInternetParser:
    @pytest.fixture(scope="class")
    def df(self):
        return parse_anrt_file(RAW_DIR / "parc_internet.xlsx", "parc_internet")

    def test_shape(self, df):
        assert len(df) == 83, f"Expected 83 rows, got {len(df)}"

    def test_global_indicator_complete(self, df):
        """parc_internet_global (Q) should have no missing values."""
        assert df["parc_internet_global"].notna().all(), \
            "parc_internet_global should have no NaN"

    def test_global_indicator_trend(self, df):
        """The global Internet park should show long-term growth."""
        vals = df["parc_internet_global"].values
        # Compare first third to last third — net growth expected
        first_mean = vals[:len(vals)//3].mean()
        last_mean  = vals[-len(vals)//3:].mean()
        assert last_mean > first_mean * 2, \
            f"Expected significant growth: first={first_mean:.0f}, last={last_mean:.0f}"

    def test_taux_penetration_range(self, df):
        taux = df["taux_penetration_internet"].dropna()
        assert (taux >= 0).all()
        assert (taux <= 2).all(), "Penetration rate unexpectedly > 200%"

    def test_first_period(self, df):
        assert df["periode"].iloc[0] == "T1-2006"

    def test_last_period(self, df):
        assert df["periode"].iloc[-1] == "T3-2026"


class TestParcMobileParser:
    @pytest.fixture(scope="class")
    def df(self):
        return parse_anrt_file(RAW_DIR / "parc_mobile.xlsx", "parc_mobile")

    def test_shape(self, df):
        assert len(df) == 83

    def test_global_complete(self, df):
        assert df["parc_mobile_global"].notna().all()

    def test_penetration_above_one(self, df):
        """Morocco mobile penetration > 100% is normal (multiple SIMs)."""
        late_taux = df[df["annee"] >= 2010]["taux_penetration_mobile"].dropna()
        assert (late_taux > 1.0).any(), "Expected penetration > 1.0 after 2010"


class TestQoSParser:
    @pytest.fixture(scope="class")
    def df(self):
        return parse_anrt_file(RAW_DIR / "indicateurs_qos.xlsx", "indicateurs_qos")

    def test_shape(self, df):
        assert len(df) == 9, f"QoS should have 9 annual rows, got {len(df)}"

    def test_year_range(self, df):
        assert df["annee_qos"].min() == 2017
        assert df["annee_qos"].max() == 2025

    def test_taux_reussite_range(self, df):
        tr = df["taux_reussite_voix_national"].dropna()
        assert (tr >= 0.90).all(), "Call success rate below 90%"
        assert (tr <= 1.0).all(), "Call success rate above 100%"

    def test_debit_download_increases(self, df):
        """Download speed should generally increase over the years."""
        dl = df.sort_values("annee_qos")["debit_download_national"].dropna()
        assert dl.iloc[-1] > dl.iloc[0], "Download speed should increase"


class TestOtherParsers:
    @pytest.mark.parametrize("key,filename,min_rows,required_col", [
        ("portabilite_mobile", "portabilite_mobile.xlsx", 40, "flux_portabilite"),
        ("trafic_voix_sms",    "trafic_voix_sms.xlsx",    80, "trafic_voix_mobile"),
        ("usage_moyen",        "usage_moyen.xlsx",         60, "usage_mobile_global"),
        ("arpm_facture",       "arpm_facture.xlsx",        60, "arpm_mobile"),
        ("telephonie_fixe",    "telephonie_fixe.xlsx",     80, "fixe_global"),
    ])
    def test_basic_parse(self, key, filename, min_rows, required_col):
        df = parse_anrt_file(RAW_DIR / filename, key)
        assert len(df) >= min_rows, f"{key}: expected >={min_rows} rows, got {len(df)}"
        assert required_col in df.columns, f"{key}: missing column '{required_col}'"
        assert df[required_col].notna().sum() > 0, f"{key}.{required_col}: all NaN"

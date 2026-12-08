"""
Tests for the baseline forecasting models.
"""
import pytest
import numpy as np
import pandas as pd
from ml.training.baselines import NaiveLast, NaiveSeasonal, LinearTrend, get_all_baselines


def _make_data(n=20):
    """Create a simple linear series for testing."""
    t = np.arange(n, dtype=float)
    y = 100.0 + 5.0 * t  # clean linear trend
    df = pd.DataFrame({
        "t": t,
        "y_lag_1": pd.Series(y).shift(1),
        "y_lag_4": pd.Series(y).shift(4),
    }).dropna()
    y_trimmed = pd.Series(y[4:], name="y")
    return df.reset_index(drop=True), y_trimmed.reset_index(drop=True)


class TestNaiveLast:
    def test_predicts_last_train_value(self):
        X_train, y_train = _make_data(10)
        X_test,  _       = _make_data(5)
        model = NaiveLast()
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        assert all(p == y_train.iloc[-1] for p in preds)

    def test_output_length(self):
        X_train, y_train = _make_data(10)
        X_test,  _       = _make_data(5)
        model = NaiveLast().fit(X_train, y_train)
        preds = model.predict(X_test)
        assert len(preds) == len(X_test)


class TestNaiveSeasonal:
    def test_uses_lag4(self):
        X, y = _make_data(20)
        model = NaiveSeasonal().fit(X, y)
        preds = model.predict(X)
        np.testing.assert_array_equal(preds, X["y_lag_4"].values)

    def test_raises_without_lag4(self):
        X = pd.DataFrame({"t": [1, 2, 3], "y_lag_1": [10, 11, 12]})
        y = pd.Series([10, 11, 12])
        model = NaiveSeasonal().fit(X, y)
        with pytest.raises(ValueError, match="y_lag_4"):
            model.predict(X)


class TestLinearTrend:
    def test_fit_linear_series(self):
        """Should predict well on a perfectly linear series."""
        t = np.arange(20, dtype=float)
        y = 50.0 + 3.0 * t
        X_train = pd.DataFrame({"t": t[:15]})
        y_train = pd.Series(y[:15])
        X_test  = pd.DataFrame({"t": t[15:]})
        y_test  = y[15:]
        model = LinearTrend().fit(X_train, y_train)
        preds = model.predict(X_test)
        np.testing.assert_allclose(preds, y_test, rtol=1e-5)

    def test_raises_without_t(self):
        X = pd.DataFrame({"y_lag_1": [1, 2, 3]})
        y = pd.Series([1, 2, 3])
        model = LinearTrend()
        with pytest.raises(ValueError, match="'t'"):
            model.fit(X, y)


class TestGetAllBaselines:
    def test_returns_three(self):
        baselines = get_all_baselines()
        assert len(baselines) == 3

    def test_all_have_name(self):
        for b in get_all_baselines():
            assert hasattr(b, "name")
            assert isinstance(b.name, str)

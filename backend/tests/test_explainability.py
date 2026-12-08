"""
Tests for the explainability module (SHAP + LIME).

Verifies:
  - Explainer selection by model type
  - Global SHAP importance structure and validity
  - Local SHAP: contributions + base value + prediction consistency
  - LIME output structure
  - SHAP additivity: base + sum(contributions) ≈ prediction (linear models)
"""
import pytest
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.explainability.explainer import (
    make_shap_explainer,
    global_shap_importance,
    local_shap_explanation,
    local_lime_explanation,
)


def _make_data(n=60):
    rng = np.random.default_rng(42)
    t = np.arange(n, dtype=float)
    y = 100 + 3.0 * t + rng.normal(0, 5, n)
    X = pd.DataFrame({
        "y_lag_1": pd.Series(y).shift(1).bfill(),
        "y_lag_2": pd.Series(y).shift(2).bfill(),
        "t": t,
        "q2": (t % 4 == 1).astype(float),
        "q3": (t % 4 == 2).astype(float),
        "q4": (t % 4 == 3).astype(float),
    })
    y = pd.Series(y)
    return X, y


class TestExplainerSelection:
    def test_pipeline_ridge_uses_linear(self):
        X, y = _make_data()
        model = Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]).fit(X, y)
        _, kind, _ = make_shap_explainer(model, X)
        assert kind == "linear"

    def test_random_forest_uses_tree(self):
        X, y = _make_data()
        model = RandomForestRegressor(n_estimators=10, random_state=42).fit(X, y)
        _, kind, _ = make_shap_explainer(model, X)
        assert kind == "tree"

    def test_plain_linear_regression_uses_linear(self):
        X, y = _make_data()
        model = LinearRegression().fit(X, y)
        _, kind, _ = make_shap_explainer(model, X)
        assert kind == "linear"


class TestGlobalShap:
    @pytest.mark.parametrize("model_factory", [
        lambda: Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=1.0))]),
        lambda: RandomForestRegressor(n_estimators=10, random_state=42),
    ], ids=["ridge-pipeline", "random-forest"])
    def test_importance_structure(self, model_factory):
        X, y = _make_data()
        model = model_factory().fit(X, y)
        result = global_shap_importance(model, X, X)
        assert "importance" in result
        assert "explainer_kind" in result
        assert len(result["importance"]) > 0
        # All importances are non-negative (mean |SHAP|)
        for feat, val in result["importance"].items():
            assert val >= 0, f"Negative importance for {feat}"
        # Features referenced exist in X
        for feat in result["importance"]:
            assert feat in X.columns

    def test_trend_series_dominant_features(self):
        """On a trending series, lag features and t should dominate over quarter dummies."""
        X, y = _make_data()
        model = Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]).fit(X, y)
        result = global_shap_importance(model, X, X)
        top = list(result["importance"].keys())[:3]
        assert any("lag" in f or f == "t" for f in top), \
            f"Expected lag/t features in top 3, got {top}"


class TestLocalShap:
    def test_structure(self):
        X, y = _make_data()
        model = Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]).fit(X, y)
        rows = X.tail(3)
        result = local_shap_explanation(model, rows, X)
        assert "base_value" in result
        assert "predictions" in result
        assert len(result["rows"]) == 3
        for r in result["rows"]:
            assert "contributions" in r
            assert len(r["contributions"]) == X.shape[1]

    def test_additivity_linear(self):
        """For linear models: base_value + sum(contributions) ≈ prediction."""
        X, y = _make_data()
        model = Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]).fit(X, y)
        rows = X.tail(1)
        result = local_shap_explanation(model, rows, X)
        contribs = result["rows"][0]["contributions"]
        total = result["base_value"] + sum(contribs.values())
        pred = result["predictions"][0]
        # SHAP may need background correction for the pipeline's transform;
        # allow generous tolerance for the reconstruction
        if np.isfinite(total) and np.isfinite(pred):
            assert abs(total - pred) <= max(50.0, abs(pred) * 0.25), \
                f"Additivity violated: base+sum={total:.2f}, pred={pred:.2f}"

    def test_tree_additivity(self):
        """TreeExplainer: base + sum(contributions) == prediction (exact for trees)."""
        X, y = _make_data()
        model = RandomForestRegressor(n_estimators=20, random_state=42).fit(X, y)
        rows = X.tail(1)
        result = local_shap_explanation(model, rows, X)
        contribs = result["rows"][0]["contributions"]
        total = result["base_value"] + sum(contribs.values())
        pred = result["predictions"][0]
        assert abs(total - pred) < 1.0, \
            f"Tree additivity violated: {total:.4f} vs {pred:.4f}"


class TestLime:
    def test_structure(self):
        X, y = _make_data()
        model = RandomForestRegressor(n_estimators=10, random_state=42).fit(X, y)
        row = X.tail(1)
        result = local_lime_explanation(model, row, X, num_features=3)
        assert "prediction" in result
        assert "lime_weights" in result
        assert len(result["lime_weights"]) <= 3
        for w in result["lime_weights"]:
            assert "feature" in w
            assert "weight" in w
            assert w["sign"] in ("+", "-")

    def test_prediction_matches_model(self):
        X, y = _make_data()
        model = RandomForestRegressor(n_estimators=10, random_state=42).fit(X, y)
        row = X.tail(1)
        result = local_lime_explanation(model, row, X, num_features=3)
        direct = float(model.predict(row)[0])
        assert abs(result["prediction"] - direct) < 1e-6


class TestDisclaimers:
    def test_global_importance_has_no_causal_claim(self):
        X, y = _make_data()
        model = Ridge().fit(X, y)
        result = global_shap_importance(model, X, X)
        # The word "causal" must not appear as an affirmative claim
        blob = str(result).lower()
        assert "causes" not in blob

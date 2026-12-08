"""
TelecomPulse Morocco — API endpoint tests.

Uses FastAPI TestClient (in-process, no live server needed).
Hits the REAL MLflow registry, REAL processed data, REAL models.
"""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from app.main import app

# The full test suite requires the MLflow registry and processed data
pytestmark = pytest.mark.skipif(
    not (PROJECT_ROOT / "mlruns" / "mlflow.db").exists(),
    reason="MLflow registry not present",
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


class TestHealth:
    def test_root_health(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["mlflow_registry"] == "reachable"

    def test_v1_health(self, client):
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


class TestDatasets:
    def test_list(self, client):
        r = client.get("/api/v1/datasets")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] == 9
        keys = {d["key"] for d in body["datasets"]}
        assert "parc_internet" in keys
        assert "plaintes" in keys

    def test_provenance_present(self, client):
        r = client.get("/api/v1/datasets")
        for d in r.json()["datasets"]:
            assert d["source_url"].startswith("https://data.gov.ma")
            assert d["producer"] == "ANRT"


class TestIndicators:
    def test_catalog(self, client):
        r = client.get("/api/v1/indicators")
        assert r.status_code == 200
        datasets = {d["dataset"] for d in r.json()["datasets"]}
        assert "parc_internet" in datasets
        assert "trafic_voix_sms" in datasets

    def test_parc_internet_series(self, client):
        r = client.get("/api/v1/indicators/parc_internet")
        assert r.status_code == 200
        body = r.json()
        assert body["n_points"] > 50
        keys = {i["key"] for i in body["indicators"]}
        assert "parc_internet_global" in keys
        # Series values must be non-null overall
        main = next(i for i in body["indicators"] if i["key"] == "parc_internet_global")
        values = [v["valeur"] for v in main["values"] if v["valeur"] is not None]
        assert len(values) > 50
        # Long-run growth (from real data)
        assert values[-1] > values[0]

    def test_unknown_dataset_404(self, client):
        r = client.get("/api/v1/indicators/inconnu")
        assert r.status_code == 404

    def test_qos(self, client):
        r = client.get("/api/v1/indicators/qos")
        assert r.status_code == 200
        body = r.json()
        assert body["n_observations"] == 9
        assert body["granularity"] == "annuelle"
        # Descriptive-only usage must be stated
        assert "descriptif" in body["usage"]

    def test_qos_static_route_beats_dynamic(self, client):
        """'qos' must resolve to the QoS endpoint, not a dataset named qos."""
        r = client.get("/api/v1/indicators/qos")
        assert r.status_code == 200
        assert "indicators" in r.json()


class TestModels:
    def test_list(self, client):
        r = client.get("/api/v1/models")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] == 11
        names = {m["name"] for m in body["models"]}
        assert "telecompulse-parc_internet-h4" in names
        assert "telecompulse-plaintes_particuliers-h1" in names

    def test_version_detail(self, client):
        r = client.get("/api/v1/models/telecompulse-parc_internet-h1/versions/6")
        assert r.status_code == 200
        body = r.json()
        assert body["name"] == "telecompulse-parc_internet-h1"
        assert "val_mae" in body["metrics"]

    def test_unknown_version_404(self, client):
        r = client.get("/api/v1/models/inexistant/versions/1")
        assert r.status_code == 404


class TestExperiments:
    def test_list(self, client):
        r = client.get("/api/v1/experiments")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] > 50  # many runs across phases
        assert body["experiment"]["name"] == "telecompulse-morocco"
        # FLAML child runs pollute the name space; top-level runs must exist
        run_names = {r["run_name"] for r in body["runs"] if r.get("run_name")}
        assert "parc_internet_h1_ridge" in run_names
        assert "parc_internet_h1_linear_trend" in run_names


class TestMetrics:
    def test_list(self, client):
        r = client.get("/api/v1/metrics")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] >= 60
        # Selected models flagged
        selected = [m for m in body["metrics"] if m["selected_by_val"]]
        assert any(m["model"] == "linear_trend" for m in selected)

    def test_metric_values_real(self, client):
        r = client.get("/api/v1/metrics")
        for m in r.json()["metrics"]:
            assert m["val_metrics"]["mae"] > 0
            assert m["test_metrics"]["mae"] > 0


class TestForecast:
    def test_parc_internet(self, client):
        r = client.post(
            "/api/v1/forecast",
            json={"target": "parc_internet", "horizons": [1, 2, 4, 8]},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["anchor_period"] == "T3-2026"
        assert body["last_observed_value"] == pytest.approx(44306.0)
        assert len(body["forecasts"]) == 4
        # Forecast periods advance correctly
        f1 = next(f for f in body["forecasts"] if f["horizon"] == 1)
        assert f1["target_period"] == "T4-2026"
        f8 = next(f for f in body["forecasts"] if f["horizon"] == 8)
        assert f8["target_period"] == "T3-2028"
        # Selected model known
        assert f1["selected_model"] in ("ridge", "flaml", "random_forest", "xgboost", "linear_trend")
        # Predictions are plausible (milliers, growing park)
        for f in body["forecasts"]:
            assert 30000 < f["prediction"] < 70000

    def test_parc_mobile(self, client):
        r = client.post(
            "/api/v1/forecast",
            json={"target": "parc_mobile", "horizons": [1, 4]},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["anchor_period"] == "T3-2026"
        for f in body["forecasts"]:
            assert 45000 < f["prediction"] < 80000

    def test_plaintes(self, client):
        r = client.post(
            "/api/v1/forecast",
            json={"target": "plaintes_particuliers", "horizons": [1, 4]},
        )
        assert r.status_code == 200
        body = r.json()
        # Reliability note for the short series must be present
        assert "incertitude" in body["reliability_note"].lower()

    def test_plaintes_h8_refused(self, client):
        """h8 was never evaluated for plaintes — must not return a forecast for it."""
        r = client.post(
            "/api/v1/forecast",
            json={"target": "plaintes_particuliers", "horizons": [8]},
        )
        assert r.status_code == 404

    def test_unknown_target_422(self, client):
        r = client.post(
            "/api/v1/forecast",
            json={"target": "inconnu", "horizons": [1]},
        )
        assert r.status_code == 422

    def test_invalid_horizon_422(self, client):
        r = client.post(
            "/api/v1/forecast",
            json={"target": "parc_internet", "horizons": [16]},
        )
        assert r.status_code == 422

    def test_forecast_matches_direct_model(self, client):
        """The API forecast must equal a direct model.predict on the anchor row."""
        import pandas as pd
        from app.ml.model_loader import (
            build_anchor_row, load_model, model_feature_names, FULL_FEATURES,
        )
        anchor = build_anchor_row("parc_internet")
        anchor.pop("_periode")
        entry = load_model("parc_internet", 1)
        assert entry is not None
        model, _, _ = entry
        needed = model_feature_names(model, FULL_FEATURES)
        X = pd.DataFrame([{f: anchor[f] for f in needed}], columns=needed)
        direct = float(model.predict(X)[0])

        r = client.post(
            "/api/v1/forecast",
            json={"target": "parc_internet", "horizons": [1]},
        )
        api_pred = r.json()["forecasts"][0]["prediction"]
        assert api_pred == pytest.approx(direct, rel=1e-9)


class TestPredictions:
    def _valid_features(self):
        import pandas as pd
        from app.ml.model_loader import build_anchor_row
        row = build_anchor_row("parc_internet")
        row.pop("_periode")
        return row

    def test_manual_prediction(self, client):
        feats = self._valid_features()
        r = client.post(
            "/api/v1/predictions",
            json={
                "target": "parc_internet",
                "horizon": 1,
                "features": feats,
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["prediction"] > 0
        assert body["prediction_id"]
        assert "y_lag_1" in body["features_used"] or body["features_used"] == ["t"]

    def test_missing_features_422(self, client):
        r = client.post(
            "/api/v1/predictions",
            json={
                "target": "parc_internet",
                "horizon": 1,
                "features": {"t": 105.0},  # missing lags for ridge
            },
        )
        assert r.status_code == 422

    def test_unknown_target_422(self, client):
        r = client.post(
            "/api/v1/predictions",
            json={"target": "inconnu", "horizon": 1, "features": {"t": 1.0}},
        )
        assert r.status_code == 422

    def test_explanation_flow(self, client):
        feats = self._valid_features()
        r = client.post(
            "/api/v1/predictions",
            json={
                "target": "parc_internet",
                "horizon": 1,
                "features": feats,
            },
        )
        pid = r.json()["prediction_id"]

        r2 = client.get(f"/api/v1/predictions/{pid}/explanation")
        assert r2.status_code == 200
        body = r2.json()
        assert body["prediction_id"] == pid
        assert body["target"] == "parc_internet"
        # Real SHAP content
        assert body["global_shap"]["importance"]
        # Non-causal disclaimer present
        assert "NOT causal" in body["disclaimer"]

    def test_explanation_unknown_id_404(self, client):
        r = client.get("/api/v1/predictions/00000000-0000-0000-0000-000000000000/explanation")
        assert r.status_code == 404


class TestOpenAPI:
    def test_docs_available(self, client):
        r = client.get("/docs")
        assert r.status_code == 200

    def test_openapi_schema(self, client):
        r = client.get("/openapi.json")
        assert r.status_code == 200
        spec = r.json()
        paths = spec["paths"]
        for expected in [
            "/api/v1/datasets",
            "/api/v1/indicators",
            "/api/v1/indicators/qos",
            "/api/v1/indicators/{dataset}",
            "/api/v1/models",
            "/api/v1/experiments",
            "/api/v1/metrics",
            "/api/v1/forecast",
            "/api/v1/predictions",
            "/api/v1/predictions/{prediction_id}/explanation",
        ]:
            assert expected in paths, f"Missing path in OpenAPI: {expected}"

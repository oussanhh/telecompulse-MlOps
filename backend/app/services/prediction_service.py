"""
TelecomPulse Morocco — Prediction / forecast service.

Serving strategy (validated in Phase 3):
  - Models are DIRECT per-horizon regressors trained on features at
    quarter T to predict T+h. A multi-quarter forecast is produced by
    querying each h{h} model anchored at the LATEST observed quarter.
  - Features are rebuilt with exact training parity (model_loader).
  - Models loaded from MLflow Registry, cached per process —
    NO retraining at request time.
  - Forecasts beyond evaluated horizons are refused (h=8 max, and
    only for targets where that horizon was actually evaluated).
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import pandas as pd

from app.ml.model_loader import (
    build_anchor_row,
    load_model,
    model_feature_names,
    FULL_FEATURES,
    AVAILABLE_HORIZONS,
    TARGET_SOURCES,
    get_tidy_series,
)
from app.services.mlflow_service import MLflowService

logger = logging.getLogger(__name__)


class PredictionService:
    """Forecast engine backed by the MLflow Model Registry."""

    def __init__(self) -> None:
        self.mlflow = MLflowService()
        # In-memory store of issued predictions (for explanation retrieval).
        # Process-local: restarting the API invalidates IDs. Documented.
        self._store: dict[str, dict] = {}

    # ── Internal ────────────────────────────────────────────────────────

    def _validated_horizons(self, target: str, horizons: list[int]) -> list[int]:
        allowed = AVAILABLE_HORIZONS.get(target, [])
        valid = [h for h in horizons if h in allowed]
        return sorted(set(valid))

    def _predict_one(
        self,
        target: str,
        horizon: int,
        anchor: dict,
        overrides: dict[str, float] | None = None,
    ) -> Optional[dict]:
        entry = load_model(target, horizon)
        if entry is None:
            return None
        model, version, selected = entry

        feats = dict(anchor)
        if overrides:
            # Only allow overriding genuine model features
            for k, v in overrides.items():
                if k in FULL_FEATURES or k == "t":
                    feats[k] = float(v)

        needed = model_feature_names(model, FULL_FEATURES)
        missing = [f for f in needed if f not in feats]
        if missing:
            logger.error("Missing features for %s h%d: %s", target, horizon, missing)
            return None

        X = pd.DataFrame([{f: feats[f] for f in needed}], columns=needed)
        try:
            pred = float(model.predict(X)[0])
        except Exception as exc:
            logger.error("Prediction failed for %s h%d: %s", target, horizon, exc)
            return None

        return {
            "model_version": version,
            "selected_model": selected,
            "prediction": pred,
        }

    # ── Forecast API ────────────────────────────────────────────────────

    def forecast(
        self,
        target: str,
        horizons: list[int],
        overrides: dict[str, float] | None = None,
    ) -> Optional[dict]:
        """
        Produce a multi-horizon forecast anchored at the latest quarter.
        Returns None if the target is unknown or no model is available.
        """
        anchor = build_anchor_row(target)
        if anchor is None:
            return None
        anchor_period = anchor.pop("_periode")

        valid = self._validated_horizons(target, horizons)
        if not valid:
            return None

        results = []
        for h in valid:
            r = self._predict_one(target, h, anchor, overrides)
            if r is None:
                continue
            results.append({
                "horizon": h,
                "target_period": self._future_period(anchor_period, h),
                "prediction": r["prediction"],
                "model_version": r["model_version"],
                "selected_model": r["selected_model"],
            })

        if not results:
            return None

        # Last-known observed value for context
        src = TARGET_SOURCES[target]
        tidy = get_tidy_series(target)
        last_value = float(tidy[src["column"]].iloc[-1]) if tidy is not None else None

        return {
            "target": target,
            "anchor_period": anchor_period,
            "last_observed_value": last_value,
            "unit": ("milliers d'abonnés"
                     if target != "plaintes_particuliers"
                     else "nombre de plaintes"),
            "forecasts": results,
            "reliability_note": self._reliability_note(target, valid),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _future_period(anchor: str, h: int) -> str:
        """T3-2026 + 2 quarters -> T1-2027."""
        q, y = anchor.split("-")
        q = int(q[1:]) + h
        y = int(y)
        while q > 4:
            q -= 4
            y += 1
        return f"T{q}-{y}"

    @staticmethod
    def _reliability_note(target: str, horizons: list[int]) -> str:
        notes = []
        if target == "plaintes_particuliers":
            notes.append(
                "Série courte (31 trimestres, 22 observations utilisables). "
                "Prédictions indicatives, incertitude élevée."
            )
        if max(horizons) >= 8:
            notes.append(
                "Horizon 8 trimestres : évalué sur seulement 3 points de test. "
                "Fiabilité limitée."
            )
        if not notes:
            notes.append(
                "Prévision dans l'horizon évalué. Valider régulièrement "
                "contre les nouvelles données ANRT."
            )
        return " ".join(notes)

    # ── Single prediction (manual features) ─────────────────────────────

    def predict(
        self,
        target: str,
        horizon: int,
        features: dict[str, float],
    ) -> Optional[dict]:
        """
        Run a single prediction with user-provided features.
        All model-required features MUST be present — no silent defaults.
        """
        entry = load_model(target, horizon)
        if entry is None:
            return None
        model, version, selected = entry

        needed = model_feature_names(model, FULL_FEATURES)
        missing = [f for f in needed if f not in features]
        if missing:
            return {"error": f"features manquantes: {missing}"}

        X = pd.DataFrame([{f: float(features[f]) for f in needed}], columns=needed)
        try:
            pred = float(model.predict(X)[0])
        except Exception as exc:
            logger.error("Prediction failed: %s", exc)
            return None

        prediction_id = str(uuid.uuid4())
        out = {
            "prediction_id": prediction_id,
            "target": target,
            "horizon": horizon,
            "prediction": pred,
            "model_name": f"telecompulse-{target}-h{horizon}",
            "model_version": version,
            "selected_model": selected,
            "features_used": needed,
            "reliability_note": self._reliability_note(target, [horizon]),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._store[prediction_id] = out
        return out

    # ── Explanation by prediction id ──────────────────────────────────

    def explain(self, prediction_id: str, data_service) -> Optional[dict]:
        """Return the explanation bundle matching a stored prediction."""
        pred = self._store.get(prediction_id)
        if pred is None:
            return None
        explanation = data_service.get_explanation(pred["target"], pred["horizon"])
        if explanation is None:
            return None
        explanation["prediction_id"] = prediction_id
        explanation["predicted_value"] = pred["prediction"]
        return explanation

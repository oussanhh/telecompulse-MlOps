"""Prediction / forecast schemas (Pydantic v2)."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any

ALLOWED_TARGETS = ["parc_internet", "parc_mobile", "plaintes_particuliers"]


class ForecastRequest(BaseModel):
    target: str = Field(..., description="Cible : parc_internet, parc_mobile, plaintes_particuliers")
    horizons: List[int] = Field(
        default=[1, 2, 4],
        description="Horizons en trimestres (1, 2, 4, 8 selon la cible)",
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        if v not in ALLOWED_TARGETS:
            raise ValueError(f"target doit être l'un de : {ALLOWED_TARGETS}")
        return v

    @field_validator("horizons")
    @classmethod
    def validate_horizons(cls, v: list[int]) -> list[int]:
        if not v:
            raise ValueError("horizons ne peut pas être vide")
        for h in v:
            if h < 1 or h > 8:
                raise ValueError("chaque horizon doit être entre 1 et 8 trimestres")
        return v


class ForecastPoint(BaseModel):
    horizon: int
    target_period: str
    prediction: float
    model_version: str
    selected_model: str


class ForecastResponse(BaseModel):
    target: str
    anchor_period: str
    last_observed_value: Optional[float] = None
    unit: str
    forecasts: List[ForecastPoint]
    reliability_note: str
    timestamp: str


class PredictionInput(BaseModel):
    target: str = Field(..., description="Cible de la prédiction")
    horizon: int = Field(..., ge=1, le=8)
    features: Dict[str, float] = Field(
        ..., description="Features complètes attendues par le modèle (aucun défaut silencieux)"
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        if v not in ALLOWED_TARGETS:
            raise ValueError(f"target doit être l'un de : {ALLOWED_TARGETS}")
        return v


class PredictionOutput(BaseModel):
    prediction_id: str
    target: str
    horizon: int
    prediction: float
    model_name: str
    model_version: str
    selected_model: str
    features_used: List[str]
    reliability_note: str
    timestamp: str


class ExplanationOutput(BaseModel):
    prediction_id: str
    target: str
    horizon: int
    predicted_value: Optional[float] = None
    model: Optional[str] = None
    global_shap: Optional[Dict[str, Any]] = None
    local_shap: Optional[Dict[str, Any]] = None
    local_lime: Optional[Dict[str, Any]] = None
    disclaimer: str = (
        "SHAP/LIME attributions describe which inputs the model relied on. "
        "They are statistical associations, NOT causal effects."
    )

    model_config = {"extra": "allow"}

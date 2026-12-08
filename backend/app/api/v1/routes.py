"""
TelecomPulse Morocco — API v1 routes.

Endpoints:
  GET  /health                                  (also at root)
  GET  /api/v1/datasets
  GET  /api/v1/indicators                       (catalogue)
  GET  /api/v1/indicators/{dataset}             (séries historiques)
  GET  /api/v1/indicators/qos                   (QoS descriptive)
  GET  /api/v1/models
  GET  /api/v1/models/{name}/versions/{version}
  GET  /api/v1/experiments
  GET  /api/v1/metrics
  POST /api/v1/forecast                         (prévisions ancrées, multi-horizon)
  POST /api/v1/predictions                     (features manuelles)
  GET  /api/v1/predictions/{prediction_id}/explanation
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Path as PathParam

from app.core.config import settings
from app.services.mlflow_service import MLflowService
from app.services.data_service import DataService
from app.services.prediction_service import PredictionService

from app.schemas.health import HealthResponse
from app.schemas.model import ModelInfo, ModelRegistryResponse, ModelVersionDetail
from app.schemas.dataset import DatasetInfo, DatasetsResponse
from app.schemas.experiment import ExperimentInfo, RunInfo, ExperimentsResponse
from app.schemas.metric import MetricsResponse
from app.ml.model_loader import AVAILABLE_HORIZONS
from app.schemas.prediction import (
    ForecastRequest, ForecastResponse,
    PredictionInput, PredictionOutput, ExplanationOutput,
)
from app.schemas.indicators import (
    IndicatorDatasetResponse, IndicatorCatalogResponse, QoSResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Service singletons (models cached inside)
mlflow_service = MLflowService()
data_service = DataService()
prediction_service = PredictionService()


# ── Health ──────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        mlflow_registry="reachable" if _mlflow_reachable() else "unreachable",
    )


def _mlflow_reachable() -> bool:
    try:
        models = mlflow_service.list_registered_models()
        return True
    except Exception:
        return False


# ── Datasets ────────────────────────────────────────────────────────────

@router.get("/datasets", response_model=DatasetsResponse, tags=["Datasets"])
def list_datasets() -> DatasetsResponse:
    datasets = data_service.list_datasets()
    return DatasetsResponse(
        datasets=[DatasetInfo(**d) for d in datasets],
        count=len(datasets),
    )


# ── Indicators (historical) ─────────────────────────────────────────────

@router.get(
    "/indicators",
    response_model=IndicatorCatalogResponse,
    tags=["Indicators"],
)
def list_indicator_datasets() -> IndicatorCatalogResponse:
    return IndicatorCatalogResponse(
        datasets=data_service.list_indicator_datasets()
    )


@router.get(
    "/indicators/qos",
    response_model=QoSResponse,
    tags=["Indicators"],
)
def get_qos() -> QoSResponse:
    qos = data_service.get_qos()
    if qos is None:
        raise HTTPException(status_code=404, detail="QoS data not available")
    return QoSResponse(**qos)


@router.get(
    "/indicators/{dataset}",
    response_model=IndicatorDatasetResponse,
    tags=["Indicators"],
)
def get_indicator_series(
    dataset: str = PathParam(..., description="Clé du dataset (ex: parc_internet)"),
) -> IndicatorDatasetResponse:
    series = data_service.get_indicator_series(dataset)
    if series is None:
        raise HTTPException(
            status_code=404,
            detail=f"Dataset inconnu ou données indisponibles : {dataset}",
        )
    return IndicatorDatasetResponse(**series)


# ── Models / Registry ───────────────────────────────────────────────────

@router.get("/models", response_model=ModelRegistryResponse, tags=["Models"])
def list_models() -> ModelRegistryResponse:
    models = mlflow_service.list_registered_models()
    return ModelRegistryResponse(
        models=[ModelInfo(**m) for m in models],
        count=len(models),
    )


@router.get(
    "/models/{name}/versions/{version}",
    response_model=ModelVersionDetail,
    tags=["Models"],
)
def get_model_version(
    name: str = PathParam(..., description="Nom du modèle enregistré"),
    version: str = PathParam(..., description="Numéro de version"),
) -> ModelVersionDetail:
    detail = mlflow_service.get_model_version_detail(name, version)
    if detail is None:
        raise HTTPException(
            status_code=404,
            detail=f"Model {name} version {version} not found",
        )
    return ModelVersionDetail(**detail)


# ── Experiments ─────────────────────────────────────────────────────────

@router.get("/experiments", response_model=ExperimentsResponse, tags=["Experiments"])
def get_experiments() -> ExperimentsResponse:
    exp = mlflow_service.get_experiment()
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    runs = mlflow_service.list_runs()
    return ExperimentsResponse(
        experiment=ExperimentInfo(**exp),
        runs=[RunInfo(**r) for r in runs],
        count=len(runs),
    )


# ── Metrics ─────────────────────────────────────────────────────────────

@router.get("/metrics", response_model=MetricsResponse, tags=["Metrics"])
def get_metrics() -> MetricsResponse:
    metrics = mlflow_service.get_comparison_metrics()
    from app.schemas.metric import MetricSet
    return MetricsResponse(
        metrics=[MetricSet(**m) for m in metrics],
        count=len(metrics),
    )


# ── Forecast (anchored, multi-horizon) ──────────────────────────────────

@router.post("/forecast", response_model=ForecastResponse, tags=["Forecast"])
def create_forecast(payload: ForecastRequest) -> ForecastResponse:
    result = prediction_service.forecast(payload.target, payload.horizons)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Aucun modèle disponible pour target={payload.target} "
                f"horizons={payload.horizons}. Horizons valides : "
                f"{AVAILABLE_HORIZONS.get(payload.target)}"
            ),
        )
    return ForecastResponse(**result)


# ── Predictions (manual features) ───────────────────────────────────────

@router.post("/predictions", response_model=PredictionOutput, tags=["Predictions"])
def create_prediction(payload: PredictionInput) -> PredictionOutput:
    result = prediction_service.predict(
        target=payload.target,
        horizon=payload.horizon,
        features=payload.features,
    )
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No model available for target={payload.target} "
                f"horizon=h{payload.horizon}"
            ),
        )
    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])
    return PredictionOutput(**result)


@router.get(
    "/predictions/{prediction_id}/explanation",
    response_model=ExplanationOutput,
    tags=["Predictions"],
)
def get_prediction_explanation(
    prediction_id: str = PathParam(
        ..., description="ID retourné par POST /predictions"
    ),
) -> ExplanationOutput:
    explanation = prediction_service.explain(prediction_id, data_service)
    if explanation is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Prediction {prediction_id} inconnue (session de l'API "
                "redémarrée ?) ou explication indisponible"
            ),
        )
    return ExplanationOutput(**explanation)

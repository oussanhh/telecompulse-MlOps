r"""
TelecomPulse Morocco — FastAPI application entry point.

Run locally (from the backend/ directory):
    ..\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000

Swagger UI:  http://127.0.0.1:8000/docs
ReDoc:       http://127.0.0.1:8000/redoc
OpenAPI:     http://127.0.0.1:8000/openapi.json
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1 import routes
from app.schemas.health import HealthResponse

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("telecompulse")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("TelecomPulse API starting (env=%s)", settings.app_env)
    logger.info("MLflow tracking URI: %s", settings.mlflow_tracking_uri)
    # Warm the model cache for the primary targets so the first
    # forecast request is not slowed by Registry round-trips.
    try:
        from app.ml.model_loader import load_model
        for target, horizons in (
            ("parc_internet", [1, 2, 4, 8]),
            ("parc_mobile", [1, 2, 4, 8]),
            ("plaintes_particuliers", [1, 2, 4]),
        ):
            for h in horizons:
                load_model(target, h)
        logger.info("Model cache warmed")
    except Exception as exc:
        logger.warning("Model cache warm-up failed (will load lazily): %s", exc)
    yield
    logger.info("TelecomPulse API shutting down")


app = FastAPI(
    title="TelecomPulse Morocco API",
    description=(
        "API intelligente de surveillance et de prévision du marché "
        "des télécommunications au Maroc (données ANRT)."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router, prefix=settings.api_v1_prefix)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_root() -> HealthResponse:
    from app.api.v1.routes import _mlflow_reachable
    return HealthResponse(
        status="ok",
        mlflow_registry="reachable" if _mlflow_reachable() else "unreachable",
    )

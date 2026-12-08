"""Health check schema."""

from pydantic import BaseModel
from typing import Optional


class HealthResponse(BaseModel):
    status: str
    service: str = "telecompulse-morocco"
    version: str = "0.1.0"
    mlflow_registry: Optional[str] = None

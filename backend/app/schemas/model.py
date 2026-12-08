"""Model-related schemas."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class ModelInfo(BaseModel):
    name: str
    version: Optional[str] = None
    stage: Optional[str] = None
    selected_model: Optional[str] = None
    description: Optional[str] = None
    creation_timestamp: Optional[str] = None
    last_updated_timestamp: Optional[str] = None


class ModelRegistryResponse(BaseModel):
    models: List[ModelInfo]
    count: int


class ModelVersionDetail(BaseModel):
    name: str
    version: str
    stage: str
    run_id: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    params: Optional[Dict[str, Any]] = None
    tags: Optional[Dict[str, str]] = None
    creation_timestamp: Optional[str] = None

"""Experiment-related schemas."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class ExperimentInfo(BaseModel):
    experiment_id: str
    name: str
    artifact_location: Optional[str] = None
    lifecycle_stage: str = "active"


class RunInfo(BaseModel):
    run_id: str
    run_name: Optional[str] = None
    status: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    metrics: Optional[Dict[str, float]] = None
    params: Optional[Dict[str, str]] = None
    tags: Optional[Dict[str, str]] = None


class ExperimentsResponse(BaseModel):
    experiment: ExperimentInfo
    runs: List[RunInfo]
    count: int

"""Metric-related schemas."""

from pydantic import BaseModel
from typing import Dict, Any, List, Optional


class MetricSet(BaseModel):
    target: str
    horizon: int
    model: str
    val_metrics: Dict[str, float]
    test_metrics: Dict[str, float]
    selected_by_val: bool = False
    val_mae: Optional[float] = None
    test_mae: Optional[float] = None

    model_config = {"extra": "ignore"}


class MetricsResponse(BaseModel):
    metrics: List[MetricSet]
    count: int

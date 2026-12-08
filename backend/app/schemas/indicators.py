"""Indicator and QoS schemas."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class IndicatorPoint(BaseModel):
    periode: str
    valeur: Optional[float] = None


class IndicatorSeries(BaseModel):
    key: str
    label: str
    values: List[IndicatorPoint]


class IndicatorDatasetResponse(BaseModel):
    dataset: str
    period_start: str
    period_end: str
    n_points: int
    indicators: List[IndicatorSeries]


class IndicatorCatalogResponse(BaseModel):
    datasets: List[Dict[str, Any]]


class QoSPoint(BaseModel):
    annee: int
    valeur: Optional[float] = None


class QoSIndicator(BaseModel):
    key: str
    label: str
    values: List[QoSPoint]


class QoSResponse(BaseModel):
    granularity: str
    period: str
    n_observations: int
    usage: str
    indicators: List[QoSIndicator]

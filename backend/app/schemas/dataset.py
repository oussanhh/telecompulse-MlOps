"""Dataset-related schemas."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class DatasetInfo(BaseModel):
    key: str
    file: str
    source_url: str
    producer: str
    description: str
    status: str
    rows: Optional[int] = None
    columns: Optional[int] = None
    period_start: Optional[str] = None
    period_end: Optional[str] = None


class DatasetsResponse(BaseModel):
    datasets: List[DatasetInfo]
    count: int

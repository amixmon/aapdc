from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class ForecastMethod(StrEnum):
    LINEAR = "LINEAR"
    CAGR = "CAGR"


class ForecastPoint(BaseModel):
    year: int
    value: float
    forecast: bool


class ForecastRead(BaseModel):
    bank_id: UUID
    bank_name: str
    metric_code: str
    metric_name: str
    unit_code: str
    method: ForecastMethod
    horizon: int = Field(ge=1, le=3)
    points: list[ForecastPoint]
    warning: str | None = None

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ReportFiltersRead(BaseModel):
    bank_id: UUID | None = None
    year_from: int | None = None
    year_to: int | None = None
    metric_code: str | None = None
    confidence: str | None = None


class ReportSummaryRead(BaseModel):
    approved_records: int
    banks: int
    metrics: int
    sources: int
    available_years: list[int] = Field(default_factory=list)
    confidence_counts: dict[str, int] = Field(default_factory=dict)
    filters: ReportFiltersRead


class ReportHistoryRead(BaseModel):
    id: UUID
    format: str
    filename: str
    record_count: int
    filters: ReportFiltersRead
    generated_by_user_id: UUID | None
    generated_at: datetime

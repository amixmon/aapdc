from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.statistic import (
    CalendarSystem,
    QualityConfidence,
    SourceType,
    StatisticStatus,
)
from app.schemas.catalog import CurrencyRead, MetricRead, UnitRead


class ReportingPeriodRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    calendar_system: CalendarSystem
    year: int
    label: str
    gregorian_start_year: int | None
    gregorian_end_year: int | None


class StatisticSourceCreate(BaseModel):
    source_type: SourceType
    title: str = Field(min_length=2, max_length=300)
    organization: str | None = Field(default=None, max_length=200)
    document_name: str | None = Field(default=None, max_length=300)
    report_year: int | None = Field(default=None, ge=1900, le=2500)
    page_or_section: str | None = Field(default=None, max_length=120)
    file_path: str | None = Field(default=None, max_length=500)
    notes: str | None = None


class StatisticSourceRead(StatisticSourceCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bank_id: UUID | None
    reporting_period_id: UUID | None
    mime_type: str | None
    file_size_bytes: int | None
    document_version: int
    created_by_id: UUID
    created_at: datetime
    updated_at: datetime


class StatisticCreate(BaseModel):
    bank_id: UUID
    year: int = Field(ge=1900, le=2500)
    calendar_system: CalendarSystem
    metric_code: str = Field(min_length=2, max_length=80)
    value: Decimal | None = None
    is_missing: bool = False
    original_value_text: str | None = Field(default=None, max_length=200)
    original_unit_text: str | None = Field(default=None, max_length=100)
    unit_code: str | None = Field(default=None, max_length=40)
    currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    source_id: UUID | None = None
    quality_confidence: QualityConfidence | None = None
    notes: str | None = None

    @field_validator("metric_code", "unit_code", "currency_code")
    @classmethod
    def normalize_codes(cls, value: str | None) -> str | None:
        return value.strip().upper() if value else None

    @model_validator(mode="after")
    def validate_missing_value(self) -> "StatisticCreate":
        if self.is_missing and self.value is not None:
            raise ValueError("A missing statistic cannot also contain a numeric value")
        if not self.is_missing and self.value is None:
            raise ValueError("value is required unless is_missing is true")
        if self.is_missing and not self.notes:
            raise ValueError("A note is required when a statistic is marked missing")
        return self


class StatisticUpdate(BaseModel):
    value: Decimal | None = None
    is_missing: bool | None = None
    original_value_text: str | None = Field(default=None, max_length=200)
    original_unit_text: str | None = Field(default=None, max_length=100)
    unit_code: str | None = Field(default=None, max_length=40)
    currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    source_id: UUID | None = None
    quality_confidence: QualityConfidence | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def require_change(self) -> "StatisticUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        return self


class StatisticReview(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)
    quality_confidence: QualityConfidence | None = None


class StatisticRevisionCreate(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator("reason", mode="before")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        return value.strip()


class StatisticRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bank_id: UUID
    reporting_period: ReportingPeriodRead
    metric: MetricRead
    value: Decimal | None
    is_missing: bool
    original_value_text: str | None
    original_unit_text: str | None
    unit: UnitRead
    currency: CurrencyRead | None
    source: StatisticSourceRead | None
    status: StatisticStatus
    quality_confidence: QualityConfidence | None
    notes: str | None
    rejection_reason: str | None
    created_by_id: UUID
    updated_by_id: UUID
    approved_by_id: UUID | None
    approved_at: datetime | None
    revised_from_id: UUID | None
    revision_reason: str | None
    version: int
    is_current_approved: bool
    created_at: datetime
    updated_at: datetime

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.operations import InfrastructureOwnership
from app.models.statistic import CalendarSystem, StatisticStatus
from app.schemas.statistic import ReportingPeriodRead, StatisticSourceRead


class BranchStatisticCreate(BaseModel):
    year: int = Field(ge=1900, le=2500)
    calendar_system: CalendarSystem
    addis_ababa_branches: int = Field(default=0, ge=0)
    regional_branches: int = Field(default=0, ge=0)
    nationwide_total_branches: int = Field(ge=0)
    branch_growth_percentage: Decimal | None = None
    source_id: UUID | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_total(self) -> "BranchStatisticCreate":
        known_parts = self.addis_ababa_branches + self.regional_branches
        if known_parts > self.nationwide_total_branches:
            raise ValueError("Known branch subtotals cannot exceed the nationwide total")
        return self


class BranchStatisticRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bank_id: UUID
    reporting_period: ReportingPeriodRead
    addis_ababa_branches: int
    regional_branches: int
    nationwide_total_branches: int
    branch_growth_percentage: Decimal | None
    source: StatisticSourceRead | None
    status: StatisticStatus
    notes: str | None
    created_by_id: UUID
    updated_by_id: UUID
    created_at: datetime
    updated_at: datetime


class InfrastructureCreate(BaseModel):
    headquarters_ownership: InfrastructureOwnership
    building_name: str | None = Field(default=None, max_length=200)
    address: str | None = None
    cost: Decimal | None = Field(default=None, ge=0)
    currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    number_of_floors: int | None = Field(default=None, ge=0)
    basement_floors: int | None = Field(default=None, ge=0)
    height_meters: Decimal | None = Field(default=None, ge=0)
    year_completed: int | None = Field(default=None, ge=1900, le=2500)
    completion_calendar: CalendarSystem | None = None
    status: str | None = Field(default=None, max_length=80)
    source_id: UUID | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_completion_calendar(self) -> "InfrastructureCreate":
        if self.year_completed is not None and self.completion_calendar is None:
            raise ValueError("completion_calendar is required when year_completed is supplied")
        if self.cost is not None and self.currency_code is None:
            raise ValueError("currency_code is required when cost is supplied")
        return self


class InfrastructureRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bank_id: UUID
    headquarters_ownership: InfrastructureOwnership
    building_name: str | None
    address: str | None
    cost: Decimal | None
    currency_id: UUID | None
    number_of_floors: int | None
    basement_floors: int | None
    height_meters: Decimal | None
    year_completed: int | None
    completion_calendar: CalendarSystem | None
    status: str | None
    source: StatisticSourceRead | None
    notes: str | None
    created_by_id: UUID
    updated_by_id: UUID
    created_at: datetime
    updated_at: datetime

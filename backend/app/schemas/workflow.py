from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.statistic import CalendarSystem
from app.models.workflow import SubmissionCycleStatus


class CycleCreate(BaseModel):
    year: int = Field(ge=1900, le=2500)
    calendar_system: CalendarSystem = CalendarSystem.ETHIOPIAN
    due_date: date | None = None


class BankCycleProgress(BaseModel):
    bank_id: UUID
    bank_name: str
    observed: int
    expected: int
    percentage: float
    state: str
    missing_metric_codes: list[str]


class CycleRead(BaseModel):
    id: UUID
    year: int
    calendar_system: CalendarSystem
    label: str
    due_date: date | None
    status: SubmissionCycleStatus
    closed_at: datetime | None
    bank_progress: list[BankCycleProgress]
    created_at: datetime


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: str
    title: str
    message: str
    link: str | None
    read_at: datetime | None
    created_at: datetime

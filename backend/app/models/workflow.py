from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.statistic import ReportingPeriod


class SubmissionCycleStatus(StrEnum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class SubmissionCycle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "submission_cycles"
    __table_args__ = (UniqueConstraint("reporting_period_id", name="uq_submission_cycle_period"),)

    reporting_period_id: Mapped[UUID] = mapped_column(
        ForeignKey("reporting_periods.id"), index=True
    )
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[SubmissionCycleStatus] = mapped_column(
        Enum(SubmissionCycleStatus, native_enum=False, length=20), index=True
    )
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    reporting_period: Mapped[ReportingPeriod] = relationship(lazy="selectin")


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "notifications"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(50), index=True)
    title: Mapped[str] = mapped_column(String(180))
    message: Mapped[str] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(String(400))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

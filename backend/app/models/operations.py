from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.statistic import CalendarSystem, StatisticSource, StatisticStatus

if TYPE_CHECKING:
    from app.models.statistic import ReportingPeriod


class InfrastructureOwnership(StrEnum):
    OWNED = "OWNED"
    RENTED = "RENTED"
    PURCHASED = "PURCHASED"
    UNDER_CONSTRUCTION = "UNDER_CONSTRUCTION"
    OTHER = "OTHER"


class BranchStatistic(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_branches"
    __table_args__ = (
        UniqueConstraint("bank_id", "reporting_period_id", name="uq_bank_branch_period"),
        CheckConstraint("addis_ababa_branches >= 0", name="nonnegative_addis_branches"),
        CheckConstraint("regional_branches >= 0", name="nonnegative_regional_branches"),
        CheckConstraint("nationwide_total_branches >= 0", name="nonnegative_total_branches"),
    )

    bank_id: Mapped[UUID] = mapped_column(ForeignKey("banks.id"), index=True)
    reporting_period_id: Mapped[UUID] = mapped_column(
        ForeignKey("reporting_periods.id"), index=True
    )
    addis_ababa_branches: Mapped[int] = mapped_column(Integer, default=0)
    regional_branches: Mapped[int] = mapped_column(Integer, default=0)
    nationwide_total_branches: Mapped[int] = mapped_column(Integer)
    branch_growth_percentage: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    source_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("statistic_sources.id", ondelete="SET NULL")
    )
    status: Mapped[StatisticStatus] = mapped_column(
        Enum(StatisticStatus, native_enum=False, length=30), default=StatisticStatus.DRAFT
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))

    reporting_period: Mapped[ReportingPeriod] = relationship(lazy="selectin")
    source: Mapped[StatisticSource | None] = relationship(lazy="selectin")


class BankInfrastructure(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_infrastructure"

    bank_id: Mapped[UUID] = mapped_column(ForeignKey("banks.id"), index=True)
    headquarters_ownership: Mapped[InfrastructureOwnership] = mapped_column(
        Enum(InfrastructureOwnership, native_enum=False, length=40), index=True
    )
    building_name: Mapped[str | None] = mapped_column(String(200))
    address: Mapped[str | None] = mapped_column(Text)
    cost: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    currency_id: Mapped[UUID | None] = mapped_column(ForeignKey("currencies.id"))
    number_of_floors: Mapped[int | None] = mapped_column(Integer)
    basement_floors: Mapped[int | None] = mapped_column(Integer)
    height_meters: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    year_completed: Mapped[int | None] = mapped_column(Integer)
    completion_calendar: Mapped[CalendarSystem | None] = mapped_column(
        Enum(CalendarSystem, native_enum=False, length=20)
    )
    status: Mapped[str | None] = mapped_column(String(80))
    source_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("statistic_sources.id", ondelete="SET NULL")
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))

    source: Mapped[StatisticSource | None] = relationship(lazy="selectin")

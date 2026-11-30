from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.bank import Bank


class CalendarSystem(StrEnum):
    ETHIOPIAN = "ETHIOPIAN"
    GREGORIAN = "GREGORIAN"


class MetricValueType(StrEnum):
    MONEY = "MONEY"
    NUMBER = "NUMBER"
    PERCENTAGE = "PERCENTAGE"
    RATIO = "RATIO"


class UnitCategory(StrEnum):
    MONETARY = "MONETARY"
    COUNT = "COUNT"
    PERCENTAGE = "PERCENTAGE"
    RATIO = "RATIO"
    AREA = "AREA"
    LENGTH = "LENGTH"
    OTHER = "OTHER"


class StatisticStatus(StrEnum):
    DRAFT = "DRAFT"
    VALIDATED = "VALIDATED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class QualityConfidence(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class SourceType(StrEnum):
    DOCX = "DOCX"
    PDF = "PDF"
    EXCEL = "EXCEL"
    CSV = "CSV"
    ANNUAL_REPORT = "ANNUAL_REPORT"
    MANUAL_ENTRY = "MANUAL_ENTRY"
    OTHER = "OTHER"


class Unit(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "units"

    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(120))
    name_am: Mapped[str | None] = mapped_column(String(120))
    symbol: Mapped[str | None] = mapped_column(String(30))
    category: Mapped[UnitCategory] = mapped_column(
        Enum(UnitCategory, native_enum=False, length=30), index=True
    )
    multiplier_to_base: Mapped[Decimal] = mapped_column(Numeric(24, 6), default=Decimal("1"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)


class Currency(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "currencies"

    code: Mapped[str] = mapped_column(String(3), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(100))
    name_am: Mapped[str | None] = mapped_column(String(100))
    symbol: Mapped[str | None] = mapped_column(String(12))
    decimal_places: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)


class ReportingPeriod(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reporting_periods"
    __table_args__ = (
        UniqueConstraint("calendar_system", "year", name="uq_reporting_period_calendar_year"),
        CheckConstraint("year BETWEEN 1900 AND 2500", name="valid_year"),
    )

    calendar_system: Mapped[CalendarSystem] = mapped_column(
        Enum(CalendarSystem, native_enum=False, length=20), index=True
    )
    year: Mapped[int] = mapped_column(Integer, index=True)
    label: Mapped[str] = mapped_column(String(40))
    gregorian_start_year: Mapped[int | None] = mapped_column(Integer)
    gregorian_end_year: Mapped[int | None] = mapped_column(Integer)


class MetricDefinition(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "metric_definitions"

    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(160), index=True)
    name_am: Mapped[str | None] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(80), index=True)
    value_type: Mapped[MetricValueType] = mapped_column(
        Enum(MetricValueType, native_enum=False, length=20), index=True
    )
    default_unit_id: Mapped[UUID] = mapped_column(ForeignKey("units.id"), index=True)
    default_currency_id: Mapped[UUID | None] = mapped_column(ForeignKey("currencies.id"))
    is_percentage: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_negative: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    minimum_value: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    maximum_value: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    default_unit: Mapped[Unit] = relationship(lazy="selectin")
    default_currency: Mapped[Currency | None] = relationship(lazy="selectin")


class StatisticSource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "statistic_sources"

    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, native_enum=False, length=30), index=True
    )
    title: Mapped[str] = mapped_column(String(300), index=True)
    organization: Mapped[str | None] = mapped_column(String(200))
    document_name: Mapped[str | None] = mapped_column(String(300))
    report_year: Mapped[int | None] = mapped_column(Integer)
    page_or_section: Mapped[str | None] = mapped_column(String(120))
    file_path: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    bank_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("banks.id", ondelete="SET NULL"), index=True
    )
    reporting_period_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("reporting_periods.id", ondelete="SET NULL"), index=True
    )
    mime_type: Mapped[str | None] = mapped_column(String(150))
    file_size_bytes: Mapped[int | None] = mapped_column(Integer)
    document_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    reporting_period: Mapped[ReportingPeriod | None] = relationship(lazy="selectin")


class StatisticValue(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "statistic_values"
    __table_args__ = (
        UniqueConstraint(
            "bank_id", "reporting_period_id", "metric_id", "version", name="uq_statistic_version"
        ),
        CheckConstraint(
            "(is_missing AND value IS NULL) OR (NOT is_missing AND value IS NOT NULL)",
            name="missing_value_consistency",
        ),
        CheckConstraint("version > 0", name="positive_version"),
        Index(
            "uq_current_verified_statistic",
            "bank_id",
            "reporting_period_id",
            "metric_id",
            unique=True,
            postgresql_where=text("status = 'VERIFIED' AND is_current_approved"),
            sqlite_where=text("status = 'VERIFIED' AND is_current_approved = 1"),
        ),
    )

    bank_id: Mapped[UUID] = mapped_column(ForeignKey("banks.id"), index=True)
    reporting_period_id: Mapped[UUID] = mapped_column(
        ForeignKey("reporting_periods.id"), index=True
    )
    metric_id: Mapped[UUID] = mapped_column(ForeignKey("metric_definitions.id"), index=True)
    value: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    is_missing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    original_value_text: Mapped[str | None] = mapped_column(String(200))
    original_unit_text: Mapped[str | None] = mapped_column(String(100))
    unit_id: Mapped[UUID] = mapped_column(ForeignKey("units.id"), index=True)
    currency_id: Mapped[UUID | None] = mapped_column(ForeignKey("currencies.id"), index=True)
    source_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("statistic_sources.id", ondelete="SET NULL"), index=True
    )
    status: Mapped[StatisticStatus] = mapped_column(
        Enum(StatisticStatus, native_enum=False, length=30),
        default=StatisticStatus.DRAFT,
        index=True,
    )
    quality_confidence: Mapped[QualityConfidence | None] = mapped_column(
        Enum(QualityConfidence, native_enum=False, length=20)
    )
    notes: Mapped[str | None] = mapped_column(Text)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    updated_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    approved_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revised_from_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("statistic_values.id"), index=True
    )
    revision_reason: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    is_current_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    bank: Mapped[Bank] = relationship(lazy="selectin")
    reporting_period: Mapped[ReportingPeriod] = relationship(lazy="selectin")
    metric: Mapped[MetricDefinition] = relationship(lazy="selectin")
    unit: Mapped[Unit] = relationship(lazy="selectin")
    currency: Mapped[Currency | None] = relationship(lazy="selectin")
    source: Mapped[StatisticSource | None] = relationship(lazy="selectin")

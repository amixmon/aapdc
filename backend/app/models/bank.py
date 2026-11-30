from __future__ import annotations

from datetime import date
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class BankType(StrEnum):
    COMMERCIAL = "COMMERCIAL"
    DEVELOPMENT = "DEVELOPMENT"
    INTEREST_FREE = "INTEREST_FREE"
    HOUSING = "HOUSING"
    OTHER = "OTHER"


class OwnershipType(StrEnum):
    GOVERNMENT = "GOVERNMENT"
    PRIVATE = "PRIVATE"
    MIXED = "MIXED"
    OTHER = "OTHER"


class Bank(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "banks"

    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    name_am: Mapped[str | None] = mapped_column(String(200))
    short_name: Mapped[str | None] = mapped_column(String(80), index=True)
    bank_type: Mapped[str] = mapped_column(String(40), default=BankType.COMMERCIAL.value)
    ownership_type: Mapped[str] = mapped_column(String(40), default=OwnershipType.PRIVATE.value)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    logo_path: Mapped[str | None] = mapped_column(String(500))
    logo_width: Mapped[int | None] = mapped_column(Integer)
    logo_height: Mapped[int | None] = mapped_column(Integer)
    logo_size_bytes: Mapped[int | None] = mapped_column(Integer)

    profile: Mapped[BankProfile | None] = relationship(
        back_populates="bank", cascade="all, delete-orphan", uselist=False, lazy="selectin"
    )


class BankProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_profiles"

    bank_id: Mapped[UUID] = mapped_column(
        ForeignKey("banks.id", ondelete="CASCADE"), unique=True, index=True
    )
    year_established: Mapped[int | None] = mapped_column(Integer)
    establishment_calendar: Mapped[str | None] = mapped_column(String(20))
    operational_start_date: Mapped[date | None] = mapped_column(Date)
    headquarters_address: Mapped[str | None] = mapped_column(Text)
    addis_ababa_sub_city: Mapped[str | None] = mapped_column(String(100))
    website: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(Text)

    bank: Mapped[Bank] = relationship(back_populates="profile")

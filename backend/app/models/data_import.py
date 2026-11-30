from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from sqlalchemy import JSON, Enum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ImportBatchStatus(StrEnum):
    EXTRACTED = "EXTRACTED"
    IMPORTED = "IMPORTED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"


class ImportRowStatus(StrEnum):
    READY = "READY"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    ERROR = "ERROR"
    IMPORTED = "IMPORTED"
    SKIPPED = "SKIPPED"


class ImportBatch(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "import_batches"

    source_type: Mapped[str] = mapped_column(String(30), index=True)
    source_name: Mapped[str] = mapped_column(String(300))
    source_path: Mapped[str] = mapped_column(String(700))
    source_sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    status: Mapped[ImportBatchStatus] = mapped_column(
        Enum(ImportBatchStatus, native_enum=False, length=20), index=True
    )
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    ready_rows: Mapped[int] = mapped_column(Integer, default=0)
    review_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    imported_rows: Mapped[int] = mapped_column(Integer, default=0)
    artifact_path: Mapped[str | None] = mapped_column(String(700))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)

    rows: Mapped[list[ImportRow]] = relationship(
        back_populates="batch", cascade="all, delete-orphan", lazy="selectin"
    )


class ImportRow(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "import_rows"
    __table_args__ = (
        UniqueConstraint("batch_id", "row_number", name="uq_import_batch_row_number"),
        Index("ix_import_rows_batch_status", "batch_id", "status"),
    )

    batch_id: Mapped[UUID] = mapped_column(
        ForeignKey("import_batches.id", ondelete="CASCADE"), index=True
    )
    row_number: Mapped[int] = mapped_column(Integer)
    record_type: Mapped[str] = mapped_column(String(40), index=True)
    bank_source_name: Mapped[str | None] = mapped_column(String(200))
    bank_code: Mapped[str | None] = mapped_column(String(30), index=True)
    source_locator: Mapped[str] = mapped_column(String(300))
    raw_label: Mapped[str | None] = mapped_column(Text)
    raw_year: Mapped[str | None] = mapped_column(String(80))
    raw_value: Mapped[str | None] = mapped_column(Text)
    raw_unit: Mapped[str | None] = mapped_column(String(120))
    normalized_data: Mapped[dict[str, object] | None] = mapped_column(JSON)
    issues: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[ImportRowStatus] = mapped_column(
        Enum(ImportRowStatus, native_enum=False, length=20), index=True
    )
    imported_entity_type: Mapped[str | None] = mapped_column(String(80))
    imported_entity_id: Mapped[str | None] = mapped_column(String(100))

    batch: Mapped[ImportBatch] = relationship(back_populates="rows")

"""Add repeatable document import staging tables.

Revision ID: 20260816_0004
Revises: 20260816_0003
Create Date: 2026-08-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260816_0004"
down_revision: str | None = "20260816_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def timestamp_columns() -> tuple[sa.Column[object], sa.Column[object]]:
    return (
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
    )


def upgrade() -> None:
    op.create_table(
        "import_batches",
        sa.Column("source_type", sa.String(length=30), nullable=False),
        sa.Column("source_name", sa.String(length=300), nullable=False),
        sa.Column("source_path", sa.String(length=700), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "EXTRACTED",
                "IMPORTED",
                "PARTIAL",
                "FAILED",
                name="importbatchstatus",
                native_enum=False,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("ready_rows", sa.Integer(), nullable=False),
        sa.Column("review_rows", sa.Integer(), nullable=False),
        sa.Column("error_rows", sa.Integer(), nullable=False),
        sa.Column("imported_rows", sa.Integer(), nullable=False),
        sa.Column("artifact_path", sa.String(length=700), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_import_batches_created_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_import_batches")),
    )
    op.create_index(op.f("ix_import_batches_created_by_id"), "import_batches", ["created_by_id"])
    op.create_index(
        op.f("ix_import_batches_source_sha256"), "import_batches", ["source_sha256"], unique=True
    )
    op.create_index(op.f("ix_import_batches_source_type"), "import_batches", ["source_type"])
    op.create_index(op.f("ix_import_batches_status"), "import_batches", ["status"])

    op.create_table(
        "import_rows",
        sa.Column("batch_id", sa.Uuid(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("record_type", sa.String(length=40), nullable=False),
        sa.Column("bank_source_name", sa.String(length=200), nullable=True),
        sa.Column("bank_code", sa.String(length=30), nullable=True),
        sa.Column("source_locator", sa.String(length=300), nullable=False),
        sa.Column("raw_label", sa.Text(), nullable=True),
        sa.Column("raw_year", sa.String(length=80), nullable=True),
        sa.Column("raw_value", sa.Text(), nullable=True),
        sa.Column("raw_unit", sa.String(length=120), nullable=True),
        sa.Column("normalized_data", sa.JSON(), nullable=True),
        sa.Column("issues", sa.JSON(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "READY",
                "NEEDS_REVIEW",
                "ERROR",
                "IMPORTED",
                "SKIPPED",
                name="importrowstatus",
                native_enum=False,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("imported_entity_type", sa.String(length=80), nullable=True),
        sa.Column("imported_entity_id", sa.String(length=100), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["import_batches.id"],
            name=op.f("fk_import_rows_batch_id_import_batches"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_import_rows")),
        sa.UniqueConstraint("batch_id", "row_number", name="uq_import_batch_row_number"),
    )
    op.create_index(op.f("ix_import_rows_bank_code"), "import_rows", ["bank_code"])
    op.create_index(op.f("ix_import_rows_batch_id"), "import_rows", ["batch_id"])
    op.create_index("ix_import_rows_batch_status", "import_rows", ["batch_id", "status"])
    op.create_index(op.f("ix_import_rows_record_type"), "import_rows", ["record_type"])
    op.create_index(op.f("ix_import_rows_status"), "import_rows", ["status"])


def downgrade() -> None:
    op.drop_table("import_rows")
    op.drop_table("import_batches")

"""Add uploaded document metadata to statistic sources.

Revision ID: 20260816_0007
Revises: 20260816_0006
Create Date: 2026-08-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260816_0007"
down_revision: str | None = "20260816_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("statistic_sources") as batch_op:
        batch_op.add_column(sa.Column("bank_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("reporting_period_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("mime_type", sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column("file_size_bytes", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("document_version", sa.Integer(), server_default="1", nullable=False)
        )
        batch_op.create_foreign_key(
            "fk_statistic_sources_bank_id_banks",
            "banks",
            ["bank_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_statistic_sources_reporting_period_id_reporting_periods",
            "reporting_periods",
            ["reporting_period_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_statistic_sources_bank_id", ["bank_id"])
        batch_op.create_index(
            "ix_statistic_sources_reporting_period_id", ["reporting_period_id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("statistic_sources") as batch_op:
        batch_op.drop_index("ix_statistic_sources_reporting_period_id")
        batch_op.drop_index("ix_statistic_sources_bank_id")
        batch_op.drop_constraint(
            "fk_statistic_sources_reporting_period_id_reporting_periods", type_="foreignkey"
        )
        batch_op.drop_constraint("fk_statistic_sources_bank_id_banks", type_="foreignkey")
        batch_op.drop_column("document_version")
        batch_op.drop_column("file_size_bytes")
        batch_op.drop_column("mime_type")
        batch_op.drop_column("reporting_period_id")
        batch_op.drop_column("bank_id")

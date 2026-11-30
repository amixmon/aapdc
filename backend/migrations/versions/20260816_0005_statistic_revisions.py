"""Add linked correction revisions for approved statistics.

Revision ID: 20260816_0005
Revises: 20260816_0004
Create Date: 2026-08-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260816_0005"
down_revision: str | None = "20260816_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("statistic_values") as batch_op:
        batch_op.add_column(sa.Column("revised_from_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("revision_reason", sa.Text(), nullable=True))
        batch_op.create_foreign_key(
            op.f("fk_statistic_values_revised_from_id_statistic_values"),
            "statistic_values",
            ["revised_from_id"],
            ["id"],
        )
        batch_op.create_index(
            op.f("ix_statistic_values_revised_from_id"), ["revised_from_id"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("statistic_values") as batch_op:
        batch_op.drop_index(op.f("ix_statistic_values_revised_from_id"))
        batch_op.drop_constraint(
            op.f("fk_statistic_values_revised_from_id_statistic_values"), type_="foreignkey"
        )
        batch_op.drop_column("revision_reason")
        batch_op.drop_column("revised_from_id")

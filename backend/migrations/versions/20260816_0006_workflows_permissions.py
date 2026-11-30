"""Add submission cycles, notifications, and user bank scope.

Revision ID: 20260816_0006
Revises: 20260816_0005
Create Date: 2026-08-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260816_0006"
down_revision: str | None = "20260816_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> tuple[sa.Column[object], sa.Column[object]]:
    return (
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.current_timestamp(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.current_timestamp(), nullable=False),
    )


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    user_foreign_keys = {
        foreign_key["name"] for foreign_key in inspector.get_foreign_keys("users")
    }
    user_indexes = {index["name"] for index in inspector.get_indexes("users")}
    with op.batch_alter_table("users") as batch_op:
        if "bank_id" not in user_columns:
            batch_op.add_column(sa.Column("bank_id", sa.Uuid(), nullable=True))
        if "fk_users_bank_id_banks" not in user_foreign_keys:
            batch_op.create_foreign_key(
                "fk_users_bank_id_banks",
                "banks",
                ["bank_id"],
                ["id"],
                ondelete="SET NULL",
            )
        if "ix_users_bank_id" not in user_indexes:
            batch_op.create_index("ix_users_bank_id", ["bank_id"])

    op.create_table(
        "submission_cycles",
        sa.Column("reporting_period_id", sa.Uuid(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("status", sa.Enum("OPEN", "CLOSED", name="submissioncyclestatus", native_enum=False, length=20), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["reporting_period_id"], ["reporting_periods.id"], name=op.f("fk_submission_cycles_reporting_period_id_reporting_periods")),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name=op.f("fk_submission_cycles_created_by_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_submission_cycles")),
        sa.UniqueConstraint("reporting_period_id", name="uq_submission_cycle_period"),
    )
    op.create_index(op.f("ix_submission_cycles_reporting_period_id"), "submission_cycles", ["reporting_period_id"])
    op.create_index(op.f("ix_submission_cycles_created_by_id"), "submission_cycles", ["created_by_id"])
    op.create_index(op.f("ix_submission_cycles_status"), "submission_cycles", ["status"])

    op.create_table(
        "notifications",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("link", sa.String(length=400), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_notifications_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index(op.f("ix_notifications_user_id"), "notifications", ["user_id"])
    op.create_index(op.f("ix_notifications_kind"), "notifications", ["kind"])
    op.create_index(op.f("ix_notifications_read_at"), "notifications", ["read_at"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("submission_cycles")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_bank_id")
        batch_op.drop_constraint("fk_users_bank_id_banks", type_="foreignkey")
        batch_op.drop_column("bank_id")

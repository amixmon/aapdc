"""Add converted bank logo metadata.

Revision ID: 20260816_0003
Revises: 20260816_0002
Create Date: 2026-08-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260816_0003"
down_revision: str | None = "20260816_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("banks", sa.Column("logo_path", sa.String(length=500), nullable=True))
    op.add_column("banks", sa.Column("logo_width", sa.Integer(), nullable=True))
    op.add_column("banks", sa.Column("logo_height", sa.Integer(), nullable=True))
    op.add_column("banks", sa.Column("logo_size_bytes", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("banks", "logo_size_bytes")
    op.drop_column("banks", "logo_height")
    op.drop_column("banks", "logo_width")
    op.drop_column("banks", "logo_path")

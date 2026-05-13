"""cost_events_package_id

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-14

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("cost_events", schema=None) as batch_op:
        batch_op.add_column(sa.Column("package_id", sa.String(), nullable=True))
    op.create_index("idx_cost_events_package_id", "cost_events", ["package_id"])


def downgrade() -> None:
    op.drop_index("idx_cost_events_package_id", "cost_events")
    with op.batch_alter_table("cost_events", schema=None) as batch_op:
        batch_op.drop_column("package_id")

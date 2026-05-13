"""package_tokens table

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-14

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "package_tokens",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("token", sa.String(), nullable=False),
        sa.Column("package_kind", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_package_tokens_token", "package_tokens", ["token"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_package_tokens_token", "package_tokens")
    op.drop_table("package_tokens")

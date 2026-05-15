"""samples.sse_recording_path

Revision ID: 0004_samples_sse_recording_path
Revises: 0003
Create Date: 2026-05-16
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0004_samples_sse_recording_path"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("samples", sa.Column("sse_recording_path", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("samples", "sse_recording_path")

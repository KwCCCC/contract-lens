"""jobs_schema_patch

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-13

D-35: jobs 모델에 신규 4 컬럼 추가. 의미 동일 기존 컬럼 (last_error_type/detail) rename 없음.

신규: report_id, cache_key, last_event_seq, started_at
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("jobs", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("started_at", sa.DateTime(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("last_event_seq", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.add_column(
            sa.Column("report_id", sqlmodel.sql.sqltypes.AutoString(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("cache_key", sqlmodel.sql.sqltypes.AutoString(), nullable=True)
        )
        batch_op.create_index(batch_op.f("ix_jobs_report_id"), ["report_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_jobs_cache_key"), ["cache_key"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("jobs", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_jobs_cache_key"))
        batch_op.drop_index(batch_op.f("ix_jobs_report_id"))
        batch_op.drop_column("cache_key")
        batch_op.drop_column("report_id")
        batch_op.drop_column("last_event_seq")
        batch_op.drop_column("started_at")

"""strip_lawyer_cta_from_reports

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-14

reports.clean_report JSON 에서 risk_summary.lawyer_cta 키를 제거한다.
RiskSummary 에서 lawyer_cta 필드가 제거됐으나 구 코드로 prebake 된 sample
report 들은 해당 키를 그대로 보관 → RiskSummary(extra="forbid") 가 거부해
reports 조회가 500 을 낸다.
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_STRIP_LAWYER_CTA_SQL = (
    "UPDATE reports "
    "SET clean_report = json_remove(clean_report, '$.risk_summary.lawyer_cta') "
    "WHERE json_extract(clean_report, '$.risk_summary.lawyer_cta') IS NOT NULL"
)


def upgrade() -> None:
    op.execute(_STRIP_LAWYER_CTA_SQL)


def downgrade() -> None:
    # 제거된 lawyer_cta 값은 복원할 수 없다 — 비대칭 data migration
    pass

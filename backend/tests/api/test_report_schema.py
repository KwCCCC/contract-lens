from __future__ import annotations

from app.api.schemas.report import RiskSummary


def test_risk_summary_has_no_lawyer_cta_field() -> None:
    assert "lawyer_cta" not in RiskSummary.model_fields

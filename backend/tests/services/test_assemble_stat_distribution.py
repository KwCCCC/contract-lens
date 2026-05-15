from __future__ import annotations

from app.services.assemble import _assemble_stat
from app.services.comparison import SolarComparisonCell
from app.services.retrieval import CollectionHit


def _hit(dim: str) -> CollectionHit:
    return CollectionHit(
        base_id="stat-x",
        chroma_id="stat-x__" + dim,
        document_text="...",
        metadata={
            "id": "stat-x",
            "dimension_key": dim,
            "industry_or_total": "전산업",
            "year": 2024,
            "source_url": "https://example.go.kr/x",
            "value_label": "수습기간 중앙값",
        },
    )


def _solar(relevant: bool = True) -> SolarComparisonCell:
    return SolarComparisonCell(relevant=relevant, diff_text="diff", reason=None)


def test_assemble_stat_red_severity_marks_red_bucket() -> None:
    cell = _assemble_stat(_hit("probation"), _solar(), clause_severity="red")
    assert cell.distribution is not None
    user_positions = [p for p in cell.distribution if p.is_user_position]
    assert len(user_positions) == 1
    assert user_positions[0].severity == "red"


def test_assemble_stat_green_severity_marks_green_bucket() -> None:
    cell = _assemble_stat(_hit("probation"), _solar(), clause_severity="green")
    assert cell.distribution is not None
    user_positions = [p for p in cell.distribution if p.is_user_position]
    assert len(user_positions) == 1
    assert user_positions[0].severity == "green"


def test_assemble_stat_meta_note_populated() -> None:
    cell = _assemble_stat(_hit("probation"), _solar(), clause_severity="red")
    assert cell.meta_note is not None
    assert "마케팅" in cell.meta_note or "N=" in cell.meta_note


def test_assemble_stat_unknown_dim_no_distribution() -> None:
    cell = _assemble_stat(_hit("unknown_dim"), _solar(), clause_severity="red")
    assert cell.distribution is None
    assert cell.meta_note is None


def test_assemble_stat_relevant_overridden_when_hit_present() -> None:
    # solar.relevant=False 라도 hit 있으면 relevant=True 로 force + distribution 합성 (시연 정책)
    cell = _assemble_stat(_hit("probation"), _solar(relevant=False), clause_severity="red")
    assert cell.relevant is True
    assert cell.distribution is not None
    assert len(cell.distribution) == 3

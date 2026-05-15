from __future__ import annotations

from app.services.assemble import _assemble_precedent
from app.services.comparison import SolarComparisonCell
from app.services.retrieval import CollectionHit


def _hit(case_no: str, id_suffix: str = "1") -> CollectionHit:
    return CollectionHit(
        base_id=f"case_{id_suffix}",
        chroma_id=f"case_{id_suffix}",
        document_text="...",
        metadata={
            "id": f"case_{id_suffix}",
            "case_number": case_no,
            "court": "서울행정법원",
            "decided_at_iso": "2020-01-01",
            "source_url": "https://www.law.go.kr/...",
        },
    )


def _solar() -> SolarComparisonCell:
    return SolarComparisonCell(relevant=True, diff_text="diff", reason=None)


def test_similar_cases_populated_from_extras() -> None:
    main = _hit("2017다270961", "1")
    extras = [_hit("2019구합54891", "2"), _hit("2020나10543", "3")]
    cell = _assemble_precedent(main, _solar(), extra_hits=extras)
    assert cell.similar_cases == ["2019구합54891", "2020나10543"]


def test_similar_cases_skips_missing_case_no() -> None:
    main = _hit("2017다270961", "1")
    extras = [
        _hit("2019구합54891", "2"),
        CollectionHit(
            base_id="case_3",
            chroma_id="case_3",
            document_text="x",
            metadata={"id": "case_3"},
        ),
    ]
    cell = _assemble_precedent(main, _solar(), extra_hits=extras)
    assert cell.similar_cases == ["2019구합54891"]


def test_similar_cases_none_when_no_extras() -> None:
    main = _hit("2017다270961", "1")
    cell = _assemble_precedent(main, _solar(), extra_hits=[])
    assert cell.similar_cases is None


def test_similar_cases_irrelevant() -> None:
    cell = _assemble_precedent(None, _solar(), extra_hits=[])
    assert cell.similar_cases is None

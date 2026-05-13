from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.domain.bm25 import Bm25Indexes, build_indexes
from app.domain.seed_schemas import StandardSeed


def test_build_indexes_from_standards(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [
        StandardSeed(
            id="s-1",
            base_id="b-1",
            contract_type="labor_regular",
            dimension_keys=["wage_weekly_rest"],
            title="임금",
            text="월 200만원",
            source="https://www.law.go.kr/x",
        ),
        StandardSeed(
            id="s-2",
            base_id="b-2",
            contract_type="labor_regular",
            dimension_keys=["overtime_premium"],
            title="연장",
            text="연장근로 50%",
            source="https://www.law.go.kr/y",
        ),
    ]
    monkeypatch.setattr("app.domain.bm25._load_standards_for_bm25", lambda: rows)
    idx = build_indexes()
    assert isinstance(idx, Bm25Indexes)
    results = idx.standards.search("200만원", top_k=1)
    assert len(results) >= 1


def test_base_id_metadata_carried(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [
        StandardSeed(
            id="s-99",
            base_id="base-special",
            contract_type="labor_regular",
            dimension_keys=["wage_weekly_rest"],
            title="t",
            text="특수 키워드",
            source="https://www.law.go.kr/x",
        ),
    ]
    monkeypatch.setattr("app.domain.bm25._load_standards_for_bm25", lambda: rows)
    idx = build_indexes()
    results = idx.standards.search("특수", top_k=1)
    assert results[0]["base_id"] == "base-special"


def test_fail_fast_on_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.domain.bm25._load_standards_for_bm25", lambda: [])
    with pytest.raises(RuntimeError, match="no standard"):
        build_indexes()


def test_lifespan_attaches_indexes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    rows = [
        StandardSeed(
            id="s",
            base_id="b",
            contract_type="labor_regular",
            dimension_keys=["wage_weekly_rest"],
            title="t",
            text="x",
            source="https://www.law.go.kr/x",
        )
    ]
    monkeypatch.setattr("app.domain.bm25._load_standards_for_bm25", lambda: rows)
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path))
    from app.config import get_settings

    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    with TestClient(app):
        assert hasattr(app.state, "bm25_indexes")
        assert app.state.bm25_indexes is not None

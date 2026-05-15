from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import chromadb
import pytest

from app.config import get_settings
from app.domain.seed_schemas import SeedValidationError
from app.prebake.seed_cli import run_prebake


def _write_seeds(tmp_path: Path) -> None:
    (tmp_path / "seeds").mkdir()
    (tmp_path / "seeds" / "standard.json").write_text(
        json.dumps(
            [
                {
                    "id": "s-1",
                    "base_id": "b-1",
                    "contract_type": "labor_regular",
                    "dimension_keys": ["wage_weekly_rest"],
                    "title": "t",
                    "text": "x",
                    "source": "https://www.law.go.kr/x",
                }
            ],
            ensure_ascii=False,
        )
    )
    (tmp_path / "seeds" / "precedents.json").write_text(
        json.dumps(
            [
                {
                    "id": "c-1",
                    "dimension_key": "penalty_predetermined",
                    "court": "대법",
                    "decided_at": "2020-01-01",
                    "case_no": "1",
                    "summary": "s",
                    "source": "https://www.law.go.kr/x",
                }
            ],
            ensure_ascii=False,
        )
    )
    (tmp_path / "seeds" / "stat.json").write_text(
        json.dumps(
            [
                {
                    "id": "st-1",
                    "dimension_key": "probation",
                    "industry": "제조",
                    "year": 2024,
                    "value": {"avg": 90},
                    "source": "https://kosis.go.kr/x",
                }
            ],
            ensure_ascii=False,
        )
    )


@pytest.mark.asyncio
async def test_prebake_chroma_only_indexes_all_three(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_seeds(tmp_path)
    monkeypatch.setenv("SEEDS_DIR", str(tmp_path / "seeds"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    get_settings.cache_clear()

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [[0.1] * 4 for _ in texts]

    monkeypatch.setattr("app.domain.indexer.embed_batch", fake_embed)

    await run_prebake(chroma_only=True)

    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    assert client.get_collection("standards").count() >= 1
    assert client.get_collection("precedents").count() >= 1
    assert client.get_collection("stats").count() >= 1


@pytest.mark.asyncio
async def test_dry_run_aborts_on_invalid_suffix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "seeds").mkdir()
    (tmp_path / "seeds" / "standard.json").write_text(
        json.dumps(
            [
                {
                    "id": "s-1",
                    "base_id": "b-1",
                    "contract_type": "labor_regular",
                    "dimension_keys": ["wage_weekly_rest"],
                    "title": "t",
                    "text": "x",
                    "source": "https://example.com/x",
                }
            ],
            ensure_ascii=False,
        )
    )
    monkeypatch.setenv("SEEDS_DIR", str(tmp_path / "seeds"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    get_settings.cache_clear()
    try:
        with pytest.raises(SeedValidationError):
            await run_prebake(chroma_only=True, dry_run=True)
    finally:
        # tmp_path 가 사라진 뒤 후속 test 가 stale 캐시된 seeds_dir 를 따라가지 않도록 클리어
        get_settings.cache_clear()


def test_cli_entry_point() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "app.prebake.seed_cli", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "chroma-only" in result.stdout

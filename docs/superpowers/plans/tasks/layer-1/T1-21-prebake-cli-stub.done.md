---
name: T1-21-prebake-cli-stub
layer: 1
spec_refs: [spec-6 §7, spec-15 §3.6]
depends_on: [T1-18-domain-indexer]
status: todo
---

# T1-21 — prebake seed CLI (Chroma indexing 만)

**Goal:** `prebake/seed_cli.py` — `python -m app.prebake.seed_cli` 실행 가능. load_standards → index_standards → load_cases → index_precedents → load_stats → index_stats. Sample reports 적재는 Layer 2 prebake.

## Files

- Create: `backend/src/app/prebake/__init__.py`, `backend/src/app/prebake/seed_cli.py`, `backend/tests/prebake/__init__.py`, `backend/tests/prebake/test_seed_cli.py`

## Acceptance test

```python
# tests/prebake/test_seed_cli.py
import json, pytest, subprocess, sys
from pathlib import Path

def write_seeds(tmp_path: Path):
    (tmp_path / 'seeds').mkdir()
    (tmp_path / 'seeds' / 'standard.json').write_text(json.dumps([
        {'id': 's-1', 'base_id': 'b-1', 'contract_type': 'labor_regular',
         'dimension_keys': ['wage_weekly_rest'], 'title': 't', 'text': 'x',
         'source': 'https://www.law.go.kr/x'},
    ], ensure_ascii=False))
    (tmp_path / 'seeds' / 'precedents.json').write_text(json.dumps([
        {'id': 'c-1', 'dimension_key': 'penalty_predetermined',
         'court': '대법', 'decided_at': '2020-01-01', 'case_no': '1',
         'summary': 's', 'source': 'https://www.law.go.kr/x'},
    ], ensure_ascii=False))
    (tmp_path / 'seeds' / 'stat.json').write_text(json.dumps([
        {'id': 'st-1', 'dimension_key': 'probation', 'industry': '제조',
         'year': 2024, 'value': {'avg': 90}, 'source': 'https://kosis.go.kr/x'},
    ], ensure_ascii=False))

@pytest.mark.asyncio
async def test_prebake_chroma_only_indexes_all_three(tmp_path, monkeypatch):
    write_seeds(tmp_path)
    monkeypatch.setenv('SEEDS_DIR', str(tmp_path / 'seeds'))
    monkeypatch.setenv('CHROMA_PATH', str(tmp_path / 'chroma'))
    async def fake_embed(texts):
        return [[0.1] * 4 for _ in texts]
    monkeypatch.setattr('app.domain.indexer.embed_batch', fake_embed)
    from app.prebake.seed_cli import run_prebake
    await run_prebake(chroma_only=True)
    import chromadb
    client = chromadb.PersistentClient(str(tmp_path / 'chroma'))
    assert client.get_collection('standards').count() >= 1
    assert client.get_collection('precedents').count() >= 1
    assert client.get_collection('stats').count() >= 1

@pytest.mark.asyncio
async def test_dry_run_aborts_on_invalid_suffix(tmp_path, monkeypatch):
    # negative test: source url 이 .go.kr/.or.kr suffix 아니면 abort
    (tmp_path / 'seeds').mkdir()
    (tmp_path / 'seeds' / 'standard.json').write_text(json.dumps([
        {'id': 's-1', 'base_id': 'b-1', 'contract_type': 'labor_regular',
         'dimension_keys': ['wage_weekly_rest'], 'title': 't', 'text': 'x',
         'source': 'https://example.com/x'},
    ], ensure_ascii=False))
    monkeypatch.setenv('SEEDS_DIR', str(tmp_path / 'seeds'))
    monkeypatch.setenv('CHROMA_PATH', str(tmp_path / 'chroma'))
    from app.prebake.seed_cli import run_prebake
    from app.domain.seed_loader import SeedValidationError
    with pytest.raises(SeedValidationError):
        await run_prebake(chroma_only=True, dry_run=True)

def test_cli_entry_point():
    # `python -m app.prebake.seed_cli --help` 가 exit 0
    result = subprocess.run(
        [sys.executable, '-m', 'app.prebake.seed_cli', '--help'],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert 'chroma-only' in result.stdout
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: chroma round-trip 검증 — 적재 후 collection.count() ≥ seed row count
- [ ] G-3: mypy strict + ruff clean. argparse 또는 typer 사용
- [ ] G-4: spec-6 §7 — CLI 가 `--chroma-only` / `--dry-run` 플래그 지원. spec-15 §3.6 단계 (1) — Chroma indexing 까지만 수행 (sample reports 적재는 단계 (2) Layer 2)

## Implementation pointer

- spec-6 §7: CLI 엔트리 = `python -m app.prebake.seed_cli`. argparse 로 `--chroma-only` (현 Layer 의 유일한 모드), `--dry-run` (검증만, 실 적재 안 함) 지원
- `async def run_prebake(*, chroma_only: bool, dry_run: bool = False) -> None`:
  1. load_standards / load_cases / load_stats (검증 + dedup)
  2. dry_run 이면 여기서 return
  3. chromadb PersistentClient(Settings.CHROMA_PATH)
  4. index_standards_to_chroma / index_precedents_to_chroma / index_stats_to_chroma 순차 호출
  5. structlog 으로 collection 별 적재 row count 로깅
- `if __name__ == '__main__':` argparse → asyncio.run(run_prebake(...))
- Settings.SEEDS_DIR 에서 standard.json / case.json / stat.json 경로 결정
- sample reports 적재 (samples 테이블에 INSERT) 는 Layer 2 T2-prebake task 의 영역 — 본 task 가 아님

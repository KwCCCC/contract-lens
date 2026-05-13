---
name: T1-20-bm25-lifespan
layer: 1
spec_refs: [spec-9 D-2]
depends_on: [T1-18-domain-indexer, T0-09-app-factory]
status: todo
---

# T1-20 — Bm25Indexes + lifespan startup (fail-fast)

**Goal:** `domain/bm25.py` 의 `Bm25Indexes` dataclass + `build_indexes()` helper. FastAPI lifespan 에 부착. standard row 부재 시 fail-fast.

## Files

- Create: `backend/src/app/domain/bm25.py`, `backend/tests/domain/test_bm25.py`
- Modify: `backend/src/app/main.py` (lifespan 에 build_indexes 부착)

## Acceptance test

```python
# tests/domain/test_bm25.py
import pytest
from app.domain.bm25 import Bm25Indexes, build_indexes

def test_build_indexes_from_standards(tmp_path, monkeypatch):
    # standard row ≥ 1 인 상태에서 build 가 성공해야 함
    from app.domain.seed_schemas import StandardSeed
    rows = [
        StandardSeed(id='s-1', base_id='b-1', contract_type='labor_regular',
                     dimension_keys=['wage_weekly_rest'], title='임금', text='월 200만원',
                     source='https://www.law.go.kr/x'),
        StandardSeed(id='s-2', base_id='b-2', contract_type='labor_regular',
                     dimension_keys=['overtime_premium'], title='연장', text='연장근로 50%',
                     source='https://www.law.go.kr/y'),
    ]
    monkeypatch.setattr('app.domain.bm25._load_standards_for_bm25', lambda: rows)
    idx = build_indexes()
    assert isinstance(idx, Bm25Indexes)
    results = idx.standards.search('임금', top_k=1)
    assert len(results) >= 1

def test_base_id_metadata_carried(monkeypatch):
    from app.domain.seed_schemas import StandardSeed
    rows = [
        StandardSeed(id='s-99', base_id='base-special', contract_type='labor_regular',
                     dimension_keys=['wage_weekly_rest'], title='t', text='특수 키워드',
                     source='https://www.law.go.kr/x'),
    ]
    monkeypatch.setattr('app.domain.bm25._load_standards_for_bm25', lambda: rows)
    idx = build_indexes()
    results = idx.standards.search('특수', top_k=1)
    assert results[0]['base_id'] == 'base-special'

def test_fail_fast_on_empty(monkeypatch):
    # spec-9 D-2: standard row 0 이면 lifespan startup 실패 (fail-fast)
    monkeypatch.setattr('app.domain.bm25._load_standards_for_bm25', lambda: [])
    with pytest.raises(RuntimeError, match='no standard'):
        build_indexes()

import asyncio
import pytest
def test_lifespan_attaches_indexes(monkeypatch):
    # main.py lifespan startup 후 app.state.bm25_indexes 가 채워짐
    from app.domain.seed_schemas import StandardSeed
    rows = [StandardSeed(id='s', base_id='b', contract_type='labor_regular',
                         dimension_keys=['wage_weekly_rest'], title='t', text='x',
                         source='https://www.law.go.kr/x')]
    monkeypatch.setattr('app.domain.bm25._load_standards_for_bm25', lambda: rows)
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as client:
        assert hasattr(app.state, 'bm25_indexes')
        assert app.state.bm25_indexes is not None
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: BM25 검색 단위 test — Korean tokenization (한국어 문장 split) 동작 확인
- [ ] G-3: mypy strict + ruff clean. `@dataclass` 사용
- [ ] G-4: spec-9 D-2 — lifespan startup 에서 standard row 0 이면 `RuntimeError` raise, app 기동 자체 실패 (FastAPI lifespan 의 startup error 가 prop)

## Implementation pointer

- spec-9 D-2: `Bm25Indexes` 가 process-wide singleton, lifespan startup 에 빌드. seed JSON 의 standard row 가 0 이면 즉시 raise (fail-fast)
- `@dataclass class Bm25Indexes`: `standards: BM25Wrapper` (필요 시 cases, stats 도 추가 가능하나 본 task 는 standards 만 필수)
- `class BM25Wrapper`: rank_bm25.BM25Okapi wrap. `__init__(corpus: list[dict])` — corpus = list of `{'id', 'base_id', 'text', 'dimension_keys', ...}`. tokenize = 공백 split + 한글 형태소 분리는 미도입 (rank_bm25 기본 tokenizer + 한국어 split heuristic)
- `search(query: str, *, top_k: int) -> list[dict]`: BM25 score 계산 후 top_k 원본 dict 반환 (base_id metadata 운반)
- `_load_standards_for_bm25() -> list[StandardSeed]`: T1-17 의 `load_standards(Settings.SEEDS_DIR / 'standard.json')` 호출
- main.py lifespan:
  ```python
  @asynccontextmanager
  async def lifespan(app):
      app.state.bm25_indexes = build_indexes()
      yield
  ```
- 본 lifespan 에 T1-11 의 `warmup_libreoffice` 도 함께 부착 권장

---
name: T1-18-domain-indexer
layer: 1
spec_refs: [spec-6 §4, spec-6 §5.2]
depends_on: [T1-17-domain-seed-loader, T1-10-upstage-embed]
status: todo
---

# T1-18 — Chroma indexer (standard row 복제 + 3 collection 적재)

**Goal:** `domain/indexer.py` — standard row 의 1 vector × N dim 복제 (base_id metadata 운반) + Chroma 3 collection (standards/precedents/stats) 에 embedding 적재.

## Files

- Create: `backend/src/app/domain/indexer.py`, `backend/tests/domain/test_indexer.py`

## Acceptance test

```python
# tests/domain/test_indexer.py
import pytest, chromadb
from pathlib import Path
from app.domain.indexer import (
    index_standards_to_chroma, index_precedents_to_chroma, index_stats_to_chroma,
)
from app.domain.seed_schemas import StandardSeed, CaseSeed, StatSeed

@pytest.fixture
def chroma_client(tmp_path):
    return chromadb.PersistentClient(str(tmp_path / 'chroma'))

@pytest.mark.asyncio
async def test_standard_row_replicates_per_dimension(chroma_client, monkeypatch):
    # spec-6 §5.2: 1 vector × N dim metadata 복제
    row = StandardSeed(id='s-1', base_id='base-1', contract_type='labor_regular',
                      dimension_keys=['wage_weekly_rest', 'overtime_premium'], title='t', text='임금 200만원',
                      source='https://www.law.go.kr/x')
    async def fake_embed(texts):
        return [[0.1] * 4]
    monkeypatch.setattr('app.domain.indexer.embed_batch', fake_embed)
    await index_standards_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection('standards')
    assert col.count() == 2  # 2 dimension → 2 row 복제

@pytest.mark.asyncio
async def test_base_id_metadata_carried(chroma_client, monkeypatch):
    row = StandardSeed(id='s-1', base_id='base-99', contract_type='labor_regular',
                      dimension_keys=['wage_weekly_rest'], title='t', text='x',
                      source='https://www.law.go.kr/x')
    async def fake_embed(texts):
        return [[0.1] * 4]
    monkeypatch.setattr('app.domain.indexer.embed_batch', fake_embed)
    await index_standards_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection('standards')
    result = col.get(include=['metadatas'])
    assert result['metadatas'][0]['base_id'] == 'base-99'

@pytest.mark.asyncio
async def test_precedents_indexed(chroma_client, monkeypatch):
    row = CaseSeed(id='c-1', dimension_key='penalty_predetermined', court='대법',
                   decided_at='2020-01-01', case_no='1', summary='요지',
                   source='https://www.law.go.kr/x')
    async def fake_embed(texts):
        return [[0.1] * 4]
    monkeypatch.setattr('app.domain.indexer.embed_batch', fake_embed)
    await index_precedents_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection('precedents')
    assert col.count() == 1

@pytest.mark.asyncio
async def test_stats_indexed(chroma_client, monkeypatch):
    row = StatSeed(id='st-1', dimension_key='probation', industry='제조',
                   year=2024, value={'avg': 90}, source='https://kosis.go.kr/x')
    async def fake_embed(texts):
        return [[0.1] * 4]
    monkeypatch.setattr('app.domain.indexer.embed_batch', fake_embed)
    await index_stats_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection('stats')
    assert col.count() == 1
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 단일 row → multi-collection insert 후 chroma get(include=['metadatas','embeddings']) 로 round-trip 검증
- [ ] G-3: mypy strict + ruff clean. chromadb PersistentClient 타입
- [ ] G-4: spec-6 §5.2 — standard row 가 dimension 갯수만큼 복제 + base_id metadata 운반. spec-6 §4 — 3 collection 이름 정확히 `standards` / `precedents` / `stats`

## Implementation pointer

- spec-6 §5.2: standard row 복제 = `for dim in row.dimension_keys: col.add(ids=f'{row.id}#{dim}', embeddings=v, metadatas={'base_id': row.base_id, 'dimension_key': dim, 'contract_type': row.contract_type, 'title': row.title, 'source': row.source}, documents=row.text)`
- 임베딩은 batch=100 으로 chunk 분할 (T1-10 의 `embed_batch` 호출, EMBED_BATCH_SIZE 초과 시 분할)
- standards/precedents/stats 3 collection 모두 `get_or_create_collection(name)` 사용
- precedents metadata: `{'dimension_key', 'court', 'decided_at' (ISO str), 'case_no', 'source'}`
- stats metadata: `{'dimension_key', 'industry', 'year' (int), 'source'}`
- 모든 collection 은 `Settings.CHROMA_PATH` 의 PersistentClient 위에 구축
- 동일 id 중복 add 시 chromadb upsert 동작 (collection.upsert 사용)

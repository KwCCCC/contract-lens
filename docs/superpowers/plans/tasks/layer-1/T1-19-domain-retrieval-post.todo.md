---
name: T1-19-domain-retrieval-post
layer: 1
spec_refs: [spec-6 §5.5, spec-6 §5.6, spec-6 §5.7]
depends_on: [T1-18-domain-indexer]
status: todo
---

# T1-19 — 후처리 룰 (_post_standards / _post_precedents / _post_stats)

**Goal:** `domain/retrieval.py` 의 후처리 함수 — `_post_standards` (base_id dedup), `_post_precedents` (vector top-1 + court/decided_at), `_post_stats` (year DESC + industry display). 점수 계산은 Layer 2.

## Files

- Create: `backend/src/app/domain/retrieval.py`, `backend/tests/domain/test_retrieval.py`

## Acceptance test

```python
# tests/domain/test_retrieval.py
from app.domain.retrieval import _post_standards, _post_precedents, _post_stats

def test_post_standards_base_id_dedup():
    # spec-6 §5.5: base_id 단위 dedup, 같은 base_id 의 여러 row 중 첫 등장만 유지
    raw = [
        {'id': 's-1#wage', 'metadata': {'base_id': 'b-1', 'dimension_key': 'wage_weekly_rest', 'title': 't1'}, 'distance': 0.1},
        {'id': 's-1#overtime', 'metadata': {'base_id': 'b-1', 'dimension_key': 'overtime_premium', 'title': 't1'}, 'distance': 0.15},
        {'id': 's-2#wage', 'metadata': {'base_id': 'b-2', 'dimension_key': 'wage_weekly_rest', 'title': 't2'}, 'distance': 0.2},
    ]
    out = _post_standards(raw, dimension_filter='wage_weekly_rest')
    base_ids = [r['metadata']['base_id'] for r in out]
    assert len(base_ids) == len(set(base_ids))  # base_id unique
    assert 'b-1' in base_ids
    assert 'b-2' in base_ids

def test_post_standards_dimension_filter():
    raw = [
        {'id': 's-1#wage', 'metadata': {'base_id': 'b-1', 'dimension_key': 'wage_weekly_rest'}, 'distance': 0.1},
        {'id': 's-1#overtime', 'metadata': {'base_id': 'b-1', 'dimension_key': 'overtime_premium'}, 'distance': 0.05},
    ]
    out = _post_standards(raw, dimension_filter='wage_weekly_rest')
    assert all(r['metadata']['dimension_key'] == 'wage_weekly_rest' for r in out)

def test_post_precedents_returns_top_1():
    # spec-6 §5.7: vector top-1 + court/decided_at metadata
    raw = [
        {'id': 'c-1', 'metadata': {'court': '대법원', 'decided_at': '2022-01-01'}, 'distance': 0.1},
        {'id': 'c-2', 'metadata': {'court': '서울고법', 'decided_at': '2020-01-01'}, 'distance': 0.2},
    ]
    out = _post_precedents(raw)
    assert len(out) == 1
    assert out[0]['id'] == 'c-1'
    assert out[0]['metadata']['court'] == '대법원'

def test_post_stats_year_desc():
    # spec-6 §5.6: year DESC 정렬, industry 표시 유지
    raw = [
        {'id': 'st-1', 'metadata': {'year': 2022, 'industry': '제조'}, 'distance': 0.2},
        {'id': 'st-2', 'metadata': {'year': 2024, 'industry': '제조'}, 'distance': 0.3},
        {'id': 'st-3', 'metadata': {'year': 2023, 'industry': '제조'}, 'distance': 0.1},
    ]
    out = _post_stats(raw)
    years = [r['metadata']['year'] for r in out]
    assert years == sorted(years, reverse=True)
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 빈 입력 list 에 대해 빈 결과 반환 (KeyError 없음)
- [ ] G-3: mypy strict + ruff clean. 입력 shape = chroma query 결과 그대로 (dict[str, list[...]])
- [ ] G-4: spec-6 §5.5 base_id dedup / §5.6 year DESC / §5.7 top-1 — 각 후처리 함수가 정확한 룰만 적용 (점수 계산 없음)

## Implementation pointer

- spec-6 §5.5 standards 후처리: dimension_filter 적용 → base_id 별 첫 등장 row 만 유지 (Python 의 `seen: set[str]` 패턴, 입력은 distance 오름차순 가정)
- spec-6 §5.6 stats 후처리: `sorted(raw, key=lambda r: r['metadata']['year'], reverse=True)` — industry 라벨 그대로 유지
- spec-6 §5.7 precedents 후처리: 가장 작은 distance 1 row 만 (`raw[:1]`)
- 점수 계산 (similarity → 점수 매핑, dimension 가중치, risk_critical 부스트) 은 Layer 2 T2-09 에서
- 입력 raw 의 shape: `list[dict]` with keys = `id`, `metadata`, `distance`, `document`. Layer 2 가 chroma query 결과를 본 함수 입력 형식으로 변환 후 호출

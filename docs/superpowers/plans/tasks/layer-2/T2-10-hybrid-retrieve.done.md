---
name: T2-10-hybrid-retrieve
layer: 2
spec_refs: [spec-9 D-2, spec-9 §4.5]
depends_on: [T1-10-upstage-embed, T1-19-domain-retrieval-post, T1-20-bm25-lifespan]
status: todo
---

# T2-10 — Hybrid Retrieval (BM25 + Dense → RRF k=60)

**Goal:** `analysis/retrieve.py` 에 `retrieve_for_card(clause_text, dimensions) -> RetrievalHits` — (1) BM25 (Layer 1 Bm25Indexes) (2) Dense (Chroma + Upstage embed) (3) RRF k=60 결합 (4) `RRF_MIN_SCORE` 임계 cutoff (5) `_select_priority_dimensions(dimensions)` (multi-dim → risk-critical 우선) (6) `_expand_standards_bm25(base_id)` (base_id → chroma_id N 확장).

## Files

- Create: `backend/src/app/analysis/retrieve.py`
- Create: `backend/tests/analysis/test_retrieve.py`

## Acceptance test

```python
# tests/analysis/test_retrieve.py
import pytest
from app.analysis.retrieve import (
    retrieve_for_card, _rrf_combine, _select_priority_dimensions,
    _expand_standards_bm25, RRF_K, RRF_MIN_SCORE,
)

def test_rrf_combine_k60():
    bm25 = [("a", 10.0), ("b", 5.0), ("c", 1.0)]
    dense = [("b", 0.9), ("a", 0.7), ("d", 0.1)]
    result = _rrf_combine(bm25, dense, k=RRF_K)
    ids = [r[0] for r in result]
    assert "a" in ids and "b" in ids
    # rank-based RRF: 양쪽 상위인 a, b 가 최상위
    assert ids[0] in ("a", "b")

def test_rrf_min_score_cutoff():
    bm25 = [("a", 0.01)]
    dense = [("b", 0.01)]
    result = _rrf_combine(bm25, dense, k=RRF_K, min_score=RRF_MIN_SCORE)
    # min_score 미달이면 빈 결과
    assert all(score >= RRF_MIN_SCORE for _, score in result)

def test_select_priority_dimensions_risk_critical_first():
    # spec-9 §4.5: multi-dim → risk-critical 우선
    selected = _select_priority_dimensions(["wage_weekly_rest", "dismissal", "contract_period"])
    # dismissal = risk_critical (T1-16 DIMENSION_META 의 RISK_CRITICAL_KEYS)
    assert selected[0] == "dismissal"

def test_select_priority_dimensions_single_pass_through():
    assert _select_priority_dimensions(["wage_weekly_rest"]) == ["wage_weekly_rest"]

def test_expand_standards_bm25_returns_chroma_ids(seeded_chroma):
    # T1-22 시드: standard:employment:wage:base 1 → standard:employment:wage:p1, :p2 등 확장
    chroma_ids = _expand_standards_bm25("standard:employment:wage:base", expand_n=3)
    assert len(chroma_ids) >= 1
    assert all(cid.startswith("standard:employment:wage:") for cid in chroma_ids)

def test_retrieve_for_card_returns_hits(seeded_chroma, seeded_bm25):
    hits = retrieve_for_card(
        clause_text="월급 200만원, 4대 보험 가입",
        dimensions=["wage_weekly_rest"],
        contract_type="employment",
    )
    assert hits.standard is not None or hits.precedent is not None or hits.stat is not None
```

## DoD

- [ ] G-1: 6 test 통과 (`seeded_chroma`, `seeded_bm25` conftest fixture)
- [ ] G-2: Chroma 실파일 사용 (T1-22~T1-24 시드), BM25 = Layer 1 Bm25Indexes 실인스턴스
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-9 D-2 의 RRF k=60 + spec-9 §4.5 의 priority dimension = 두 함수 시그니처에 명시

## Implementation pointer

- spec-9 D-2: RRF k=60 = `1 / (k + rank)` 합산
- spec-9 §4.5: `_select_priority_dimensions` — T1-16 DIMENSION_META 의 `priority: Literal["critical","normal"]` 로 정렬
- `_expand_standards_bm25(base_id)`: BM25 의 `chroma_id` 필드가 base_id 패턴 매칭이면 N 확장 (default 5)
- `RetrievalHits = dataclass { standard: list[Hit], precedent: list[Hit], stat: list[Hit] }`
- `RRF_K = 60`, `RRF_MIN_SCORE` = spec-9 §4.5 의 임계값 (예: 0.01)
- Dense 호출 = T1-10 embed → Chroma `query(query_embeddings=..., n_results=10, where={"kind": "standard"})`

## Block reason (worker=controller-direct, 2026-05-13T08:10Z)

spec-9 §3.2~3.4 + §4 helper chain SSOT 와 task body 의 함수 시그니처/위치/데이터 타입이 완전 별개 설계. T2-08 (analyze_to_clean_report) / T2-09 (classify_dimensions) / T2-10 (retrieve helpers) / T2-11 (compare helpers) / T2-12 (assemble) 가 모두 하나의 helper chain (`async run_retrieving(clients, cards, bm25, chroma)`, `_classify_dimensions`, `_run_comparing`, `assemble_report` + `analyze_to_clean_report` 의 호출 site) — 단일 task 단위로 결정/구현 어려움.

핵심 충돌 (본 task 영향분):
- 데이터 타입: spec `ClassifiedClause` / `RetrievedHits` / `CollectionHit` ↔ task body `Clause` / `ClauseDim` / `RetrievalHits`
- API: spec async chain (clients, bm25, chroma 인자) ↔ task body sync 단일 함수 호출 형식
- 위치: spec `services/retrieval/{__init__,bm25_index}.py` + `services/comparison/...` + `services/assemble.py` ↔ task body `analysis/{retrieve,compare,assemble}.py`
- 결합 helper: `_select_priority_dimensions`, `_expand_standards_bm25`, `_rrf_combine`, `_post_standards/precedents/stats` 모두 spec §4.3~4.5 본문 코드 있음 — task body 의 단순 helper 와 시그니처 다름

L2 progress memory 의 "분석 helper chain 일괄 재작성 (T2-08/09 trigger)" 결정 대기 — 사용자가 spec §3/§4 본문 코드를 그대로 코드화 채택할지, task body 의 단순 sync API 로 재작성할지 결정 후 T2-08~14 일괄 재진입. Tier 3 block.

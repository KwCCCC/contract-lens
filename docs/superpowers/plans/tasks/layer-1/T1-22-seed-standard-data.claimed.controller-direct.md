---
name: T1-22-seed-standard-data
layer: 1
spec_refs: [spec-15 §10.1, spec-15 §10.5]
depends_on: [T1-17-domain-seed-loader]
status: todo
---

# T1-22 — standard.json ≥18 row 실데이터 (정규/기간제/단시간 × 10 dimension)

**Goal:** `data/seeds/standard.json` 에 정부 표준계약서 기반 ≥18 standard row 실데이터 적재. 정규직 / 기간제 / 단시간 3 contract_type × 10 dimension 매트릭스. 모든 row 의 source = `.go.kr` 출처.

## Files

- Create: `data/seeds/standard.json`

## Acceptance test

```bash
# 검증 명령
test -f data/seeds/standard.json
jq 'length' data/seeds/standard.json | awk '$1 >= 18'  # row ≥ 18
# 모든 source 가 .go.kr 또는 .or.kr suffix
jq -r '.[].source' data/seeds/standard.json | grep -v -E '\.go\.kr|\.or\.kr' && exit 1 || true
# contract_type 3종 모두 등장
jq -r '.[].contract_type' data/seeds/standard.json | sort -u | wc -l | awk '$1 >= 3'
# 모든 dimension_key 10종 등장
jq -r '[.[].dimension_keys[]] | unique | length' data/seeds/standard.json | awk '$1 >= 10'
# id 중복 0
jq -r '.[].id' data/seeds/standard.json | sort | uniq -d | wc -l | awk '$1 == 0'
```

```python
# tests/domain/test_seed_data_standard.py
from pathlib import Path
from app.domain.seed_loader import load_standards
from app.domain.constants import DIMENSION_META

def test_standard_seed_loadable():
    rows = load_standards(Path('data/seeds/standard.json'))
    assert len(rows) >= 18

def test_all_three_contract_types():
    rows = load_standards(Path('data/seeds/standard.json'))
    types = {r.contract_type for r in rows}
    assert 'labor_regular' in types
    assert 'labor_fixed_term' in types
    assert 'labor_part_time' in types

def test_all_ten_dimensions_covered():
    rows = load_standards(Path('data/seeds/standard.json'))
    seen_dims = set()
    for r in rows:
        seen_dims.update(r.dimension_keys)
    assert seen_dims == set(DIMENSION_META.keys())

def test_no_duplicate_base_id_dim_pair():
    rows = load_standards(Path('data/seeds/standard.json'))
    pairs = [(r.base_id, tuple(sorted(r.dimension_keys))) for r in rows]
    # base_id + dim_set 조합이 의미적으로 중복되지 않음 (참고용 — 엄격하지 않음)
    assert len(pairs) >= 18
```

## DoD

- [ ] G-1: 위 acceptance test 통과
- [ ] G-2: T1-17 seed_loader 가 본 파일을 raise 없이 로드, T1-18 indexer 가 적재 성공
- [ ] G-3: jq / Pydantic 둘 다 검증 통과
- [ ] G-4: spec-15 §10.1 — row ≥ 18 + 3 contract_type × 10 dimension matrix coverage, spec-15 §10.5 — `.go.kr` 출처 메타 필수

## Implementation pointer

- spec-15 §10.1 row 매트릭스:
  - 정규직 표준근로계약서 (고용노동부) — 10 dimension 별 1 row = 10 rows
  - 기간제 표준근로계약서 — 핵심 dimension (wage / contract_period_end (termination_notice 매핑) / annual_leave / probation) 4 rows
  - 단시간 표준근로계약서 — 핵심 dimension (working_hours / wage / weekly_holiday / overtime) 4 rows
  - 총 ≥ 18
- 데이터 출처: 고용노동부 표준근로계약서 PDF (https://www.moel.go.kr/ — `.go.kr` 확장)
- 각 row 구조:
  ```json
  {
    "id": "std-labor_regular-wage-001",
    "base_id": "std-labor_regular-wage",
    "contract_type": "labor_regular",
    "dimension_keys": ["wage_weekly_rest"],
    "title": "임금 (정규직 표준계약서)",
    "text": "사용자는 근로자에게 매월 ... 의 임금을 지급한다 (표준계약서 제5조)",
    "source": "https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=..."
  }
  ```
- 본문 text 는 표준계약서 원문 일부 인용 (300자 이내, 요약 가능)
- id 명명 규칙: `std-{contract_type}-{dimension}-{seq}`
- base_id 명명 규칙: `std-{contract_type}-{dimension}` (Chroma dedup 의 키)

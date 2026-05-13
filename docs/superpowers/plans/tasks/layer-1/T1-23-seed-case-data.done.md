---
name: T1-23-seed-case-data
layer: 1
spec_refs: [spec-15 §10.3]
depends_on: [T1-17-domain-seed-loader]
status: todo
---

# T1-23 — case.json ≥10 판례 (risk_critical 3종 우선)

**Goal:** `seed/precedents.json` 에 ≥10 판례 실데이터. risk_critical (penalty_predetermined / dismissal / non_compete) 우선 + amber 사례 추가. 출처 = `.go.kr` 또는 `.or.kr`.

## Files

- Create: `seed/precedents.json`

## Acceptance test

```bash
test -f seed/precedents.json
jq 'length' seed/precedents.json | awk '$1 >= 10'
jq -r '.[].source' seed/precedents.json | grep -v -E '\.go\.kr|\.or\.kr' && exit 1 || true
# risk_critical 3종 dimension 모두 등장
for dim in penalty_predetermined dismissal non_compete; do
  jq --arg d "$dim" '[.[] | select(.dimension_key == $d)] | length' seed/precedents.json | awk '$1 >= 1'
done
jq -r '.[].id' seed/precedents.json | sort | uniq -d | wc -l | awk '$1 == 0'
```

```python
# tests/domain/test_seed_data_case.py
from pathlib import Path
from app.domain.seed_loader import load_cases

def test_case_seed_loadable():
    rows = load_cases(Path('seed/precedents.json'))
    assert len(rows) >= 10

def test_risk_critical_dimensions_present():
    rows = load_cases(Path('seed/precedents.json'))
    dims = {r.dimension_key for r in rows}
    assert 'penalty_predetermined' in dims
    assert 'dismissal' in dims
    assert 'non_compete' in dims

def test_decided_at_is_date():
    from datetime import date
    rows = load_cases(Path('seed/precedents.json'))
    for r in rows:
        assert isinstance(r.decided_at, date)
```

## DoD

- [ ] G-1: acceptance test 통과
- [ ] G-2: T1-17 seed_loader 로 raise 없이 로드, T1-18 indexer 적재 성공
- [ ] G-3: 모든 source URL 이 `.go.kr` / `.or.kr` 로 끝남
- [ ] G-4: spec-15 §10.3 — row ≥ 10 + risk_critical 3종 각 ≥ 1 row + 판례 요지 텍스트가 의미 있음 (placeholder 금지)

## Implementation pointer

- spec-15 §10.3 권장 판례:
  - 위약 예정 무효 (대법원 2004다32265 등) — penalty_predetermined
  - 부당해고 (대법원 2016두40986 등) — dismissal
  - 경업금지 약정 무효 (대법원 2009다82244 등) — non_compete
  - 임금 체불 (대법원 2010다5878) — wage
  - 연차 미부여 (대법원 2018다239110) — annual_leave
  - 수습기간 해고 (대법원 2015두4828) — probation
  - 주휴수당 (대법원 2018다291828) — weekly_holiday
  - 연장근로수당 (대법원 2014도8923) — overtime
  - 해고예고수당 (대법원 2015다87492) — termination_notice
  - 근로시간 위반 — working_hours
- 출처 = 국가법령정보센터 (www.law.go.kr) 또는 케이스노트 등 `.or.kr` (한국법제연구원 등)
- 각 row 구조:
  ```json
  {
    "id": "case-001",
    "dimension_key": "penalty_predetermined",
    "court": "대법원",
    "decided_at": "2004-04-28",
    "case_no": "2004다32265",
    "summary": "근로계약 불이행을 이유로 한 위약금 약정은 근로기준법 제20조 위반으로 무효이다 (요지 ...)",
    "source": "https://www.law.go.kr/precInfoP.do?precSeq=..."
  }
  ```
- summary 는 1-3 문장, 핵심 법리 + 결론

---
name: T0-17-seed-skeletons
layer: 0
spec_refs: [spec-15 §3.6, spec-15 §11]
depends_on: [T0-01-monorepo-scaffold]
status: todo
---

# T0-17 — seed JSON 빈 골격 (단계 1 형식만)

**Goal:** `data/seeds/{standard,case,stat}.json` 빈 list + `data/seeds/samples/sample-{1,2,3}.html` 1줄 placeholder. Pydantic 검증은 Layer 1 (T1-17 seed_loader). 본 task 는 *형식 합의*만.

## Files

- Create: `data/seeds/standard.json` (`[]`), `data/seeds/case.json` (`[]`), `data/seeds/stat.json` (`[]`), `data/seeds/samples/sample-1-normal.html`, `data/seeds/samples/sample-2-warn.html`, `data/seeds/samples/sample-3-violation.html`, `data/seeds/README.md` (필드 표 인용 — spec-15 §11)

## Acceptance test

```bash
test -f data/seeds/standard.json && python3 -c "import json; assert json.load(open('data/seeds/standard.json')) == []"
test -f data/seeds/case.json && python3 -c "import json; assert json.load(open('data/seeds/case.json')) == []"
test -f data/seeds/stat.json && python3 -c "import json; assert json.load(open('data/seeds/stat.json')) == []"
test -f data/seeds/samples/sample-1-normal.html
test -f data/seeds/samples/sample-2-warn.html
test -f data/seeds/samples/sample-3-violation.html

# 각 sample HTML 은 최소 1줄 (Layer 1 T1-25 가 본문 채움)
test "$(wc -l < data/seeds/samples/sample-1-normal.html)" -ge 1

# README 가 spec-15 §11 필드 표 인용 (standard/case/stat 의 모든 필드명 grep)
grep -q "dimension_keys" data/seeds/README.md
grep -q "base_id" data/seeds/README.md
grep -q "source" data/seeds/README.md
```

## DoD

- [ ] G-1: 위 명령 통과
- [ ] G-2: N/A
- [ ] G-3: N/A (JSON/HTML 만)
- [ ] G-4: spec-15 §11 필드 표가 `data/seeds/README.md` 에 *인용* (Pydantic 클래스 정의는 Layer 1)

## Implementation pointer

- spec-15 §11 standard 필드: `id`, `base_id`, `contract_type` (Literal[정규직/기간제/단시간]), `dimension_keys` (JSON list, 10 dimension 중 하나 이상), `title`, `text`, `source` (URL .go.kr suffix)
- spec-15 §11 case 필드: `id`, `dimension_key` (Literal 10), `court`, `decided_at`, `case_no`, `summary`, `source` (.go.kr/.or.kr suffix)
- spec-15 §11 stat 필드: `id`, `dimension_key`, `industry`, `year`, `value` (JSON, 단위 포함), `source`
- sample HTML placeholder (1줄):
  - `sample-1-normal.html`: `<!-- placeholder: 정상 narrative (위반 0 / 부합 N), Layer 1 T1-25 에서 본문 채움 -->`
  - `sample-2-warn.html`: `<!-- placeholder: amber 우세 (1-3건) -->`
  - `sample-3-violation.html`: `<!-- placeholder: red 우세 (1건 이상 위약 예정) -->`
- spec-15 §3.6 단계 (1) 의 범위 = seed JSON *형식*만 + 빈 list + placeholder HTML. 실데이터는 Layer 1 (T1-22~T1-25), iterative 조정은 Layer 2 (T2-20~T2-21)

---
name: T1-17-domain-seed-loader
layer: 1
spec_refs: [spec-6 §3, spec-6 §7.1, spec-15 D-4]
depends_on: [T1-16-domain-constants]
status: todo
---

# T1-17 — seed JSON loader (Pydantic 검증 + cross-row dedup + .go.kr 검증)

**Goal:** `domain/seed_loader.py` 의 `load_standards()` / `load_cases()` / `load_stats()` — Pydantic v2 + Literal 패턴, cross-row id 중복 시 abort, dimension_keys list 검증, source URL 의 `.go.kr` / `.or.kr` suffix 검증.

## Files

- Create: `backend/src/app/domain/seed_loader.py`, `backend/src/app/domain/seed_schemas.py`, `backend/tests/domain/test_seed_loader.py`

## Acceptance test

```python
# tests/domain/test_seed_loader.py
import json, pytest
from pathlib import Path
from app.domain.seed_loader import load_standards, load_cases, load_stats, SeedValidationError

def write_json(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False))

def test_load_standards_valid(tmp_path):
    p = tmp_path / 'standard.json'
    write_json(p, [
        {'id': 's-1', 'base_id': 'base-1', 'contract_type': 'labor_regular',
         'dimension_keys': ['wage_weekly_rest'], 'title': '임금', 'text': '월 200만원',
         'source': 'https://www.law.go.kr/x'},
    ])
    rows = load_standards(p)
    assert len(rows) == 1
    assert rows[0].id == 's-1'

def test_duplicate_id_aborts(tmp_path):
    p = tmp_path / 'standard.json'
    write_json(p, [
        {'id': 's-1', 'base_id': 'b', 'contract_type': 'labor_regular',
         'dimension_keys': ['wage_weekly_rest'], 'title': 't', 'text': 'x',
         'source': 'https://www.law.go.kr/x'},
        {'id': 's-1', 'base_id': 'b', 'contract_type': 'labor_regular',
         'dimension_keys': ['wage_weekly_rest'], 'title': 't', 'text': 'y',
         'source': 'https://www.law.go.kr/y'},
    ])
    with pytest.raises(SeedValidationError, match='duplicate'):
        load_standards(p)

def test_invalid_source_url_aborts(tmp_path):
    # spec-15 D-4: source 는 .go.kr / .or.kr suffix 만 허용
    p = tmp_path / 'standard.json'
    write_json(p, [
        {'id': 's-1', 'base_id': 'b', 'contract_type': 'labor_regular',
         'dimension_keys': ['wage_weekly_rest'], 'title': 't', 'text': 'x',
         'source': 'https://example.com/x'},
    ])
    with pytest.raises(SeedValidationError, match='source'):
        load_standards(p)

def test_invalid_dimension_key_aborts(tmp_path):
    p = tmp_path / 'standard.json'
    write_json(p, [
        {'id': 's-1', 'base_id': 'b', 'contract_type': 'labor_regular',
         'dimension_keys': ['unknown_xyz'], 'title': 't', 'text': 'x',
         'source': 'https://www.law.go.kr/x'},
    ])
    with pytest.raises(SeedValidationError):
        load_standards(p)

def test_load_cases_valid(tmp_path):
    p = tmp_path / 'case.json'
    write_json(p, [
        {'id': 'c-1', 'dimension_key': 'penalty_predetermined',
         'court': '대법원', 'decided_at': '2020-01-01', 'case_no': '2019다1',
         'summary': '위약 예정 무효', 'source': 'https://www.law.go.kr/x'},
    ])
    rows = load_cases(p)
    assert len(rows) == 1

def test_load_stats_valid(tmp_path):
    p = tmp_path / 'stat.json'
    write_json(p, [
        {'id': 'st-1', 'dimension_key': 'probation', 'industry': '제조업',
         'year': 2024, 'value': {'average_days': 90},
         'source': 'https://kosis.go.kr/x'},
    ])
    rows = load_stats(p)
    assert len(rows) == 1
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: 빈 list / malformed JSON 입력 시 명확한 SeedValidationError raise 검증
- [ ] G-3: mypy strict + ruff clean. Pydantic v2 `BaseModel`, dimension_keys 는 `list[Literal[...]]` 또는 validator 로 DIMENSION_META 키 검사
- [ ] G-4: spec-6 §3 standards/precedents/stats 컬럼 표 ↔ Pydantic 모델 1:1, spec-15 D-4 — `.go.kr`/`.or.kr` suffix 검증 필드 validator 존재

## Implementation pointer

- Pydantic 모델 (seed_schemas.py):
  - `StandardSeed`: id (str), base_id (str), contract_type (Literal['labor_regular','labor_fixed_term','labor_part_time']), dimension_keys (list[str], validator 로 DIMENSION_META 키 검사), title, text, source (HttpUrl + validator)
  - `CaseSeed`: id, dimension_key (Literal 10 dimension), court, decided_at (date), case_no, summary, source
  - `StatSeed`: id, dimension_key, industry, year (int), value (dict), source
- `_validate_source_url(v: str) -> str`: HttpUrl 파싱 후 host 가 `.go.kr` 또는 `.or.kr` 로 끝나는지 확인. 아니면 `SeedValidationError(f'source URL must end with .go.kr or .or.kr: {v}')`
- `load_standards(path: Path) -> list[StandardSeed]`: JSON 로딩 → Pydantic 검증 → cross-row id 중복 검사 (set 누적) → 중복 발견 시 `SeedValidationError(f'duplicate id: {id}')`
- `load_cases` / `load_stats` 도 동일 패턴
- `SeedValidationError(Exception)`: 단일 예외 클래스

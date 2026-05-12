---
name: T1-07-upstage-extract
layer: 1
spec_refs: [spec-7 §2.3]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-07 — Upstage Information Extraction 모듈

**Goal:** `upstage/extract.py` 의 `extract(file_path: Path, schema: ExtractSchema) -> ExtractedFields` — IE API 호출 (Semaphore=2), 계약 종류별 IE 스키마 빌더 helper.

## Files

- Create: `backend/src/app/upstage/extract.py`, `backend/src/app/upstage/schemas.py`, `backend/tests/upstage/test_extract.py`

## Acceptance test

```python
# tests/upstage/test_extract.py
import httpx, pytest
from pathlib import Path
from app.upstage.extract import extract, ExtractedFields
from app.upstage.schemas import build_extract_schema, ContractType

@pytest.mark.asyncio
async def test_extract_returns_fields(tmp_path, monkeypatch):
    sample = tmp_path / 'c.pdf'
    sample.write_bytes(b'%PDF stub')
    def handler(request):
        return httpx.Response(200, json={
            'fields': {
                'employer_name': '주식회사 가나다',
                'monthly_salary': '3000000',
            }
        })
    monkeypatch.setattr('app.upstage.extract._transport', httpx.MockTransport(handler))
    schema = build_extract_schema(ContractType.LABOR_REGULAR)
    result = await extract(sample, schema)
    assert isinstance(result, ExtractedFields)
    assert result.fields['employer_name'] == '주식회사 가나다'

def test_build_schema_for_labor_regular():
    schema = build_extract_schema(ContractType.LABOR_REGULAR)
    assert 'employer_name' in schema['properties']
    assert 'monthly_salary' in schema['properties']
    assert 'working_hours' in schema['properties']

def test_build_schema_for_labor_fixed_term():
    schema = build_extract_schema(ContractType.LABOR_FIXED_TERM)
    assert 'contract_period_end' in schema['properties']

def test_extract_signature():
    import inspect
    sig = inspect.signature(extract)
    assert sig.parameters['file_path'].annotation is Path
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 5 시나리오 (happy/4xx/5xx/timeout/quota) stub test 통과
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-7 §5.2 시그니처 = `extract(file_path: Path, schema: ExtractSchema) -> ExtractedFields`, spec-7 §2.3 IE 스키마 빌더가 계약 종류별로 분기

## Implementation pointer

- spec-7 §2.3: endpoint = `POST /v1/information-extraction`, body 에 `schema` JSON 포함
- Semaphore = `SEMAPHORE_TABLE['extract']` (cap=2)
- `ContractType(StrEnum)`: `LABOR_REGULAR`, `LABOR_FIXED_TERM`, `LABOR_PART_TIME` (해커톤 범위 — spec-15 §2 의 3 종류 노동계약)
- `build_extract_schema(contract_type: ContractType) -> dict`: JSON Schema 반환. 공통 필드 (employer_name, employee_name, contract_date) + 종류별 추가 필드
  - LABOR_REGULAR: monthly_salary, working_hours, weekly_holiday, probation_period
  - LABOR_FIXED_TERM: + contract_period_start, contract_period_end, renewal_clause
  - LABOR_PART_TIME: + weekly_hours, hourly_wage
- `ExtractedFields(BaseModel)`: `fields: dict[str, Any]`, `raw: dict[str, Any]`
- 응답 스키마 불일치 → `UpstageSchemaMismatch` raise (T1-05)

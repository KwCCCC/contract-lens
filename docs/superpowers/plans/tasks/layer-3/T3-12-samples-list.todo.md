---
name: T3-12-samples-list
layer: 3
spec_refs: [spec-10 §7.x, spec-13]
depends_on: [T0-06-sqlmodel-tables]
status: todo
---

# T3-12 — GET /api/v1/samples (list + 단건)

**Goal:** samples 메타 list (id, title, industry, description, prebaked_report_id, risk_summary). 본 endpoint 는 메타만 반환 — 실제 report 는 GET /reports/{prebaked_report_id} 로. samples.risk_summary 컬럼이 T0-06 에 없으면 보정 task `samples_risk_summary_column.todo.md` 생성 트리거.

## Files

- Create: `backend/src/app/api/endpoints/samples.py`
- Create: `backend/src/app/api/models/sample.py` (SampleMeta Pydantic)
- Create: `backend/tests/api/test_samples_endpoint.py`

## Acceptance test

```python
# tests/api/test_samples_endpoint.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_list_samples_returns_meta(seeded_samples):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/samples", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    j = r.json()
    assert isinstance(j, list)
    assert all({"id", "title", "industry", "description", "prebaked_report_id", "risk_summary"} <= set(s.keys()) for s in j)

@pytest.mark.asyncio
async def test_get_sample_single(seeded_samples):
    sid = seeded_samples[0]["id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/samples/{sid}", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert r.json()["id"] == sid

@pytest.mark.asyncio
async def test_get_sample_404():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/samples/no-such", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 404

def test_risk_summary_column_present():
    # T0-06 보정: samples 테이블에 risk_summary JSON column 이 없으면 fail
    from sqlmodel import inspect
    from app.db.engine import engine
    insp = inspect(engine)
    cols = {c["name"] for c in insp.get_columns("samples")}
    assert "risk_summary" in cols, "T0-06 보정 필요: samples.risk_summary 컬럼 추가"
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: T0-06 SQLModel 의 Sample 모델 ↔ SampleMeta 응답 1:1 (extra fields PII 차단)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §7.x 의 SampleMeta 필드 표 + spec-13 의 risk_summary 컬럼 요구사항 일치. 부재 시 T0-06 보정 task 자동 신설

## Implementation pointer

- `SampleMeta(BaseModel)`: `id: str`, `title: str`, `industry: str`, `description: str`, `prebaked_report_id: str`, `risk_summary: dict[str, int | str]` (RiskSummary subset), `model_config = ConfigDict(extra="forbid")`
- 두 endpoint:
  - `GET /api/v1/samples` → `list[SampleMeta]`
  - `GET /api/v1/samples/{sample_id}` → `SampleMeta` or 404 / sample_not_found
- verify_origin dependency 부착
- samples table 의 file 경로/PDF bytes 는 응답에 포함하지 않음 (메타만)

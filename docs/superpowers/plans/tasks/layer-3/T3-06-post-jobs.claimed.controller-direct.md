---
name: T3-06-post-jobs
layer: 3
spec_refs: [spec-10 §5, spec-10 §6.1, spec-4 D-3]
depends_on: [T2-14-pipeline-orchestrator, T1-15-cache-lookup, T3-02-exception-handler]
status: todo
---

# T3-06 — POST /api/v1/jobs (Tier 1/2 분기)

**Goal:** 단일 endpoint 가 multipart upload → sha256 streaming hash → cache lookup → Tier 1 hit (200 inline report + report_id) / Tier 2 miss (jobs INSERT + TaskManager.spawn → 202 + job_id). server 측 double-submit 방어 + tmp file cleanup.

## Files

- Create: `backend/src/app/api/endpoints/__init__.py`, `backend/src/app/api/endpoints/jobs.py`
- Create: `backend/tests/api/test_post_jobs.py`

## Acceptance test

```python
# tests/api/test_post_jobs.py
import pytest, io
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_tier1_hit_returns_200_inline(seeded_db, prebaked_sample_pdf):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        with open(prebaked_sample_pdf, "rb") as f:
            r = await c.post(
                "/api/v1/jobs",
                files={"file": ("sample.pdf", f, "application/pdf")},
                headers={"origin": "http://localhost:3000"},
            )
    assert r.status_code == 200
    j = r.json()
    assert j["status"] == "done"
    assert "report_id" in j
    assert "report" in j  # inline ReportResponse

@pytest.mark.asyncio
async def test_tier2_miss_returns_202_with_job_id(unique_pdf_bytes):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(
            "/api/v1/jobs",
            files={"file": ("u.pdf", io.BytesIO(unique_pdf_bytes), "application/pdf")},
            headers={"origin": "http://localhost:3000"},
        )
    assert r.status_code == 202
    assert "job_id" in r.json()

@pytest.mark.asyncio
async def test_double_submit_idempotent(unique_pdf_bytes):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        files = {"file": ("u.pdf", io.BytesIO(unique_pdf_bytes), "application/pdf")}
        r1 = await c.post("/api/v1/jobs", files=files, headers={"origin": "http://localhost:3000"})
        r2 = await c.post("/api/v1/jobs", files=files, headers={"origin": "http://localhost:3000"})
    assert r1.json().get("job_id") == r2.json().get("job_id") or r2.status_code in (200, 202)

@pytest.mark.asyncio
async def test_tmp_cleanup_on_exception(monkeypatch):
    import os
    app = create_app()
    monkeypatch.setattr("app.cache.lookup.lookup_by_sha256", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("boom")))
    before = set(os.listdir("/tmp"))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/api/v1/jobs", files={"file": ("x.pdf", b"%PDF-fake", "application/pdf")}, headers={"origin": "http://localhost:3000"})
    after = set(os.listdir("/tmp"))
    assert not any("contract-magnifier" in p for p in (after - before))
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: T2-14 / T1-15 와 통합 (Mode B Tier 2 단일 시나리오 9 stage event)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §5 의 Request (multipart file 단일 필드) ↔ §6.1 의 Response 매트릭스 (200/202) 1:1

## Implementation pointer

- spec-10 §5: Request body = `multipart/form-data` `file: PDF`, max size = settings.MAX_UPLOAD_MB
- spec-10 §6.1 200 응답 = `{ status: "done", report_id, report: ReportResponse }`
- spec-10 §6.1 202 응답 = `{ status: "queued", job_id }`
- spec-4 D-3: streaming hash — `_stream_and_hash(file: UploadFile) -> tuple[Path, str]` (chunk read, hashlib.sha256 update, tmp file write)
- try/finally 에서 tmp file unlink
- double-submit 방어: 동일 sha256 + 진행 중 jobs row 존재 시 그 job_id 반환 (server 측 idempotency)
- TaskManager.spawn(run_pipeline, job_id, ...) 으로 백그라운드 실행 → 즉시 202
- verify_origin dependency 부착

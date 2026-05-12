---
name: T0-13-pytest-conftest
layer: 0
spec_refs: [spec-16 §4]
depends_on: [T0-09-app-factory]
status: todo
---

# T0-13 — pytest conftest + 공통 fixture

**Goal:** `backend/tests/conftest.py` 의 공통 fixture — (1) tmp_path 기반 in-memory SQLite engine + SQLModel.create_all, (2) tmp_path 기반 Chroma PersistentClient + 3 collection init, (3) `httpx.AsyncClient` for FastAPI TestClient, (4) Upstage stub (httpx.MockTransport) — 후속 layer 의 모든 test 가 import.

## Files

- Create: `backend/tests/conftest.py`, `backend/tests/fixtures/__init__.py`, `backend/tests/fixtures/upstage_stub.py`, `backend/tests/fixtures/db.py`, `backend/tests/fixtures/chroma.py`, `backend/pyproject.toml` (pytest section)

## Acceptance test

```bash
cd backend
uv run pytest -v tests/test_smoke.py
# tests/test_smoke.py 가 conftest 의 4 fixture 모두 사용 + assertion 통과
```

## DoD

- [ ] G-1: smoke test (4 fixture 사용) 통과
- [ ] G-2: 단일 test 실행 < 3초
- [ ] G-3: mypy strict (fixture 시그니처도) clean, ruff clean
- [ ] G-4: spec-16 §4 fixture 표 (`engine`, `session`, `chroma_client`, `upstage_stub`, `app`, `async_client`) 모두 존재

## Implementation pointer

- spec-16 §4: in-memory SQLite + tmp_path Chroma. testcontainers 미도입 (해커톤 timeframe)
- `engine` fixture: `create_engine(f'sqlite:///{tmp_path}/t.db', ...)` + `SQLModel.metadata.create_all(engine)` (Alembic 미사용 — test 속도 우선)
- `session` fixture: `with Session(engine) as s: yield s`
- `chroma_client`: `chromadb.PersistentClient(path=str(tmp_path / 'chroma'))` + 3 collection init
- `upstage_stub`: `httpx.MockTransport(handler)` 기반 + `MOCK_RESPONSES` dict (각 endpoint 별 사전 녹화 JSON). monkeypatch 로 `httpx.AsyncClient` 의 transport 교체
- `async_client`: `httpx.AsyncClient(transport=ASGITransport(app=app), base_url='http://test')` — FastAPI TestClient 대체 (async/await 호환)
- `app` fixture: lifespan 부착된 FastAPI app, settings 는 test env (in-memory) 로 override
- pytest config: `asyncio_mode='auto'`, `testpaths=['tests']`, `pythonpath=['src']`

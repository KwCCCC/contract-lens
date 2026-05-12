---
name: T0-02-backend-pyproject
layer: 0
spec_refs: [spec-1 §3, spec-1 §S-0, spec-1 §S-3, spec-1 §S-12, spec-7 §1, spec-16 §3]
depends_on: [T0-01-monorepo-scaffold]
status: todo
---

# T0-02 — backend uv pyproject

**Goal:** `backend/pyproject.toml` 작성 — Python 3.12, uv-managed, 모든 후속 layer 의 의존성 + ruff/mypy strict 설정.

## Files

- Create: `backend/pyproject.toml`, `backend/.python-version` (`3.12`), `backend/src/app/__init__.py` (빈 파일)
- Modify: 없음

## Acceptance test

```bash
cd backend
uv sync
uv run python -c "import fastapi, sqlmodel, alembic, chromadb, pydantic_settings, structlog, httpx, tenacity, openai, rank_bm25, sse_starlette; print('ok')"
uv run ruff --version
uv run mypy --version
uv run pytest --version
```

## DoD

- [ ] G-1: 위 명령 모두 exit 0
- [ ] G-2: N/A
- [ ] G-3: `uv run ruff check src/` clean (빈 트리 OK), `uv run mypy --strict src/` clean
- [ ] G-4: spec-1 §3 stack 표 (FastAPI/SQLModel/Alembic/Chroma/openai SDK/httpx/tenacity/rank_bm25/sse-starlette/pydantic-settings/structlog) 모두 의존성 등재

## Implementation pointer

- spec-1 §3: stack 결정 표
- spec-7 §1: Upstage 호환 openai SDK + httpx
- spec-16 §3: pytest + pytest-asyncio + pytest-cov + httpx (테스트 클라이언트)
- 추가 의존: `python-multipart` (FastAPI upload), `tenacity`, `rank_bm25`, `chromadb`, `sse-starlette`, `pydantic-settings`, `structlog`, `alembic`, `sqlmodel`, `openai`, `httpx`
- dev 의존: `pytest`, `pytest-asyncio`, `pytest-cov`, `ruff`, `mypy`, `types-requests`
- `[tool.ruff]` line-length=100, select=`["E","F","W","I","UP","B","SIM","RUF"]`, target-version=`py312`
- `[tool.mypy]` strict=true, python_version=3.12, plugins=`["pydantic.mypy"]`

---
name: T0-01-monorepo-scaffold
layer: 0
spec_refs: [spec-1 §1, spec-1 §3, spec-1 §8]
depends_on: []
status: todo
---

# T0-01 — monorepo scaffold

**Goal:** `backend/` + `frontend/` + `scripts/` + `data/` 디렉토리 골격, root `.gitignore`, `.env.example` 작성. 후속 모든 task 의 베이스.

## Files

- Create: `backend/.gitkeep`, `frontend/.gitkeep`, `data/.gitkeep`, `data/seeds/.gitkeep`, `.gitignore`, `.env.example`, `pyproject.toml` (root tooling: ruff/mypy shared config)
- Modify: 없음

## Acceptance test

```bash
test -d backend && test -d frontend && test -d data && test -d data/seeds && test -d scripts
grep -q "data/contract.db" .gitignore
grep -q "data/chroma" .gitignore
grep -q "^\.env$" .gitignore
grep -q "UPSTAGE_API_KEY=" .env.example
grep -q "ADMIN_TOKEN=" .env.example
grep -q "LAWSEARCH_API_KEY=" .env.example
grep -q "LIBREOFFICE_PATH=" .env.example
```

## DoD

- [ ] G-1: 위 acceptance test 통과
- [ ] G-2: N/A (코드 0)
- [ ] G-3: ruff/mypy 설정이 후속 task 에서 import 가능한 형태로 root pyproject.toml 에 존재 (`tool.ruff`, `tool.mypy.strict = true`)
- [ ] G-4: spec-1 §1 디렉토리 트리와 실제 디렉토리 1:1

## Implementation pointer

- spec-1 §1: 디렉토리 트리
- spec-1 §8: 환경변수 표 전체 (이름만, 값은 dev `.env` 별도)
- `.gitignore`: `data/contract.db`, `data/chroma/`, `.env`, `__pycache__/`, `node_modules/`, `.venv/`, `dist/`, `frontend/src/types/` 는 git 추적 (gen drift 게이트)

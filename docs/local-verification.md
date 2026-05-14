# 로컬 검증 절차

worktree 또는 feature 브랜치에서 개발한 변경을 배포(prod) 전에 로컬에서 검증하는 절차.

로컬 검증은 prod(Railway/Vercel)와 분리된 환경(`backend/.env`, `frontend/.env`, 로컬 `data/`)을 쓰므로 prod에 영향을 주지 않는다.

---

## 1. 검증 경로

### 1.1 worktree 디렉토리 안에서 직접

`scripts/spawn-worktree.sh`가 만든 worktree(`<repo_parent>/upstage-hakathon-<worker>`)에서 바로 검증한다.

worktree는 git 추적 파일만 분리하므로, 다음 환경을 worktree 안에 따로 갖춰야 한다:

- `data/` — `spawn-worktree.sh`가 main repo의 `data/`를 심볼릭 링크해 둔다 (DB+chroma 공유). 추가 작업 불필요.
- `backend/.env`, `frontend/.env` — gitignore 대상이라 worktree에 없다. main repo에서 복사하거나 심볼릭 링크해야 한다:
  ```
  ln -s <main-repo>/backend/.env <worktree>/backend/.env
  ln -s <main-repo>/frontend/.env <worktree>/frontend/.env
  ```
- `.venv`(backend), `node_modules`(frontend) — worktree마다 `uv sync` / `pnpm install`로 새로 설치한다.

### 1.2 main에 merge된 후 main repo에서

worktree 작업이 main에 merge되면 main repo(`/Users/kwcheon/upstage-hakathon`)에서 검증한다. 환경이 이미 갖춰져 있어 가장 간단하다.

---

## 2. 자동 검증

backend:

```bash
cd backend
uv run pytest
uv run ruff check src/ tests/
uv run mypy --strict src/ tests/
```

frontend:

```bash
cd frontend
pnpm test
pnpm lint
pnpm typecheck
```

---

## 3. 수동 검증 (브라우저)

로컬 backend(`:8000`) + frontend(`:5173`)를 띄워 브라우저로 확인한다. 가동·시연 시나리오 절차는 `docs/local-demo-runbook.md` 참조.

---

## 4. prod와의 분리

로컬 검증은 로컬 환경변수·로컬 `data/`를 쓴다. Railway(backend) / Vercel(frontend)의 prod 배포와 완전히 분리돼 있어, 로컬 검증·실행은 prod에 영향을 주지 않는다. 배포는 `docs/deployment.md` 참조.

# Layer 0 — Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (worktree 자율) 또는 `superpowers:executing-plans` (인라인). 본 layer 의 모든 `T0-*.todo.md` 가 `done.md` 진입한 뒤에만 Layer 1 잠금 해제 (`scripts/advance-layer.sh 1`).

**Goal:** 모든 후속 코드가 의존하는 monorepo scaffold, SQLite DB schema (9 테이블), 디자인 토큰 + Pretendard self-host, pytest/vitest/playwright 인프라, 운영 환경 (Railway + Vercel) 골격을 동시에 가동 가능한 상태로 만든다.

**Architecture:** uv (backend) + pnpm (frontend) 단일 repo. backend = `backend/src/app/` (FastAPI app factory, 빈 라우트만), frontend = `frontend/` (Vite + React + Router 미장착). DB = SQLite `data/contract.db` (Alembic 0001), Chroma = `data/chroma/` (collection 3개 init 만, 데이터 미투입). 환경변수는 pydantic-settings 단일 `Settings` 클래스에서 일괄.

**Tech Stack:** Python 3.12, FastAPI, SQLModel, Alembic, Chroma (chromadb), pydantic-settings, structlog. Vite, React 18, TypeScript strict, Tailwind v3, shadcn/ui (12 primitive), Pretendard woff2 subset. pytest, pytest-asyncio, Playwright, Vitest. Railway (backend), Vercel (frontend), GitHub Actions.

## 포함 Spec

| Spec | 적용 범위 |
|---|---|
| spec-1 (system-architecture) | §1~§3 디렉토리 트리, §7 deployment Procfile/vercel.json/healthcheck, §8 환경변수 표 → `Settings` |
| spec-3 (data-model) | §3 SQLModel 9 테이블 (jobs, reports, cache_entries, cost_events, aggregated_stats, samples, standard_clauses, precedents, stats), §4 인덱스, Alembic 0001 |
| spec-11 (design-system) | §1 CSS variable 단일 소스, §2 9 type scale, §3.5 Pretendard subset 생성 스크립트, §4 shadcn cli init + 12 primitive 추가, §6 cva variant API |
| spec-16 (dev-and-test-strategy) | 전체 — pytest 구조 + conftest + Playwright config + Vitest config + CI lint/typecheck workflow |
| spec-15 (domain-knowledge) | 단계 (1) seed JSON *형식*만 (`docs/seeds/standard.json` / `case.json` / `stat.json` 빈 골격) — 실데이터는 Layer 1 |

## 산출 디렉토리 트리 (Layer 0 종료 시)

```
upstage-hakathon/
  backend/
    pyproject.toml             # uv-managed, ruff + mypy strict 설정 포함
    uv.lock
    src/app/
      __init__.py
      main.py                  # FastAPI app factory + lifespan stub
      config.py                # pydantic-settings Settings
      logging.py               # structlog factory + 7 필수 필드
      db.py                    # engine, SessionLocal, lifespan init
      models/                  # SQLModel 9 클래스 분리
        __init__.py
        job.py
        report.py
        cache_entry.py
        cost_event.py
        aggregated_stat.py
        sample.py
        standard_clause.py
        precedent.py
        stat.py
      api/
        __init__.py
        router.py              # APIRouter 빈 prefix /api/v1
        deps.py                # get_session 등
        endpoints/
          config.py            # GET /api/v1/config
          health.py            # GET /healthz
    alembic/
      env.py
      versions/
        0001_initial_schema.py
    tests/
      conftest.py
      test_smoke.py
  frontend/
    package.json               # pnpm-managed
    pnpm-lock.yaml
    tsconfig.json              # strict
    vite.config.ts
    playwright.config.ts
    vitest.config.ts
    public/
      fonts/                   # Pretendard woff2 subset 5 weight
    src/
      main.tsx
      App.tsx
      globals.css              # CSS variable 단일 소스
      components/ui/           # shadcn primitive 12개
      lib/
        utils.ts               # cn helper
      types/                   # 빈, layer-3 에서 generated 채움
    tests/
      smoke.spec.ts            # Playwright basic
      smoke.test.tsx           # Vitest basic
  data/
    .gitkeep
    seeds/                     # spec-15 단계 (1) 빈 골격
      standard.json
      case.json
      stat.json
      samples/                 # sample HTML 3건 placeholder (1줄짜리)
        sample-1-normal.html
        sample-2-warn.html
        sample-3-violation.html
  scripts/
    verify-task.sh             # DoD 게이트 4종 일괄
    advance-layer.sh           # layer 종료 검증
    spawn-worktree.sh          # `git worktree add` + .env symlink
    release-task.sh            # claim→done rename
    gen-pretendard-subset.sh   # woff2 subset (pyftsubset)
    init-db.sh                 # alembic upgrade head + Chroma collection 3개
  .github/workflows/
    ci.yml                     # lint + typecheck + unit test 분리 job
  Procfile                     # web: uvicorn ... --workers 1
  railway.toml                 # healthcheck /healthz
  vercel.json                  # frontend rewrite
  pyproject.toml               # root tooling (ruff, mypy 공통)
  .env.example
  .gitignore                   # data/contract.db, data/chroma/, .env
```

## Task 목록

각 task 의 자세한 코드 + acceptance test 는 `tasks/layer-0/T0-*.todo.md` 에 들어간다 (Plan 단계 2-step).

| Task | 1줄 설명 | spec_refs | depends_on |
|---|---|---|---|
| T0-01-monorepo-scaffold | `backend/` + `frontend/` + `scripts/` 디렉토리 골격, root `.gitignore`, `.env.example` | spec-1 §1, §8 | — |
| T0-02-backend-pyproject | uv `pyproject.toml` + ruff/mypy 설정 + 의존성 (FastAPI/SQLModel/Alembic/chromadb/pydantic-settings/structlog/httpx/tenacity/openai/rank_bm25) | spec-1 §3 | T0-01 |
| T0-03-frontend-pnpm | pnpm `package.json` + tsconfig strict + Vite + 의존성 (React/Router/TanStack Query/Tailwind/shadcn deps/cva/openapi-fetch/openapi-typescript/json-schema-to-typescript/json-schema-to-zod) | spec-1 §3 | T0-01 |
| T0-04-settings | `app/config.py` pydantic-settings `Settings` 클래스 (env 표 전체: API key, ADMIN_TOKEN, LAWSEARCH_API_KEY, LIBREOFFICE_PATH, LIBREOFFICE_WARMUP, Upstage cap 5, RRF_K, RRF_MIN_SCORE, COMPARE_SEED, SOLAR_SEED_SUPPORTED, 등) + `.env.example` 일치 | spec-1 §8 | T0-02 |
| T0-05-structlog | `app/logging.py` factory + 7 필수 필드 + json 출력 + lifespan 부착 | spec-14 §2.1 | T0-04 |
| T0-06-sqlmodel-base | 9 SQLModel 클래스 분리 (jobs/reports/cache_entries/cost_events/aggregated_stats/samples/standard_clauses/precedents/stats) + `db.py` engine (pool_size=1, max_overflow=0) | spec-3 §3, spec-6 §3 | T0-02 |
| T0-07-alembic-init | Alembic 0001 (9 테이블 + 인덱스 + PRAGMA foreign_keys) + `scripts/init-db.sh` | spec-3 §4, §3.7 | T0-06 |
| T0-08-chroma-init | `scripts/init-db.sh` 가 chroma collection 3개 생성 (standards / precedents / stats), backend lifespan 에서 fail-fast 확인 | spec-6 §3, §7.0 | T0-07 |
| T0-09-app-factory | `app/main.py` FastAPI factory + lifespan (DB + Chroma 확인) + GET /api/v1/config 4 필드 + GET /healthz | spec-1 §10, spec-10 §10.2 | T0-04, T0-05, T0-07, T0-08 |
| T0-10-design-tokens | `frontend/src/globals.css` CSS variables (paper/ink/cta/risk + shadcn semantic = `hsl(var(...))`) + `tailwind.config.ts` 가 `hsl(var(...))` 만 참조 | spec-11 §1, §2 | T0-03 |
| T0-11-pretendard-subset | `scripts/gen-pretendard-subset.sh` (pyftsubset, 5 weight × Korean+Latin Extended) + `public/fonts/` 영속 + `@font-face` declaration | spec-11 §3.5 | T0-10 |
| T0-12-shadcn-primitives | shadcn cli init + 12 primitive 추가 (Button/Badge/Card/Accordion/Input/Tabs/Dialog/Toast/Tooltip/Progress/Skeleton/ScrollArea), cva variant API 일관 | spec-11 §4, §6 | T0-10 |
| T0-13-pytest-conftest | `backend/tests/conftest.py` (테스트용 in-memory SQLite + 임시 chroma + `httpx.AsyncClient` fixture + Upstage stub fixture) | spec-16 §4 | T0-09 |
| T0-14-vitest-playwright | `vitest.config.ts` (jsdom + RTL) + `playwright.config.ts` (chromium, baseURL env) + 각각 smoke test 1개 | spec-16 §5, §6 | T0-12 |
| T0-15-github-actions | `.github/workflows/ci.yml` 5 job (backend-lint / backend-typecheck / backend-unit / frontend-lint / frontend-unit) + path filter | spec-16 §7 | T0-13, T0-14 |
| T0-16-deployment-skeleton | Procfile (`uvicorn --workers 1`) + railway.toml (healthcheck /healthz) + vercel.json (SPA rewrite) + Railway/Vercel 환경변수 매트릭스 docs | spec-1 §7 | T0-09 |
| T0-17-seed-skeletons | `data/seeds/` 빈 JSON 골격 4종 (standard / case / stat / sample HTML 1줄 placeholder × 3), Pydantic validator 미부착 (Layer 1) | spec-15 §3.6 단계 (1) | T0-01 |
| T0-18-scripts-helper | `verify-task.sh` + `advance-layer.sh` + `spawn-worktree.sh` + `release-task.sh` (4 스크립트, bash strict mode) | INDEX.md 1단계 § scripts | T0-01 |

총 18 task. 동시 실행 가능 그룹:

- **batch A (의존 없음 또는 T0-01 만 의존)**: T0-01 → (T0-02, T0-03, T0-17, T0-18) 동시
- **batch B**: T0-04, T0-06, T0-10 (각각 T0-02 또는 T0-03 의존)
- **batch C**: T0-05, T0-07, T0-11, T0-12, T0-13 (B 의존)
- **batch D**: T0-08, T0-09, T0-14, T0-15, T0-16 (C 의존)

최대 동시 3 worktree 룰 (M-4) 하에서, batch A 시작 시 3 task 동시 → batch B 진입 시 다시 3 동시 …

## Layer 0 DoD (멀티 게이트)

(M-3 의 4 게이트를 layer 단위에서도 일괄 확인)

- [ ] **G-1 acceptance**: 모든 T0-* task 의 acceptance test 가 통과 (각 `T0-*.done.md` 에 결과 첨부)
- [ ] **G-2 unit**: `cd backend && uv run pytest` 통과 (smoke + 각 task 단위 unit 합)
- [ ] **G-2 unit (frontend)**: `cd frontend && pnpm test` 통과 (vitest smoke + utils.ts cn)
- [ ] **G-3 lint/type**:
  - `cd backend && uv run ruff check . && uv run mypy --strict src/`
  - `cd frontend && pnpm lint && pnpm typecheck`
  - 모두 clean (warnings=errors)
- [ ] **G-4 spec-checklist**:
  - spec-1 §3 디렉토리 트리와 실제 산출 트리 일치 (스크립트 `scripts/verify-task.sh layer-0` 가 `find ... -type d` diff)
  - spec-3 §3 의 9 테이블 컬럼명·타입·NOT NULL 이 SQLModel 클래스와 1:1 (alembic autogenerate diff empty)
  - spec-11 §2 의 9 type scale + risk-* / cta-* 토큰이 globals.css 에 존재 (`grep --count`)
  - spec-16 §4-§7 의 test infra 존재 (`pytest --collect-only`, `pnpm test --reporter=basic`)
- [ ] **smoke 실행 검증**: 로컬 `uv run uvicorn app.main:app --workers 1` 가동 후 `curl http://localhost:8000/healthz` → `{"status":"ok"}` 200, `curl /api/v1/config` → 4 필드 JSON. `cd frontend && pnpm dev` → `localhost:5173` 빈 페이지 + Pretendard 로드 확인 (network tab)
- [ ] **CI green**: PR 단위 GitHub Actions 5 job 모두 통과
- [ ] **DB 무결성**: `sqlite3 data/contract.db ".schema"` 가 spec-3 와 일치, `python -c "import chromadb; c = chromadb.PersistentClient('data/chroma'); print([col.name for col in c.list_collections()])"` 출력에 3 collection (`standards`, `precedents`, `stats`)
- [ ] **deployment dry-run**: Railway preview deploy 가 build + healthcheck 통과, Vercel preview deploy 가 빈 페이지 렌더

## Layer 1 진입 조건

- 본 Layer 0 DoD 8 항 모두 [x]
- `tasks/layer-0/` 의 모든 `T0-*.done.md` 존재 (todo / claimed / blocked 0건)
- `scripts/advance-layer.sh 1` 실행 시 exit 0 → `tasks/layer-1/T1-*.todo.md` claimable 상태로 토글
- `data/contract.db` + `data/chroma/` 가 영속 (gitignore, 운영자 1회 init 후 layer 진행 동안 유지)

## 주요 의존 spec 인용 (구현 시 반드시 다시 읽기)

- spec-1 §7 deployment + spec-6 §7.0 prebake 산출물 영속 디스크 mount: Railway `/data` volume 결정 → `DATABASE_URL=sqlite:////data/contract.db`
- spec-3 §3.7 PRAGMA: `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;` lifespan 부착
- spec-11 §2 ink.500 = `#475569` (slate-600, WCAG 보정 결과). body 색은 ink.500 이상만 사용
- spec-16 §4 testcontainers 미도입 (해커톤 timeframe, in-memory SQLite + tmp_path chroma)
- spec-15 §10.5 sample HTML 3건 narrative 매트릭스 — Layer 0 에서는 *파일명만* 결정, 본문은 Layer 1 (T1-15) 에서 채움

## 산출물 검증 명령

```bash
# 1. backend smoke
cd backend && uv run uvicorn app.main:app --workers 1 --port 8000 &
sleep 2
curl -s http://localhost:8000/healthz | jq .
curl -s http://localhost:8000/api/v1/config | jq .
pkill -f uvicorn

# 2. frontend smoke
cd ../frontend && pnpm dev --port 5173 &
sleep 5
curl -s http://localhost:5173/ | grep -q 'Pretendard'
pkill -f vite

# 3. layer DoD 게이트
../scripts/verify-task.sh layer-0
../scripts/advance-layer.sh 1
```

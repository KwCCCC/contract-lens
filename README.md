# 계약돋보기 (Contract Magnifier)

연고전 AI 해커톤 Business Track 출품작. 사용자가 업로드한 계약서를 (1) 정부 표준계약서, (2) 같은 업종 익명 계약 통계, (3) 판례 DB와 비교해 **차이점**을 30초 안에 리포트로 제공한다.

위법 여부 같은 법률 판단은 직접 내리지 않고 **비교 사실만 제공**한다(변호사법 §109 회피). 우려 조항은 행정 진정 패키지·문서 양식 등으로 연결한다.

---

## 데모

### 1. 계약서 업로드

![](docs/mockups/demo/01-upload.png)

### 2. 분석 1단계 — Document Parse

![](docs/mockups/demo/02-analyzing-step1.png)

### 3. 분석 2단계 — Information Extract

![](docs/mockups/demo/03-analyzing-step2.png)

### 4. 분석 3단계 — 표준계약서 비교

![](docs/mockups/demo/04-analyzing-step3.png)

### 5. 분석 4단계 — 판례 매칭

![](docs/mockups/demo/05-analyzing-step4.png)

### 6. 분석 5단계 — 리포트 합성

![](docs/mockups/demo/06-analyzing-step5.png)

### 7. 리포트

![](docs/mockups/demo/07-report.png)

### 제품 소개 페이지 (`/product`)

![](docs/mockups/demo/08-product.png)

원본 HTML 목업은 `docs/mockups/demo/*.html`. PNG 재생성:

```bash
cd frontend && node capture-mockups.mjs
cd .. && uv run --frozen --project backend python scripts/compose-upload.py
```

---

## 스택

- **Backend**: Python 3.12, FastAPI, SQLAlchemy + Alembic, ChromaDB, Upstage API (Document Parse / Information Extract / Solar Pro 3)
- **Frontend**: Vite + React + TypeScript, TailwindCSS, shadcn/ui (Radix)
- **Infra**: Railway (backend) + Vercel (frontend), SQLite + Persistent Volume
- **패키지**: `uv` (backend), `pnpm` (frontend)

---

## 디렉토리 구조

```
.
├── backend/                 FastAPI 앱 (app/main.py)
│   ├── src/app/             도메인 코드
│   ├── alembic/             마이그레이션
│   ├── seed/                prebake 시드 데이터
│   ├── tests/               pytest (unit + integration)
│   └── Dockerfile, Procfile, railway.toml
├── frontend/                Vite + React SPA
│   ├── src/                 features/ + components/
│   └── e2e/                 Playwright
├── docs/
│   ├── contract-magnifier-proposal.pdf   기획서 (SSOT)
│   ├── DEPLOY.md            배포 매뉴얼 (Railway + Vercel)
│   └── superpowers/         specs/, plans/ (작업 흐름 산출물)
├── scripts/                 worker chain / seed / verify 자동화
├── data/                    로컬 DB·캐시 (gitignored)
└── CLAUDE.md                레포 컨텍스트 + worker mode 룰
```

---

## 로컬 실행

### Backend

```bash
cd backend
uv sync
cp ../.env.example .env   # UPSTAGE_API_KEY, ADMIN_TOKEN 등
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

prebake 시드(판례·표준계약서·샘플 리포트)는 최초 1회:

```bash
uv run python -m app.prebake.seed_cli
uv run python -m app.prebake.sample_cli --no-mock
```

### Frontend

```bash
cd frontend
pnpm install
pnpm gen           # backend openapi.json + sse_schema.json → TS 타입 생성
pnpm dev           # http://localhost:5173
```

`frontend/.env.local`에 `VITE_API_BASE=http://localhost:8000`.

---

## 테스트 / 게이트

```bash
# backend
cd backend
uv run pytest
uv run ruff check .
uv run mypy --strict src

# frontend
cd frontend
pnpm test
pnpm lint
pnpm typecheck
```

---

## 배포

상세 절차는 `docs/DEPLOY.md` 참조. 요약:

- `main` push → Railway(backend) / Vercel(frontend) 자동 배포
- Railway Volume `/app/backend/data` 에 SQLite + Chroma 영속
- Vercel root = `frontend/`, build = `pnpm build`, output = `dist/`

---

## 환경변수

| Key | 용도 |
|-----|------|
| `UPSTAGE_API_KEY` | Upstage Document Parse / Information Extract / Solar Pro 3 |
| `ADMIN_TOKEN` | `/admin/*` 가드 |
| `DATABASE_URL` | `sqlite:///./data/contract.db` |
| `OPT_IN_TTL_MIN` | 익명 통계 opt-in 보유 분 |
| `MAX_UPLOAD_MB`, `MAX_PAGES` | 업로드 제한 |
| `ALLOWED_EXTENSIONS` | `.pdf` |
| `VITE_API_BASE` | frontend → backend URL |

`.env`, 샘플 계약서 PII는 절대 커밋하지 않는다.

---

## Upstage API 활용

| API | 본 서비스 역할 |
|-----|---------------|
| Document Parse | 한국 계약서 표·도장·손글씨 특약·다중 페이지 구조 보존 파싱 |
| Information Extract | 임대인·임차인·보증금·갱신·위약금·관할법원 등 정형 추출 |
| Solar Pro 3 | 추출 조항을 표준 조항·판례와 의미 매칭 + 한국어 해설 |
| Document Classify | (옵션) 계약 종류 자동 분류 |

---

## 작업 흐름

해커톤 산출물은 `docs/superpowers/{specs,plans}/`에 누적된다. 자율 worker chain 실행 규약은 `CLAUDE.md §10` 참고.

# Spec 16 — Dev & Test Strategy

계약돋보기 (Contract Magnifier). spec-1 의 toolchain 합의 (ruff / mypy / pytest / vitest / playwright / pre-commit / GitHub Actions) 위에 *어떻게 짜고, 어디까지 테스트하고, 어떻게 머지에 안전하게 도달하는가* 의 단일 진실 공급원 (SSOT).

본 spec 가 닫는 것:
- TDD 적용 범위 / boundary
- Test pyramid + layer 별 책임
- E2E 자동화 vs manual 분담
- Upstage API 의 test double 전략 (cassette proxy)
- Coverage 목표 / 게이트
- Pre-commit hook 구성
- CI matrix (jobs / 버전 / OS / libreoffice 설치)
- Agent (writing-plans → executing-plans → verification) 흐름과 TDD 의 결합

본 spec 가 닫지 않는 것:
- 각 core 영역의 *어떤 test signature* — 해당 spec (5 / 7 / 8 / 9) 의 plan 단계에 명시
- Observability / 메트릭 / 알람 (spec-14)
- Lint rule fine-tune (ruff config 의 select / ignore 디테일은 코드 작성 시 결정)

---

## 1. Decision log

| ID | 항목 | 결정 | 근거 핵심 |
|---|---|---|---|
| T-1 | TDD 적용 범위 | Pragmatic TDD — *core domain* 만 | 해커톤 timeframe + solo dev + INDEX 의 critical spec (5/7/8/9) 와 boundary 일치 |
| T-2 | Test pyramid 형태 | Balanced diamond — unit 30 / integration 60 / E2E 10. layer 별 책임 분리 | 외부 의존 7종 의 실패 모드가 핵심 risk → integration 비중 큼 |
| T-2.5 | E2E 자동화 / manual 분담 | Playwright E2E-fake 자동 3건 + 시연 D-1 manual 체크리스트 | spec-1 §7 "시연 D-3 부터 auto-deploy off" 와 일관 |
| T-3 | Coverage 게이트 | 영역별 차등 — core: line ≥ 85% + branch ≥ 80% PR 차단 / 기타: informational | 결정 T-1 의 boundary 와 동일 |
| T-4 | Upstage test double | Cassette proxy (vcrpy) — production code 안 분기 0, `UPSTAGE_BASE_URL` 만 swap. unit 은 client 반환 Pydantic mock, 실패 path 는 httpx MockTransport | production code 와 test code 의 분리 강제. cassette ↔ e2e fixture sync 문제 자동 해결 |
| T-5 | Pre-commit 구성 | Standard — ruff / mypy --strict (incremental) / eslint / tsc --noEmit / openapi export / gitleaks / cassette secret grep | spec-1 의 S-1 / S-8 (type 어긋남 컴파일 단계 catch) 를 commit 단계까지 |
| T-6 | CI 구조 | GitHub Actions — 6 분리 jobs + 단일 버전 (Python 3.12 / Node 20) + Prebuilt Docker image (libreoffice 포함) + cassette proxy step | prod 환경과 동일 버전, job 분리로 path filter skip |
| T-7 | Agent + TDD 흐름 | writing-plans = task 별 *test signature 박제* (core only) → executing-plans = subagent 가 red commit → green commit 자동 → PR 단 사람 review → CI green → "완료" claim | spec-1 의 결정과 결합, test signature 가 agent 의 즉흥 판단 회피 |

각 결정의 옵션 비교 + grill-me 7 라운드 결과는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 2. Core domain boundary (T-1 의 구체화)

TDD 강제 + coverage 게이트 + plan 에 test signature 박제 의 대상.

### 2.1 Core 영역 (module 화이트리스트)

```
backend/src/app/services/
  pii_masking/                # spec-5
  document_sources/           # spec-7 의 PdfSource / ImageSource / HwpSource / Factory
  upstage/                    # spec-7 의 client (Document Parse / Info Extract / Doc Classify / Solar Pro 3 / Solar Embedding), retry / timeout / JSON parse 실패
  cache/                      # spec-4 의 cache_key sha256, Tier1 / Tier2 분기
  comparison/                 # spec-9 의 RAG 알고리즘 (BM25 / Dense / RRF / Reranker / Parent-Child chunking), 비교 룰
  pipeline/                   # spec-8 의 status 전이 룰 (queued → parsing → ... → done), partial failure 처리
  guardrails/                 # spec-1 §5 한도 강제 — MAX_UPLOAD_MB / MAX_PAGES / per-IP cap / global cap / Upstage 1 RPS semaphore / Origin 검증 / Content-Type 화이트리스트
```

**`guardrails/` 의 의의**: spec-1 §5 의 한도들은 회귀 시 *외부 손해 직결* (DoS / 비용 누수 / 평판 손실). 본래 route handler 안에 분산될 수 있는 로직을 *risk-bearing function 한 곳* 으로 응집. routes 가 thin handler 가 되는 부산 효과.

### 2.2 Peripheral 영역 (TDD 강제 X, coverage informational)

```
backend/src/app/
  routes/                     # thin handler — guardrails / services 호출만. integration test 로 cover
  config/                     # pydantic-settings — type 안전이 mypy 로 보장
  observability/              # 로깅 glue
  main.py / lifespan          # startup / shutdown
backend/alembic/versions/     # migration
frontend/src/components/      # vitest 미적용 (playwright e2e 가 cover)
```

### 2.3 Boundary 변경 절차

새 영역이 core 에 들어가야 하는가의 판단:
- *외부에 손해를 직접 끼칠 risk* 가 있나? (PII leak, false +/- 비교, Upstage 비용 누수, legal liability, 한도 풀림 등)
- 변경 시 사람이 *eyeballing* 으로 회귀 잡기 어려운가?

위 둘 다 yes → core. 화이트리스트에 추가 + `pyproject.toml` 의 `[tool.coverage.run] source` 갱신.

---

## 3. Test pyramid + layer 책임 (T-2 의 구체화)

### 3.1 Layer 정의

| Layer | 무엇이 real / 무엇이 fake | 디렉토리 | 비용 / 속도 |
|---|---|---|---|
| **L1. Unit** | 순수 함수만. 모든 외부·DB·HTTP fake | `backend/tests/unit/` | 0, < 1s 전체 |
| **L2. Integration (in-process + 로컬 외부 real)** | FastAPI route + SQLite tmp + Chroma in-memory + **real libreoffice** + **fake Upstage (cassette proxy)** | `backend/tests/integration/` | 0, 30s ~ 2분 |
| **L3. Contract (real Upstage)** | L2 + real Upstage 호출. PR CI skip, nightly 또는 수동 | `backend/tests/integration/` + `@pytest.mark.upstage_real` | $ 발생, 수 분, flake 가능 |
| **L4. E2E-fake** | Playwright → real Vite build → real FastAPI → fake Upstage (cassette proxy) | `frontend/tests/e2e/` | 0, 1~2분 |
| **L5. E2E-real (manual)** | 시연 노트북 → real frontend → real backend → real Upstage | `docs/superpowers/specs/spec-16-demo-rehearsal-checklist.md` 의 체크리스트 | $ 발생, 시연 D-1 한정 |

### 3.2 Layer 별 비중 / 책임

- **L1 (30%)**: PII regex, cache_key 결정성, RRF 산식, status 전이 룰, Pydantic validator, guardrails 의 정책 함수 (예: `is_within_upload_limit`)
- **L2 (60%)**: route → DB → service → 외부 mock → 응답 검증. pipeline 의 stage 별 전이, 부분 실패, libreoffice 변환 실제 결과, **route layer 의 negative path** (한도 초과 / Origin 불일치 / Content-Type 거부 등)
- **L3 (~5%)**: Upstage 응답 schema drift 감지용 contract test. nightly 또는 시연 D-1 수동
- **L4 (~10%)**: Mode A 샘플 조회 / Mode B 업로드 happy path / SSE 재연결. real Vite + real FastAPI + cassette proxy
- **L5 (manual)**: 시연 환경의 풀-run smoke. 자동화 X

비중은 *기대 LOC 비율* 이 아니라 *기대 결함 발견 가능성 / 시간 cost 의 균형*. 정량 강제 X.

### 3.3 Negative path integration test 의무

route layer 의 한도 강제 / guardrails 회귀를 잡기 위해 L2 에 negative path test 의무:

```
test_upload_exceeds_30mb_returns_413
test_unsupported_mime_type_returns_415
test_per_ip_rate_limit_returns_429
test_global_rate_limit_returns_503
test_origin_mismatch_returns_403
test_pages_exceed_100_returns_422
```

위 6건은 L2 integration 의 happy path 와 함께 PR 차단 게이트. coverage 영역 화이트리스트에 `app.services.guardrails/` 가 포함되어 game 게이트가 enforced.

### 3.4 Layer marker 규칙

```python
# pytest markers (conftest.py)
@pytest.mark.unit          # L1
@pytest.mark.integration   # L2
@pytest.mark.upstage_real  # L3 — PR CI skip
```

```bash
# 로컬 / PR CI
uv run pytest -m "not upstage_real"

# nightly / 시연 D-1
uv run pytest -m upstage_real
```

---

## 4. E2E 전략 (T-2.5 의 구체화)

### 4.1 E2E-fake 자동 (Playwright)

**시나리오 1 — Mode A 샘플 조회**

```
1. baseURL / 진입
2. "샘플 분석 결과 보기" 카드 클릭
3. /reports/{prebaked_report_id} 로 이동 확인
4. 위험 태그 1개 클릭 → 4단 비교 (내 계약 / 표준 / 통계 / 판례) 펼침 visible
5. 각 컬럼 텍스트 non-empty assert
6. 출처 링크 href non-empty assert
```

**시나리오 2 — Mode B 업로드 happy path**

```
1. baseURL / 진입
2. 업로드 카드 → fixture PDF (backend/tests/fixtures/sample_employment.pdf) 첨부
3. POST /api/v1/analyze 응답 202 + job_id 확인
4. EventSource open → stage event 흐름 (parsing → extracting → classifying → retrieving → comparing → assembling → done) 수신
5. /reports/{report_id} 자동 이동
6. 조항 N개 이상 표시 + 위험 태그 ≥ 1 visible
```

**시나리오 3 — Mode B 진행 중 새로고침 → SSE 재연결**

```
1. baseURL / 진입 → 업로드 → SSE open
2. retrieving stage 도중 (about 30s after start) 페이지 새로고침
3. localStorage 의 active_jobs[] 에서 job_id 복구
4. GET /api/v1/jobs/{id} 로 catch-up
5. SSE 재연결 (Last-Event-ID 헤더) → 누락 이벤트 catch-up
6. done 도착 → /reports/{report_id}
```

**Fake Upstage 의 구체 구현**:

production code 에 *test-only 분기 박지 않음*. cassette proxy (HTTP-level stub) 가 모든 환경의 Upstage 응답을 cassette 으로 재생.

```
1. backend/scripts/cassette_proxy.py — vcrpy cassette 을 HTTP server 로 띄움
   - 인자: --cassette tests/integration/cassettes/e2e_mode_b.yaml --port 8001
   - /v1/document-digitization, /v1/information-extraction, /v1/document-classification 등 endpoint 별 cassette 매칭
2. backend 가 환경변수 UPSTAGE_BASE_URL=http://localhost:8001 로 띄움
3. backend production code 는 baseURL 만 봄 — fake mode 분기 0
```

**Prod 환경 settings validation**:

```python
# backend/src/app/config.py
from pydantic_settings import BaseSettings
from pydantic import field_validator
import os

class Settings(BaseSettings):
    upstage_base_url: str = "https://api.upstage.ai"

    @field_validator("upstage_base_url")
    @classmethod
    def validate_prod_url(cls, v: str) -> str:
        # Railway 환경에서는 반드시 api.upstage.ai 만 허용
        if os.getenv("RAILWAY_ENVIRONMENT_NAME") and "api.upstage.ai" not in v:
            raise ValueError(
                f"Production environment must use api.upstage.ai, got {v}. "
                f"This is a safety guard against misconfigured cassette proxy."
            )
        return v
```

### 4.2 시연 D-1 manual 체크리스트

`docs/superpowers/specs/spec-16-demo-rehearsal-checklist.md` (spec 작성 시 신규 생성). 항목:

```
[ ] 시연 노트북 chrome 에서 baseURL / 접근 → Mode A 카드 클릭 → 리포트 즉시 표시
[ ] 위험 태그 → 4단 비교 펼침 정상
[ ] Mode B — 시연용 PDF 1건 업로드 → SSE 채널 open → done 5분 이내
[ ] 같은 PDF 재업로드 → Tier 1 cache hit < 500ms
[ ] 두 탭에서 동시 업로드 → queue_position 표시 정상
[ ] 30MB 초과 PDF 업로드 → 413 graceful
[ ] HWP 5MB 업로드 → libreoffice 변환 → done
[ ] 시연장 wifi 에서 SSE 5분 idle 후 heartbeat 정상
[ ] 비교 엔진 핵심 조항 5건 (해고 / 임금 / 연장근로 / 퇴직금 / 안전) 사람 검증 — top-k 표준조항 / 판례 의미 정합
```

---

## 5. Upstage Test double (T-4 의 구체화)

### 5.1 Unit (L1) — Pydantic 모델 반환 mock

```python
# backend/tests/unit/test_comparison_engine.py
def test_rrf_score_combination(mocker):
    mocker.patch(
        "app.services.upstage.embed_client.embed",
        return_value=EmbeddingResponse(vectors=[[0.1, 0.2, ...]]),
    )
    # 순수 RRF 산식 검증, httpx 자체는 부르지 않음
```

httpx / openai SDK 의 응답 객체를 직접 mock 하지 않는다. *우리 client 함수의 반환 Pydantic 모델 인스턴스* 만 만든다.

### 5.2 Integration (L2) — Cassette proxy

cassette 은 *integration test 의 직접 재생* 과 *E2E 의 HTTP proxy 재생* 양쪽에서 활용. 한 곳에 두는 source-of-truth.

```python
# backend/tests/integration/test_analyze_happy_path.py
@pytest.mark.integration
@pytest.mark.vcr(
    cassette_library_dir="backend/tests/integration/cassettes",
    filter_headers=["Authorization", "API-Key", "Upstage-Api-Key"],
    record_mode="none",  # 기존 cassette 만 사용, 신규 녹화는 명시 모드에서만
)
async def test_analyze_employment_pdf(client, tmp_path):
    pdf = open("backend/tests/fixtures/sample_employment.pdf", "rb")
    response = await client.post("/api/v1/analyze", files={"file": pdf})
    assert response.status_code == 202
```

**Cassette proxy 동작**:

```python
# backend/scripts/cassette_proxy.py (개략)
from fastapi import FastAPI, Request
import vcr
import yaml

app = FastAPI()

# cassette 로딩 — 모든 endpoint 의 응답을 path / method / body hash 로 인덱싱
cassette_data = load_cassette(args.cassette)

@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def replay(request: Request, full_path: str):
    key = f"{request.method}:{full_path}:{await body_hash(request)}"
    if key in cassette_data:
        return JSONResponse(
            cassette_data[key]["response"]["body"],
            status_code=cassette_data[key]["response"]["status"]
        )
    return JSONResponse({"error": "cassette miss"}, status_code=599)
```

**Cassette 갱신 흐름**:
- **신규 cassette 작성** (사람만 가능): `uv run python scripts/record_cassette.py <test_name>` 실행 → real `UPSTAGE_API_KEY` 사용 → 1회 녹화 → API key 마스킹 자동 검증 → git add
- **Agent 의 신규 녹화 금지**: agent 가 cassette 누락 발견 시 stop + "cassette 필요" 메시지. 사용자 명시 실행 후 재진행
- **정기 갱신**: 시연 D-7 / D-3 / D-1 의 contract test 결과를 보고 schema drift 발견 시 사람이 수동 재녹화
- **Cassette 노화 marker**: cassette yaml 에 `recorded_at: 2026-05-12` 메타. contract test (L3) 가 nightly 또는 D-1 manual 에 schema drift 잡음

**API key 마스킹 안전망**:
- pre-commit 의 `cassette-secret-scan` (T-5) 이 `sk-` / `up_` / `Bearer ` prefix grep → match 시 commit block
- gitleaks 가 보조
- vcrpy 의 `filter_headers` 가 1차 방어
- `scripts/record_cassette.py` 가 녹화 직후 자체 검증

### 5.3 실패 path (L1 / L2) — httpx MockTransport

```python
# backend/tests/unit/test_upstage_client_retry.py
@pytest.mark.unit
async def test_document_parse_5xx_retries_once(mocker):
    transport = httpx.MockTransport(lambda req: (
        httpx.Response(503) if req.extensions.get("retry_attempt", 0) == 0
        else httpx.Response(200, json={...})
    ))
    client = UpstageClient(transport=transport)
    result = await client.parse_document(pdf_bytes)
    assert transport.call_count == 2  # 1 fail + 1 success
```

실패 path 는 cassette 으로 만들지 않는다 (real 5xx 의 우연 녹화 불가). MockTransport 가 status_code / TimeoutException / connection_error 를 명시적으로 강제.

### 5.4 Contract test (L3)

```python
# backend/tests/integration/test_upstage_contract.py
@pytest.mark.upstage_real
async def test_document_parse_response_schema_real():
    client = UpstageClient()  # real
    result = await client.parse_document(read_fixture_pdf())
    assert isinstance(result, DocumentParseResponse)
    # schema 의 핵심 필드 존재만 검증, 값은 무관 (idempotent X)
```

Nightly 또는 시연 D-7/D-3/D-1 수동 실행. PR CI 에서 skip (`-m "not upstage_real"`).

---

## 6. Coverage 게이트 (T-3 의 구체화)

### 6.1 Core 게이트 (PR 차단)

```toml
# backend/pyproject.toml
[tool.coverage.run]
source = [
    "app.services.pii_masking",
    "app.services.document_sources",
    "app.services.upstage",
    "app.services.cache",
    "app.services.comparison",
    "app.services.pipeline",
    "app.services.guardrails",
]
branch = true

[tool.coverage.report]
fail_under = 85
exclude_lines = [
    "pragma: no cover",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
```

```bash
# CI backend-test job
uv run pytest -m "not upstage_real" \
    --cov --cov-branch \
    --cov-fail-under=85 \
    backend/tests/unit backend/tests/integration
```

Branch coverage ≥ 80% 는 별도 step 에서 검증:

```bash
uv run coverage json -o coverage.json
uv run python scripts/check_branch_coverage.py --min 80 coverage.json
# branch coverage 가 80% 미만이면 비-zero exit
```

### 6.2 Peripheral coverage (informational)

```bash
# 별도 호출, 게이트 없이 report 만
uv run pytest -m "not upstage_real" \
    --cov=app.routes --cov=app.config --cov=app.observability \
    --cov-report=term \
    --cov-report=html:htmlcov-peripheral \
    backend/tests/unit backend/tests/integration
```

PR 코멘트 봇 (`py-cov-action/python-coverage-comment-action`) 으로 변경 영역 coverage 만 표시. 게이트 X.

### 6.3 Frontend coverage

```bash
pnpm vitest run --coverage
```

**Vitest coverage 측정 대상**:
- `src/hooks/` — `useEventSource`, `useUploadAnalyze`, `useActiveJobs` 등
- `src/api/` — `problem-details`, `config` 파싱
- `src/utils/` — `time-format`, `status-label` 등 순수 함수

**Vitest coverage 측정 제외**:
- `src/components/` — UI 컴포넌트 (playwright e2e 가 cover)
- `src/pages/` — 페이지 컴포넌트
- `src/main.tsx`, `src/router.tsx` 등 진입점

```ts
// frontend/vitest.config.ts
export default defineConfig({
  test: {
    coverage: {
      include: ['src/hooks/**', 'src/api/**', 'src/utils/**'],
      exclude: ['src/components/**', 'src/pages/**'],
      reporter: ['text', 'json', 'html'],
    },
  },
});
```

PR 코멘트만, 게이트 X. 단 hooks / api / utils 영역의 coverage 변화는 PR 코멘트에 highlight.

Playwright e2e 의 coverage 는 별도 측정 안 함.

---

## 7. Pre-commit hook (T-5 의 구체화)

### 7.1 `.pre-commit-config.yaml`

```yaml
default_language_version:
  python: python3.12

repos:
  - repo: local
    hooks:
      - id: openapi-export
        name: Export OpenAPI schema
        entry: bash -c 'cd backend && uv run python scripts/export_openapi.py'
        language: system
        files: '^backend/.*\.py$'
        pass_filenames: false
        require_serial: true

      - id: cassette-secret-scan
        name: Scan vcrpy cassettes for API keys
        entry: bash -c '! rg -n "(sk-[A-Za-z0-9]{20,}|up_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9]{20,})" "$@"'
        language: system
        files: 'backend/tests/integration/cassettes/.*\.yaml$'

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.0  # spec 작성 시 latest pin
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.11.0
    hooks:
      - id: mypy
        args: [--strict, --incremental]
        files: '^backend/src/.*\.py$'
        additional_dependencies:
          - pydantic>=2
          - sqlmodel
          - httpx
          - openai
          - sse-starlette

  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.4
    hooks:
      - id: gitleaks

  - repo: local
    hooks:
      - id: eslint
        name: ESLint (changed)
        entry: bash -c 'cd frontend && pnpm exec eslint --max-warnings 0 "$@"' --
        language: system
        files: '^frontend/src/.*\.(ts|tsx)$'

      - id: tsc-noemit
        name: TypeScript noEmit (project-wide)
        entry: bash -c 'cd frontend && pnpm exec tsc --noEmit'
        language: system
        files: '^frontend/src/.*\.(ts|tsx)$'
        pass_filenames: false
        require_serial: true
```

### 7.2 우회 정책

- `--no-verify` 는 *사용자 본인* 의 의식적 1회 우회만 허용
- Agent 의 `--no-verify` 사용 **금지** — spec-1 의 산출물 안전성 / verification-before-completion 원칙 위배
- pre-commit hook 실패 시 agent 는 "hook 실패 → 원인 진단 → 수정 → 새 commit" 흐름 (사용자 메모리의 *Git Safety Protocol* 과 일관)

### 7.3 Hook 비활성 케이스

- `tsc-noemit` 가 매 commit 마다 project-wide 빠른 실행 (~3s) 가정. 실측 후 느리면 incremental 모드로 조정 — plan 단계 실측 후 확정

---

## 8. CI matrix (T-6 의 구체화)

### 8.1 Workflow 파일 구성

```
.github/workflows/
  ci.yml              # 6 jobs (PR + main push)
  docker-ci-image.yml # main push 시 ghcr 에 prebuilt image 빌드
  nightly.yml         # cron, real Upstage contract test
```

### 8.2 `ci.yml` 의 6 jobs

```yaml
name: CI

on:
  pull_request:
  push:
    branches: [main]

jobs:
  backend-lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: cd backend && uv sync
      - run: cd backend && uv run ruff check .
      - run: cd backend && uv run ruff format --check .
      - run: cd backend && uv run mypy --strict src/

  backend-openapi-drift:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: cd backend && uv sync
      - run: cd backend && uv run python scripts/export_openapi.py > /tmp/openapi.json
      - run: diff /tmp/openapi.json backend/openapi.json

  backend-test:
    runs-on: ubuntu-latest
    container: ghcr.io/<org>/cm-backend-ci:latest  # libreoffice 포함
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: cd backend && uv sync
      - run: cd backend && uv run alembic upgrade head
      - run: cd backend && uv run pytest -m "not upstage_real" --cov --cov-branch --cov-fail-under=85
      - run: cd backend && uv run coverage json -o /tmp/cov.json
      - run: cd backend && uv run python scripts/check_branch_coverage.py --min 80 /tmp/cov.json
      - uses: actions/upload-artifact@v4
        with:
          name: coverage-backend
          path: backend/.coverage

  frontend-lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
      - uses: pnpm/action-setup@v3
      - run: cd frontend && pnpm install
      - run: cd frontend && pnpm gen:types
      - run: cd frontend && pnpm eslint .
      - run: cd frontend && pnpm tsc --noEmit

  frontend-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
      - uses: pnpm/action-setup@v3
      - run: cd frontend && pnpm install
      - run: cd frontend && pnpm gen:types
      - run: cd frontend && pnpm vitest run --coverage
      - uses: actions/upload-artifact@v4
        with:
          name: coverage-frontend
          path: frontend/coverage

  e2e:
    runs-on: ubuntu-latest
    needs: [backend-test, frontend-test]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
      - uses: astral-sh/setup-uv@v3
      - uses: pnpm/action-setup@v3
      - name: Start cassette proxy
        run: |
          cd backend
          uv sync
          uv run python scripts/cassette_proxy.py \
            --cassette tests/integration/cassettes/e2e_mode_b_happy.yaml \
            --port 8001 &
          npx wait-on http://localhost:8001/health
      - name: Start backend
        env:
          UPSTAGE_BASE_URL: http://localhost:8001
          DATABASE_URL: "sqlite+aiosqlite:///tmp/cm.db"
        run: |
          cd backend
          uv run alembic upgrade head
          uv run python scripts/seed_reference.py
          uv run python scripts/prebake_samples.py
          uv run uvicorn app.main:app --port 8000 &
          npx wait-on http://localhost:8000/healthz
      - name: Start frontend dev server
        run: |
          cd frontend
          pnpm install
          pnpm gen:types
          VITE_API_BASE_URL=http://localhost:8000 pnpm dev &
          npx wait-on http://localhost:5173
      - name: Run Playwright
        run: cd frontend && pnpm exec playwright install --with-deps chromium && pnpm exec playwright test
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: frontend/playwright-report
```

### 8.3 `docker-ci-image.yml`

```yaml
name: Build CI Docker image

on:
  push:
    branches: [main]
    paths:
      - 'Dockerfile.ci'
      - '.github/workflows/docker-ci-image.yml'

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      packages: write
    steps:
      - uses: actions/checkout@v4
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/build-push-action@v6
        with:
          context: .
          file: Dockerfile.ci
          push: true
          tags: ghcr.io/<org>/cm-backend-ci:latest
```

`Dockerfile.ci`:

```dockerfile
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-core libreoffice-writer \
    curl git ripgrep \
    && rm -rf /var/lib/apt/lists/*
RUN pip install uv
```

### 8.4 `nightly.yml`

```yaml
name: Nightly contract test

on:
  schedule:
    - cron: '0 18 * * *'  # 매일 KST 03:00 (UTC 18:00 전일)
  workflow_dispatch:

jobs:
  upstage-real:
    runs-on: ubuntu-latest
    container: ghcr.io/<org>/cm-backend-ci:latest
    env:
      UPSTAGE_API_KEY: ${{ secrets.UPSTAGE_API_KEY }}
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: cd backend && uv sync
      - run: cd backend && uv run pytest -m upstage_real
```

### 8.5 시연 운영 규약 (spec-1 §7 와 일관)

- 시연 D-3 부터 Railway / Vercel auto-deploy off
- CI 는 그대로 동작 (PR merge 자체는 가능, deploy 만 manual)
- 시연 D-1 manual 체크리스트 (4.2) 실행 + nightly 마지막 1회 직접 trigger
- 시연 D-3 부터 retrieval 알고리즘 (chunking / RRF k / Reranker model) 코드 freeze. 어떤 commit 도 retrieval/comparison 코드 건드리지 않음

---

## 9. Agent + TDD 흐름 (T-7 의 구체화)

### 9.1 writing-plans 단계의 plan 구조

Core 영역의 plan 은 task 별로 다음 섹션 강제:

```markdown
### Task 5.3 — PII 마스킹: 주민등록번호

**의존**: spec-5 의 PII 정의

**Test signatures (red 작성 단계)**:
- `tests/unit/pii/test_rrn.py::test_rrn_full_pattern_redacted`
- `tests/unit/pii/test_rrn.py::test_rrn_no_dash_pattern_redacted`
- `tests/unit/pii/test_rrn.py::test_rrn_in_korean_paragraph`
- `tests/unit/pii/test_rrn.py::test_rrn_negative_birthdate_unchanged`
- `tests/unit/pii/test_rrn.py::test_rrn_century_digit_branch_1234`

**Impl (green 단계)**:
- 파일: `backend/src/app/services/pii_masking/rrn.py`
- 함수: `mask_rrn(text: str) -> str`
- 패턴: 후술 (spec-5)

**Acceptance**:
- 위 5개 test green
- `uv run pytest --cov=app.services.pii_masking.rrn --cov-branch tests/unit/pii/test_rrn.py` 의 라인·branch coverage 100%
- mypy --strict 통과
```

Peripheral 영역의 plan 은 위 강제 X. task 만 나열.

### 9.2 executing-plans 단계의 cycle

각 core task 의 subagent 실행 흐름. **사람 confirm 없이 자동 진행** (B-pure). PR 단에서 사람이 git diff 한 번 review.

```
1. subagent receives task
2. red:    test 파일 작성
           uv run pytest -x tests/unit/pii/test_rrn.py
           → 모두 red 확인 (impl 아직 없어서 ImportError 또는 AssertionError)
3. self-review: subagent 가 plan 의 acceptance criteria 다시 읽고 edge case 누락 자문
                → 누락 발견 시 추가 test 작성, 누락 없으면 진행
4. git add tests/... && git commit -m "test: pii rrn red"
5. green:  impl 작성
           uv run pytest -x tests/unit/pii/test_rrn.py
           → 모두 green 확인
6. coverage:  uv run pytest --cov=app.services.pii_masking.rrn --cov-branch
              → 100% 확인
7. git add src/... && git commit -m "impl: pii rrn green"
8. 다음 task 자동 진행
```

**Commit message convention**:
```
test: <영역> <기능> red
impl: <영역> <기능> green
fix:  <영역> <기능> <bug>  (시연 freeze 이후 hotfix 만)
refactor: <영역> <기능> <개선>  (필요 시만)
```

**Commit 분리의 의미**: PR diff 에서 *test commit* 과 *impl commit* 따로 검토 → git bisect 시 회귀 commit 정확히 짚음.

### 9.3 Verify 흐름 — Local fast + CI green 2-stage

**Local fast (agent 가 commit 직전 자동)**:
```
[ ] pre-commit hook 통과 (changed files 만, hook 가 자동)
[ ] uv run pytest -m unit -x 통과 (< 10s)
[ ] uv run python scripts/export_openapi.py + drift 0 (< 3s)
```

총 < 30s. agent 의 dev cycle 안에서 자연스러움.

**CI green (agent 가 push 후 polling)**:
```
[ ] backend-lint            (ruff + mypy --strict)
[ ] backend-openapi-drift   (export 후 diff)
[ ] backend-test            (unit + integration + line/branch coverage 게이트)
[ ] frontend-lint           (eslint + tsc --noEmit)
[ ] frontend-test           (vitest + coverage report)
[ ] e2e                     (playwright 3 시나리오)
```

총 3~7분.

**"완료" claim 의 정의**:
1. agent 가 모든 core task 의 commit 완료
2. git push origin <branch>
3. PR open (또는 이미 open 상태에 push)
4. `gh pr checks <pr>` polling — 모든 required check green
5. CI fail 시 logs 보고 fix commit → 재 push → 재 polling
6. 모든 check green → "완료" claim + 사용자에게 PR review 요청

사용자 로컬에 libreoffice 컨테이너 / playwright browser 설치 강요 없음. evidence 의 진위성은 CI isolation 이 보장.

### 9.4 Subagent 보호 규칙

- `--no-verify` 금지 (pre-commit hook fail 시 진단·수정 → 새 commit)
- coverage 게이트 fail 시 *test 추가* 로만 해결 (코드 변경으로 분기 제거 금지)
- **Cassette 신규 녹화 금지** — agent 가 cassette 누락 발견 시 stop + "cassette 필요" 메시지. 사용자 명시 실행 후 재진행
- **Cassette 기존 항목 수정 금지** — 재녹화 필요 시 사용자 review 필수
- **Retrieval 알고리즘 변경 시 사용자 명시 승인 필수** — chunking 크기 / RRF k 계수 / Reranker model / BM25 토크나이저 등. 시연 D-3 이후 절대 금지
- **Snapshot test 자동 갱신 금지** (snapshot 도입 시) — `pytest --snapshot-update` 같은 flag 사용 금지

---

## 10. Fixture / Golden 데이터 관리

### 10.1 디렉토리

```
backend/tests/
  fixtures/
    sample_employment.pdf            # 표준 근로계약서 1건 (PII 마스킹됨)
    sample_employment_modified.pdf   # 위험 조항 포함 변형 1건
    sample_employment.hwp            # HWP 변형
    sample_image.jpg                 # 이미지 입력 테스트용 (단일 페이지)
  integration/
    cassettes/                       # vcrpy — integration test + cassette proxy 양쪽에서 활용
      analyze_happy_path.yaml
      analyze_cache_hit.yaml
      pipeline_classify_failure.yaml
      e2e_mode_b_happy.yaml
      e2e_mode_b_sse_reconnect.yaml
      ...

frontend/tests/
  e2e/
    mode_a_sample.spec.ts
    mode_b_happy.spec.ts
    mode_b_sse_reconnect.spec.ts
    fixtures/
      sample_employment.pdf          # backend fixture 의 심볼릭 링크 또는 복사
```

### 10.2 갱신 규칙

- **샘플 PDF**: 시연 직전 변경 시 prebake_samples.py 재실행 → 새 sha256 → cache_entries / reports 갱신. Mode A 의 진입점 (samples 테이블) 도 동기 갱신
- **Cassette**: 위 §5.2 의 정책
- **PDF/HWP fixture 추가**: 사용자가 본인 눈으로 PII 마스킹 확인 → git add

### 10.3 PII 안전망

- 모든 fixture PDF 는 *익명화된 샘플* (실명 / 주민번호 / 계좌 / 연락처 미포함)
- pre-commit 의 gitleaks 가 fixture 파일도 스캔
- 별도 review: 새 fixture 추가 PR 시 사용자가 본인 눈으로 확인

---

## 11. 의존 spec / 다음 작업

### 11.1 본 spec 가 닫지 않은 결정 (다른 spec 으로 위임)

| 위임 대상 | 항목 |
|---|---|
| spec-5 (pii-masking) | 구체 regex 패턴, test signature 의 입력·출력 케이스 |
| spec-7 (upstage-integration) | client retry / timeout 의 구체 정책, MockTransport 시뮬레이션 케이스, libreoffice subprocess 테스트의 fixture HWP |
| spec-8 (pipeline-orchestration) | stage 별 test signature, partial failure 케이스, status 전이 테이블 |
| spec-9 (comparison-engine) | RAG 알고리즘 test signature (RRF / Reranker / Parent-Child) |
| spec-4 (cache-strategy) | cache_key test 케이스, Tier 1 / Tier 2 분기 test |
| spec-10 (api-contract) | route handler integration test signature, ProblemDetails schema, SSE event 검증, guardrails 의 한도 강제 endpoint 동작 |
| spec-12 (frontend-architecture) | vitest 단위 (hooks/api/utils), useEventSource 훅의 EventSource mock 패턴, localStorage active_jobs CRUD |
| spec-13 (ui-interactions) | playwright 시나리오 3건의 selector / a11y / SSE 재연결 시뮬레이션 |
| spec-14 (observability) | log assertion 의 형태 (구조화 로깅 → integration test 가 log 도 검증?) |

### 11.2 본 spec 의 확정 사항 (다른 spec 의 전제)

- Core 영역 화이트리스트 (§2.1) — `guardrails/` 포함 7개 영역. 신규 영역 추가는 boundary 변경 절차 (§2.3) 거침
- Pytest marker: `unit` / `integration` / `upstage_real`
- Coverage 게이트: core line 85% + branch 80% (PR 차단)
- Upstage test double: unit 모델 mock / integration·E2E cassette proxy / 실패 MockTransport
- E2E: Playwright 자동 3건 (Mode A / Mode B happy / SSE 재연결) + manual D-1 체크리스트
- Pre-commit: ruff + mypy + eslint + tsc + openapi export + gitleaks + cassette grep
- CI: 6 분리 jobs + 단일 버전 + prebuilt Docker image (ghcr.io/<org>/cm-backend-ci:latest)
- Agent 흐름: plan 에 test signatures (core only) + subagent 자동 red commit + green commit + PR 단 사람 review + CI green = completion
- Fixture: `backend/tests/fixtures/` (PDF / 이미지 / HWP) + `cassettes/`
- Cassette proxy = test code 와 production code 분리 (production 안 `UPSTAGE_FAKE_MODE` 분기 0)
- `--no-verify` agent 금지, cassette 신규 녹화 사람만, retrieval 알고리즘 변경 사용자 승인

### 11.3 확장 경로 (해커톤 미구현)

| 항목 | 현재 | 확장 시 swap |
|---|---|---|
| Snapshot test on comparison | manual D-1 검증 만 | syrupy 도입 + 5~10건 golden file (spec-15 도착 후) |
| Mutation testing | 없음 | mutmut on core |
| Performance regression test | 없음 | pytest-benchmark on RRF / retrieval / cache_key |
| Visual regression test | 없음 | playwright snapshot |
| 다중 버전 matrix | 단일 (Python 3.12 / Node 20) | SaaS 화 시 LTS 매트릭스 |
| E2E real Upstage 자동 | manual | 시연 이후 nightly 자동화 |
| Coverage 보고 봇 | informational | Codecov / Coveralls 통합 |
| Pre-push hook | 없음 | mypy / pytest fast subset 을 pre-push 로 분리 |
| Distributed test | 없음 | pytest-xdist (테스트 수 증가 시) |
| Eval set (precision@k / NDCG) | 없음 | 도메인 전문가 라벨링 100건 + 정량 게이트 |

---

## 12. plan 단계 실측 체크리스트

spec-16 단계에서 검증 못한 가정. 첫 plan 실행 시 확인 후 결과를 본 spec 의 미주에 기록.

```
[ ] tsc --noEmit project-wide 가 pre-commit 에서 < 5s 인가 (느리면 incremental 모드 전환)
[ ] mypy --incremental 의 cache invalidation 이 changed file 단위로 정확한가
[ ] vcrpy cassette 의 평균 크기 (Document Parse 100p 응답) — git 무게 부담 시 git-lfs 도입 결정
[ ] cassette_proxy.py 의 body_hash 매칭이 multipart upload 같은 비결정적 boundary 에도 안정한가
[ ] ghcr.io 의 prebuilt image pull 시간 vs apt-get install libreoffice 시간 비교 (실측)
[ ] Playwright e2e job 의 backend startup wait timing — wait-on 의 retry / timeout fine-tune
[ ] coverage --fail-under 가 line 만 게이트, branch 는 별도 script 로 게이트 — script 의 정확성 검증
[ ] gitleaks 의 default rule 이 Upstage API key prefix 도 catch 하는가 (catch 안 하면 custom rule 추가)
[ ] 시연 D-3 retrieval 코드 freeze 시점에 manual smoke 1회 실행 (핵심 조항 5건 사람 검증)
[ ] Settings validation 의 RAILWAY_ENVIRONMENT_NAME 검사가 Railway 실 환경에서 정확히 set 되는지
```

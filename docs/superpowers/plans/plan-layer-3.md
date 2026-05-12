# Layer 3 — API Surface & Observability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development`. 본 layer 는 endpoint 묶음이라 task 간 독립성 높아 worktree 3 동시 풀가동. OpenAPI schema git 커밋 (T3-11) 만 sequential.

**Goal:** Layer 2 의 파이프라인 코어를 외부에 노출 — (1) FastAPI app 의 모든 endpoint (jobs / sub-resource / reports / samples / config / admin) + (2) SSE handler + (3) ProblemDetails (RFC 7807) 전역 exception handler + (4) STAGE_LABELS 한국어 9종 + (5) verify_origin dependency + (6) cost_events INSERT hook + (7) admin endpoint (KPI 카드 + Upstage 비용 분포 + per_api_stats) + (8) OpenAPI schema git 커밋 + drift 검증 + (9) `pnpm gen` 으로 TypeScript 타입 자동 생성.

**Architecture:** FastAPI APIRouter 단일 prefix `/api/v1/`. resource 스타일 (POST /jobs + sub-resource events/cancel/opt-in/result + reports 독립). 동기 단일 endpoint = POST /api/v1/jobs 가 Tier 1 hit → 200 inline report / Tier 2 miss → 202 job_id. sse-starlette `EventSourceResponse`. CORS strict (allow_credentials=False, methods 3종, headers 3종) + verify_origin dependency. admin = `/api/v1/admin/*` prefix + `X-Admin-Token` header. 전역 exception handler RFC 7807 + 확장 필드 `code` (StrEnum from spec-7 errors).

**Tech Stack:** FastAPI, sse-starlette (EventSourceResponse + proxy 호환 헤더), pydantic v2 (RFC 7807 ProblemDetails + Discriminated Union), `openapi-typescript` + `json-schema-to-typescript` + `json-schema-to-zod` (TS gen).

## 포함 Spec

| Spec | 적용 범위 |
|---|---|
| spec-10 (api-contract) | 전체 — endpoint 표면 + ProblemDetails + STAGE_LABELS + verify_origin + operationId 규칙 + GET /config 4 필드 + samples 메타만 + reports 단일 자원 (Mode A/B 공유) + sub-resource 라우팅 |
| spec-14 (observability) | §3-§5 — cost_events INSERT hook 부착 검증 + admin endpoint (running_jobs / total_cost_usd / cost_per_analysis_usd / Upstage 비용 분포 / per_api_stats) + sessionStorage + X-Admin-Token (admin SPA UI 는 Layer 4) |
| spec-8 / spec-9 | 본 layer 가 *호출* 책임. 모듈 추가 없음 |

## 산출 디렉토리 트리 (Layer 3 종료 시 신규)

```
backend/src/app/
  api/
    endpoints/
      jobs.py                  # POST /api/v1/jobs (Tier 1/2 분기), GET /jobs/{id}/events (SSE), POST /jobs/{id}/cancel, POST /jobs/{id}/opt-in, GET /jobs/{id}/result
      reports.py               # GET /api/v1/reports/{id}
      samples.py               # GET /api/v1/samples (메타 list), GET /api/v1/samples/{id} (prebaked_report_id 포함)
      admin.py                 # GET /api/v1/admin/stats (KPI 3 카드), GET /api/v1/admin/cost-distribution, GET /api/v1/admin/per-api-stats, GET /api/v1/admin/recent-errors
      config.py                # 이미 Layer 0 — 변경 없음
      health.py                # 이미 Layer 0
    deps.py                    # get_session + verify_origin + verify_admin_token
    exceptions.py              # 전역 exception handler (RFC 7807) + error_code 매핑
    operation_id.py            # snake_case `<resource>_<action>` operationId 자동 생성
    middleware.py              # CORS strict + verify_origin pre-router dep + request_id
    schemas/
      problem_details.py       # ProblemDetails Pydantic
      stage_labels.py          # STAGE_LABELS 한국어 9종 (single source StrEnum)
  sse/
    handler.py                 # GET /jobs/{id}/events handler — pre-router 검증 (404) + spec-8 §3.2 의 race 안전판 + EOF sentinel 송신
  observability/
    __init__.py
    cost_repo.py               # cost_events 집계 query (KPI 3 + 비용 분포 + per_api_stats + recent_errors)
    error_recorder.py          # `_record_job_error` helper (error_type 만 영속, raw exception 은 stdout)
  prebake/
    openapi_dump.py            # `python -m app.prebake.openapi_dump > backend/openapi.json` — git 커밋 대상

backend/openapi.json           # git 커밋 대상 (drift CI 검증 source)
backend/sse_schema.json        # StageEvent JSON schema dump (json-schema-to-typescript 입력)

frontend/src/
  lib/
    api-client.ts              # openapi-fetch + middleware (ProblemDetails throw + FALLBACK 9종)
  types/
    api.d.ts                   # openapi-typescript 생성 (gen 산출, git 커밋)
    sse.d.ts                   # json-schema-to-typescript 생성
    schemas.ts                 # json-schema-to-zod 생성 (runtime parse 필요 시)

scripts/
  gen-api-types.sh             # `pnpm gen` 의 backend 측 (`uv run python -m app.prebake.openapi_dump`)
  ci-drift-check.sh            # backend/openapi.json 과 live app generate diff 비교 → diff 0 강제

.github/workflows/
  ci.yml                       # 추가 job: api-drift (openapi.json diff check)
```

## Task 목록

각 task 의 코드 + acceptance test 는 `tasks/layer-3/T3-*.todo.md`.

| Task | 1줄 설명 | spec_refs | depends_on |
|---|---|---|---|
| T3-01-problem-details | `api/schemas/problem_details.py` Pydantic + `code` 확장 필드 + StrEnum single source 위치 명시 (spec-7 errors.py 와 정합) | spec-10 D-3, §9.4 | T1-05 (errors.py StrEnum) |
| T3-02-exception-handler | `api/exceptions.py` 전역 exception handler — NoClausesError → 422 + analysis_no_clauses / UpstageQuotaError → 503 + upstage_quota / UpstageSchemaMismatch → 502 + upstage_schema_mismatch 등 매핑 표 | spec-10 §9, spec-9 D-4 | T3-01, T2-12 (NoClausesError) |
| T3-03-cors-verify-origin | `api/middleware.py` CORS (allow_credentials=False, methods=['GET','POST','OPTIONS'], headers=['content-type','x-admin-token','x-request-id']) + `verify_origin` dependency (Origin/Referer prefix 매칭) + 사전 425 misuse 미주 처리 | spec-10 §10 | T0-04 (Settings) |
| T3-04-stage-labels | `api/schemas/stage_labels.py` STAGE_LABELS 한국어 9종 (queued: "대기 중", parsing: "PDF 변환 및 텍스트 추출", classifying: "조항별 dimension 분류" 등 — spec-10 §6.3 인용) | spec-10 §6.3 | — |
| T3-05-operation-id | `api/operation_id.py` snake_case `<resource>_<action>` 자동 생성 함수 + FastAPI app 부착 | spec-10 §10.4 | T0-09 |
| T3-06-post-jobs | `api/endpoints/jobs.py` POST /api/v1/jobs — multipart upload + `_stream_and_hash` → cache lookup → Tier 1 hit: 200 + report inline (status/report_id) / Tier 2 miss: jobs INSERT + TaskManager.spawn(run_pipeline) → 202 + job_id + try/finally (cleanup tmp) + double-submit 방어 (server 측) | spec-10 §5, §6.1, spec-4 D-3 | T2-14, T1-15, T3-02 |
| T3-07-sse-handler | `sse/handler.py` GET /api/v1/jobs/{id}/events — pre-router 검증 (jobs 부재 → 404) + sse-starlette EventSourceResponse + `pubsub.subscribe` → catch-up (DB 의 미수신 stage 채움) → 본 큐 read + EOF sentinel 송신 + proxy 호환 헤더 (`X-Accel-Buffering: no`) | spec-10 §6.2, spec-8 §3.2 | T2-04, T2-05 |
| T3-08-cancel | POST /api/v1/jobs/{id}/cancel — T2-19 매트릭스 호출 (404/409/200) + `_mark_cancelled` 응답 | spec-10 §6.2, spec-8 §4.3 | T2-19 |
| T3-09-opt-in | POST /api/v1/jobs/{id}/opt-in — body `{ opt_in: bool, consent_acknowledged: bool }` + 사전 404 검증 + consent_acknowledged 강제 + `handler.opt_in_decision()` 호출 + idempotent first-write-wins + audit trail (consent_acknowledged_at) | spec-10 §6.2, spec-5 §10, spec-8 §7.3 | T2-16 |
| T3-10-get-result | GET /api/v1/jobs/{id}/result — OptInStore + reports + jobs.status 매트릭스 (running → 425 too early, done + opt_in 미결정 → 200 from OptInStore, done + opt_in true → 200 from reports, failed/cancelled → 410 통일 + detail 에 jobs.status/completed_at) | spec-10 §6.1, spec-8 §7.5 | T2-17 |
| T3-11-get-reports | `api/endpoints/reports.py` GET /api/v1/reports/{id} — Mode A/B 공유 자원 + 404/200 단순 | spec-10 §6.4 | T2-01 |
| T3-12-samples-list | `api/endpoints/samples.py` GET /api/v1/samples (id/title/industry/description/prebaked_report_id/risk_summary) + GET /api/v1/samples/{id} 메타 단건 | spec-10 §7.x, spec-13 trigger (risk_summary 컬럼) | T0-06 (samples SQLModel + risk_summary 컬럼 보정) |
| T3-13-admin-token-dep | `api/deps.py` `verify_admin_token` (header `X-Admin-Token` == ADMIN_TOKEN env, 미일치 시 401) | spec-14 D-3 | T0-04 (ADMIN_TOKEN env) |
| T3-14-admin-stats | `api/endpoints/admin.py` GET /api/v1/admin/stats — KPI 3 (running_jobs = TaskManager.size, total_cost_usd since_start, cost_per_analysis_usd = SUM/COUNT) | spec-14 §5, §6 | T3-13, T2-03 (TaskManager.size) |
| T3-15-admin-cost-distribution | GET /api/v1/admin/cost-distribution — donut chart source (api 별 cost SUM) | spec-14 §5.2 | T3-13 |
| T3-16-admin-per-api-stats | GET /api/v1/admin/per-api-stats — count + avg_latency_ms + sum_cost_usd per api | spec-14 §5.3 | T3-13 |
| T3-17-admin-recent-errors | GET /api/v1/admin/recent-errors — `_record_job_error` 가 영속한 error_type 만 노출 (raw exception PII 차단) + since_5min | spec-14 §5.4 | T3-13 |
| T3-18-cost-recorder | `observability/error_recorder.py` `_record_job_error(job_id, exc)` helper — error_type 만 jobs.last_error_type 영속, raw 는 `log.exception()` stdout. spec-9 의 모든 fatal catch site (`_analyze_with_stage_events`, `run_pipeline`) 가 호출 | spec-14 Q1 | T0-06 |
| T3-19-openapi-dump | `prebake/openapi_dump.py` 가 FastAPI app 의 OpenAPI schema → `backend/openapi.json` 출력. 동시에 SSE event Pydantic → `backend/sse_schema.json` (json-schema-to-typescript 입력) | spec-10 §10.4, spec-12 D-4 | T3-06 ~ T3-17 (모든 endpoint 정의 후) |
| T3-20-pnpm-gen | `frontend` 의 `scripts.gen` = `openapi-typescript backend/openapi.json -o src/types/api.d.ts && json-schema-to-typescript backend/sse_schema.json -o src/types/sse.d.ts && json-schema-to-zod ... ` + predev/prebuild hook + 산출 git 커밋 | spec-12 D-4 | T3-19 |
| T3-21-openapi-fetch-client | `frontend/src/lib/api-client.ts` openapi-fetch + middleware (응답 검증 → ProblemDetails throw + server `title` 우선 + FALLBACK 9종) | spec-12 D-4 | T3-20 |
| T3-22-ci-drift-check | `.github/workflows/ci.yml` 에 `api-drift` job 추가 — backend dump 후 git diff 가 empty 강제 | spec-1 §7.bis | T3-19, T0-15 |
| T3-23-app-factory-wire | `app/main.py` 의 lifespan 에 모든 endpoint router include + middleware + exception handler + STAGE_LABELS import (StrEnum init 검증) + TaskManager + OptInStore (60s sweeper) 부착 | spec-1 §10 | T3-02, T3-03, T3-06 ~ T3-17, T2-15 |

총 23 task. batch:

- batch A (모델/dep): T3-01, T3-04, T3-05, T3-13 (4, cap 3)
- batch B: T3-02, T3-03, T3-18
- batch C (endpoints): T3-06, T3-07, T3-08, T3-09, T3-10, T3-11, T3-12 (cap 3 동시)
- batch D: T3-14, T3-15, T3-16, T3-17
- batch E (gen + wire): T3-19 → T3-20 → T3-21 / T3-22 / T3-23 sequential

## Layer 3 DoD

- [ ] **G-1 acceptance**: 모든 T3-* endpoint 의 acceptance test (httpx.AsyncClient 로 직접 호출) — 특히
  - POST /api/v1/jobs Tier 1 hit (sha256 prebaked match) → 200 + report inline
  - POST /api/v1/jobs Tier 2 miss → 202 + job_id, 이어서 SSE 구독 → 9 stage 진행 → done event → GET /result 200
  - SSE catch-up: subscribe 늦게 → DB 의 미수신 stage event 모두 catch-up 으로 도착
  - POST /cancel running → 200 cancelled, done → 409, unknown → 404
  - POST /opt-in true → reports 영속 / false → 영속 없음 / consent_acknowledged=false → 422
  - GET /result 매트릭스 5종 (200/200/200/410/425/404)
  - ProblemDetails 모든 4xx/5xx 응답 (Content-Type=application/problem+json, code 확장 필드)
  - CORS preflight: 허용 origin → 200, 비허용 → 4xx
  - admin endpoint: ADMIN_TOKEN 미설정 → 401, 정상 → 200 + KPI 3 + 카드 source 4종
- [ ] **G-2 unit**:
  - `cd backend && uv run pytest tests/api tests/observability tests/sse -v` 통과
  - 통합 (`tests/integration/test_full_pipeline.py`): 가짜 Upstage stub + 실제 Chroma seed 로 Mode B 단일 시나리오 전체 → 9 stage event 순차 + done event + GET /result → 200
- [ ] **G-3 lint/type**:
  - `uv run mypy --strict src/` 전체 통과 (이전 layer 포함)
  - `uv run ruff check src/` clean
  - `cd frontend && pnpm typecheck` 통과 (gen 산출 사용)
- [ ] **G-4 spec-checklist**:
  - spec-10 §6 의 endpoint 표 (HTTP method + path + status code 매트릭스) ↔ 실 라우터 1:1 (OpenAPI dump 비교 스크립트)
  - spec-10 §7.1 ReportResponse 8 Pydantic ↔ frontend `src/types/api.d.ts` 의 type 1:1 (gen drift = empty)
  - spec-10 §9.4 error_code 표 ↔ ProblemDetails handler 매핑 1:1
  - spec-10 §10.4 operationId 형식 = `<resource>_<action>` snake_case (모든 endpoint 검증)
  - spec-14 §5-§6 의 admin endpoint 4종 + 응답 JSON shape 1:1
- [ ] **OpenAPI drift**:
  - `uv run python -m app.prebake.openapi_dump > backend/openapi.json && git diff --exit-code backend/openapi.json` → 0
  - `cd frontend && pnpm gen && git diff --exit-code src/types/` → 0
- [ ] **cost_events 통합**:
  - Mock 시나리오 (Upstage 4 API 호출) → cost_events 4 row + admin/cost-distribution 응답이 분포 비율 일치
  - error 시나리오 → recent-errors 응답에 error_type 만 (raw exception 없음 검증)

## Layer 4 진입 조건

- Layer 3 DoD 모두 [x]
- `backend/openapi.json` + `frontend/src/types/api.d.ts` git 커밋 영속
- `pnpm dev` 가 frontend 빌드 통과 (gen 산출 사용)
- admin endpoint 4종 + 사용자 endpoint 8종 모두 응답 OK
- `scripts/advance-layer.sh 4` exit 0

## 주요 의존 spec 인용

- spec-10 §10.2: `verify_origin` 은 prefix 매칭 — production CORS_ALLOWED_ORIGINS 환경변수 ↔ Origin/Referer 헤더 startswith. 425 misuse 는 일반 405 fallback (spec-10 미주 인용)
- spec-10 §9.4: error_code single source = `app/upstage/errors.py` 의 StrEnum (Layer 1 T1-05). 본 layer 가 재정의 금지 (drift 방지)
- spec-10 §6.1 GET /result 매트릭스: jobs.status + OptInStore + reports 결합 (5종 응답). 410 통일은 spec-8 §7.5 결정에 따른 것
- spec-14 §6 admin SPA 인증: header `X-Admin-Token` + frontend sessionStorage 운반. 본 layer 는 server 측만, SPA 는 Layer 4
- spec-12 D-4: `pnpm gen` predev/prebuild 자동 — `package.json` scripts 의 `predev` / `prebuild` hook 부착
- spec-13 trigger: samples.risk_summary 컬럼이 Layer 0 T0-06 의 SQLModel 에 *없을* 수 있음 — 본 layer 진입 전 검증. 부재 시 Layer 0 보정 task 자동 발동 (`samples_risk_summary_column.todo.md` 신설)

## 산출물 검증 명령

```bash
cd backend
uv run pytest tests/api tests/observability tests/sse tests/integration -v
uv run mypy --strict src/
uv run ruff check src/

# OpenAPI dump + drift
uv run python -m app.prebake.openapi_dump > openapi.json
git diff --exit-code openapi.json

# 통합 smoke (Tier 1 hit)
uv run uvicorn app.main:app --workers 1 --port 8000 &
sleep 2
curl -X POST -F "file=@../data/seeds/samples/sample-1-normal.pdf" http://localhost:8000/api/v1/jobs | jq .
# → 200 + report inline (prebaked match)

# admin (token 필요)
curl -H "X-Admin-Token: $ADMIN_TOKEN" http://localhost:8000/api/v1/admin/stats | jq .

# 종료
pkill -f uvicorn

# frontend gen + typecheck
cd ../frontend
pnpm gen
pnpm typecheck

../scripts/verify-task.sh layer-3
../scripts/advance-layer.sh 4
```

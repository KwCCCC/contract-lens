# Spec 10 — API Contract

계약돋보기 backend 의 REST + SSE 외부 표면의 단일 진실 공급원. spec-1 S-8 (OpenAPI 3.1 + RFC 7807 + `/api/v1/`), spec-4 D-1 (동기 lookup-then-branch 단일 endpoint), spec-7 의 error_code namespace, spec-8 §8.2 의 위임 (CreateJobBody / SSE event / cancel / opt-in / GET /result / 410·422·425) 을 닫는다.

본 spec 가 닫는 범위:
- REST endpoint 9종의 path / method / request / response / status 매트릭스
- SSE event Pydantic 모델 5종 (Annotated Discriminated Union) + SSE event name 매핑
- ProblemDetails (RFC 7807) 모델 + error_code namespace + 전역 exception handler
- 4xx/5xx 응답 매트릭스 (spec-8 §4.3 / §7.5 위임 닫힘)
- `GET /config` 응답 schema (한도 4종)
- CORS / Origin·Referer 검증 / OpenAPI 컨벤션 (tag / operationId / responses dict)
- SSE schema 동기화 도구 (`json-schema-to-typescript`) — spec-1 §7.bis 미주 닫힘
- `GET /healthz` minimal liveness

위임 (본 spec 가 닫지 않는 범위):
- `ReportResponse` 본체 (commentary / clauses / standard_match / precedent_match / industry_stats 등) → spec-9
- pipeline 본체 / SSE event 발송 시점 / OptInStore 의미 → spec-8
- PII 마스킹 본체 / `redact_report` / `restore_for_live` 등 함수 → spec-5
- jobs / reports / samples / cache_entries 컬럼 → spec-3
- Upstage 호출 내부 error → spec-7
- 클라 side openapi-fetch 통합 / SSE 소비 / cancel UI / opt-in 모달 → spec-12 / spec-13

선행 spec 보정 필요 (본 spec 가 trigger):
- spec-1 §4 의 `POST /api/v1/analyze` 표기 → `POST /api/v1/jobs` 로 변경 (Mode B 흐름 + §10 보안 표 1행)
- spec-1 §7.bis 미주 "정확한 도구 선택은 spec-10" → `json-schema-to-typescript` 채택 명시
- spec-1 §10 의 "Origin/Referer 검증" → 구현 위치 = 본 spec §10 `verify_origin` dependency
- spec-3 의 `samples` 테이블 → `description: TEXT NOT NULL` 컬럼 추가
- spec-8 §4.3 미해결 (cancel 404 vs 409) → 본 spec §6.4 가 404 not_found / 409 conflict 로 닫음
- spec-8 §7.5 미해결 (failed/cancelled GET /result) → 본 spec §6.3 가 410 gone 통일로 닫음

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | 분석 처리 모델 (REST 자원 표현) | **Resource 스타일 `POST /api/v1/jobs` + 동기 단일 endpoint + report 독립 자원**. Tier 1 hit = 200 + report inline 동봉, Tier 2 miss = 202 + job_id. job sub-resource = events / cancel / opt-in / result. report 는 reports/{id} 독립 자원 (Mode A prebaked + Mode B 영속 모두 같은 reports 테이블 row) |
| D-2 | SSE event 모델 + schema 동기화 | **별개 Pydantic 모델 5종 (StageEvent / ProgressEvent / DoneEvent / ErrorEvent / CancelledEvent) + Annotated Discriminated Union (`Field(discriminator="type")`)**. SSE event name = `type` 필드와 1:1. catch-up event 는 5종 중 적절한 것 재사용 (`_build_catchup_event` 가 status / current_stage 보고 분기). schema 동기화 = `backend/scripts/export_sse_schema.py` 로 JSON Schema 만들고 git 커밋 → frontend `json-schema-to-typescript` 변환 → `frontend/src/api/events.ts`. CI drift 검증 1줄 |
| D-3 | ProblemDetails + error_code namespace + status 매트릭스 | **RFC 7807 strict + 확장 필드 `code` (snake_case namespace) + 전역 exception handler**. Content-Type `application/problem+json`. error_code 는 ProblemDetails 와 SSE ErrorEvent 모두에서 동일 namespace. spec-8 §4.3 닫음 (cancel = 404 not_found / 409 conflict). spec-8 §7.5 닫음 (GET /result 의 failed / cancelled / opt_in=false / timeout 모두 **410 gone** 통일) |
| D-4 | Mode A endpoint + 정적 자원 | **samples 응답은 메타만 (id / title / industry / description / prebaked_report_id), reports 는 단일 자원 (Mode A/B 공유)**. 사용자가 카드 클릭 시 `GET /reports/{prebaked_report_id}` 별도 호출. reports 테이블 row 는 항상 masked (spec-5 §5.4 P-1~P-5). `GET /jobs/{id}/result` (job lifecycle 안 임시 결과) vs `GET /reports/{id}` (영속 자원) 의 두 endpoint 가 서로 다른 자원 모델 표현 |
| D-5 | versioning / config / CORS / OpenAPI 컨벤션 | **Path prefix `/api/v1/`** (FastAPI router prefix 1곳 강제). breaking change 시 `/api/v2/` 신설 정책만 박음. **`GET /config` 응답 = 4 필드** (max_upload_mb / max_pages / supported_extensions / supported_mime_types). 동시성 한도 미노출. **CORS** = exact origin whitelist + allow_credentials=False + methods (GET/POST/OPTIONS) + headers (Content-Type/Accept/Last-Event-ID) + max_age=600. POST 3종은 `verify_origin` dependency 로 추가 검증. **OpenAPI** = router 단위 tag + `<resource>_<action>` snake_case operationId + responses dict 에 ProblemDetails 명시. **`GET /healthz`** minimal liveness (`{status: "ok"}`) |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션 기록에 보존. 본 문서는 결과만.

---

## 2. Endpoint 목록

| Method | Path | Tag | operationId | 정상 응답 | 본 spec 정의 위치 |
|---|---|---|---|---|---|
| POST | `/api/v1/jobs` | jobs | `jobs_create` | 200 (Tier 1) / 202 (Tier 2) | §3 |
| GET | `/api/v1/jobs/{job_id}/events` | jobs | `jobs_stream_events` | 200 SSE | §4 |
| GET | `/api/v1/jobs/{job_id}/result` | jobs | `jobs_get_result` | 200 ReportResponse | §6 |
| POST | `/api/v1/jobs/{job_id}/cancel` | jobs | `jobs_cancel` | 202 | §6 |
| POST | `/api/v1/jobs/{job_id}/opt-in` | jobs | `jobs_opt_in` | 200 | §6 |
| GET | `/api/v1/reports/{report_id}` | reports | `reports_get` | 200 ReportResponse | §7 |
| GET | `/api/v1/samples` | samples | `samples_list` | 200 SamplesListResponse | §7 |
| GET | `/api/v1/config` | config | `config_get` | 200 ConfigResponse | §8 |
| GET | `/healthz` | health | `health_check` | 200 `{status:"ok"}` | §10 |

`/healthz` 는 `/api/v1/` prefix 밖 (Railway healthcheck root path 정합).

---

## 3. POST /api/v1/jobs — 분석 시작

### 3.1 Request

`multipart/form-data`:

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `file` | binary | yes | 계약서 파일. magic byte + 확장자 검증 |
| `consent_acknowledged` | bool (`"true"` / `"false"` 문자열) | yes | spec-5 §9.5 — 위탁 고지 동의 체크 |

Pydantic body 모델 (form field 파싱은 FastAPI `Form` 의존):

```python
# backend/src/app/api/jobs.py
@router.post("/jobs", ...)
async def create_job(
    file: UploadFile = File(...),
    consent_acknowledged: bool = Form(...),
    ...,
) -> CreateJobResponse: ...
```

추가 form 필드는 본 spec 채택 0 (opt_in 은 별도 endpoint POST /opt-in 에서 결정).

### 3.2 Response

```python
class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"

class CreateJobResponse(BaseModel):
    job_id: str                          # UUID4 hex (32자)
    status: Literal["queued", "done"]    # POST 응답 시점에는 둘 중 하나만 가능
    report_id: str | None                # Tier 1 hit 시 채워짐, Tier 2 miss 시 null
    report: ReportResponse | None        # Tier 1 hit 시 inline 동봉, 그 외 null
```

- **Tier 1 hit (200)**: `status="done", report_id=<>, report=<masked ReportResponse>`
- **Tier 2 miss (202)**: `status="queued", report_id=null, report=null`

클라는 `status` 로 분기 — `done` 이면 즉시 리포트 페이지, `queued` 이면 SSE 구독.

### 3.3 Status 매트릭스

| 시나리오 | status | code | 비고 |
|---|---|---|---|
| Tier 1 hit | 200 | — | inline report |
| Tier 2 miss → queued | 202 | — | job_id 반환 |
| consent_acknowledged 누락 / `false` | 422 | `validation_error` | spec-5 §9.5 사전 검증 |
| 확장자 UNKNOWN (`_detect_source_kind` UNKNOWN) | 422 | `unsupported_format` | spec-8 D-4 |
| magic byte mismatch (PDF 라고 했는데 PDF 아님) | 415 | `unsupported_media_type` | DocumentSource pre-validate (spec-1 §3) |
| Content-Length / 실제 size > MAX_UPLOAD_MB | 413 | `payload_too_large` | FastAPI 차단 + 명시적 검증 |
| Origin/Referer 검증 실패 | 403 | `forbidden_origin` | §10 `verify_origin` |
| Upstage Document Parse 실패 (Tier 2 miss 진입 직후 동기 호출 X — pipeline 안에서 발생) | (POST 응답 자체는 202) | — | error 는 SSE ErrorEvent 로 전달 |
| 내부 오류 | 500 | `internal_error` | unhandled exception |

POST 자체는 cache lookup + jobs insert + task spawn 만 동기. parse / extract / classify / retrieve / compare 의 실제 호출은 task 안 → 에러는 SSE 로.

---

## 4. GET /api/v1/jobs/{job_id}/events — SSE 구독

### 4.1 Request

- Method `GET`, Path `/api/v1/jobs/{job_id}/events`
- Header `Last-Event-ID: <seq>` (선택) — 재연결 시 catch-up 위해 마지막 받은 seq

### 4.2 Response

- 200 `Content-Type: text/event-stream`
- Body = SSE event stream (D-2 의 5종)
- 15s heartbeat (sse-starlette 자동, `: keepalive\n\n`)

자세한 흐름 = spec-8 §3.2.

### 4.3 Status 매트릭스

| 시나리오 | status | code | 분기 위치 |
|---|---|---|---|
| 정상 | 200 SSE | — | — |
| unknown job_id (사전 검증) | 404 ProblemDetails | `not_found` | **EventSourceResponse 진입 전** — handler 첫 라인 `session.get(Job, ...)` 후 None 이면 raise |
| terminal state (done/failed/cancelled) | 200 SSE + catch-up event 1개 + 즉시 close | — | EventSourceResponse 진입 후 |
| TOCTOU race (connect 도중 retention 이 jobs 지움) | 200 SSE + ErrorEvent(code="not_found") + close | — | EventSourceResponse 진입 후 — spec-8 §3.2 의 stream-안 fallback |

### 4.4 이중 layer 구현 패턴

```python
@router.get("/{job_id}/events", response_class=EventSourceResponse)
async def stream_events(
    job_id: str,
    request: Request,
    last_event_id: str | None = Header(None, alias="Last-Event-ID"),
    publisher: SsePublisher = Depends(get_publisher),
    session_factory: Callable = Depends(get_session_factory),
):
    # (1) 사전 검증 — EventSourceResponse 진입 전 HTTP 404
    async with session_factory() as session:
        if await session.get(Job, job_id) is None:
            raise problem(404, code="not_found", title="알 수 없는 분석")

    # (2) EventSourceResponse 진입 — stream 내부에 TOCTOU race fallback
    #     spec-8 §3.2 의 `if job is None: yield ErrorEvent(...)` 분기 유지
    async def gen():
        ...
    return EventSourceResponse(gen())
```

- (1) = 정상 사용자 경로의 명확한 404 (DevTools Network 에서 즉시 보임)
- (2) = retention sweep 등 race fallback. spec-8 §3.2 그대로 보존

---

## 5. SSE event 모델 (D-2 본체)

### 5.1 Pydantic 모델

`backend/src/app/sse/events.py`:

```python
from typing import Annotated, Literal
from datetime import datetime
from pydantic import BaseModel, Field

SseEventType = Literal["stage", "progress", "done", "error", "cancelled"]

class JobStage(str, Enum):
    QUEUED = "queued"
    FORMAT_CONVERSION = "format_conversion"
    VALIDATE_POST_CONVERSION = "validate_post_conversion"
    PARSING = "parsing"
    EXTRACTING = "extracting"
    CLASSIFYING = "classifying"
    RETRIEVING = "retrieving"
    COMPARING = "comparing"
    ASSEMBLING = "assembling"
    DONE = "done"

class StageEvent(BaseModel):
    type: Literal["stage"] = "stage"
    seq: int
    stage: JobStage
    stage_label: str                      # 사용자 표시 — §5.1.1 의 STAGE_LABELS lookup
    total_items: int | None = None        # retrieving 같은 item-based stage 의 N
    started_at: datetime                  # jobs.current_stage_started_at — ISO 8601 UTC

class ProgressEvent(BaseModel):
    type: Literal["progress"] = "progress"
    seq: int
    stage: JobStage
    item_id: str | None = None            # "clause_13" 등
    item_label: str | None = None         # "제13조 (해고)"
    item_status: Literal["queued", "running", "done", "failed"] | None = None
    item_substep: str | None = None       # "embedding" / "bm25" / "rerank"
    items_done: int | None = None
    items_total: int | None = None

class DoneEvent(BaseModel):
    type: Literal["done"] = "done"
    seq: int
    job_id: str
    report_id: str | None                 # opt_in 미결정 시 null
    report: ReportResponse                # live restored — spec-8 §7.1

class ErrorEvent(BaseModel):
    type: Literal["error"] = "error"
    seq: int
    code: str                             # §9 error_code namespace
    stage: JobStage | None = None
    item_id: str | None = None
    message: str                          # 사용자 표시 한국어

class CancelledEvent(BaseModel):
    type: Literal["cancelled"] = "cancelled"
    seq: int

SseEvent = Annotated[
    StageEvent | ProgressEvent | DoneEvent | ErrorEvent | CancelledEvent,
    Field(discriminator="type"),
]
```

### 5.1.1 STAGE_LABELS — stage code → 한국어 label

`backend/src/app/sse/stage_labels.py`:

```python
STAGE_LABELS: dict[JobStage, str] = {
    JobStage.QUEUED:                    "분석 요청 접수",
    JobStage.FORMAT_CONVERSION:         "문서 형식 변환 중",
    JobStage.VALIDATE_POST_CONVERSION:  "변환 무결성 검증 중",
    JobStage.PARSING:                   "표·조항 구조 인식 중",
    JobStage.EXTRACTING:                "근로 조건 항목 추출 중",
    JobStage.CLASSIFYING:               "조항 토픽 분류 중",
    JobStage.RETRIEVING:                "표준조항·판례·업종 통계 매칭 중",
    JobStage.COMPARING:                 "표준·판례 대비 차이 해석 중",
    JobStage.ASSEMBLING:                "분석 리포트 정리 중",
    JobStage.DONE:                      "분석 완료",
}
```

- server-side 박음. 클라 i18n 미도입 (한국어 hardcode 단일 환경)
- spec-8 §3.3 의 `_enter_stage` 가 `STAGE_LABELS[stage]` lookup 으로 StageEvent.stage_label 채움
- catch-up 시에도 동일 lookup
- Trust & Authority 톤 — 법무 분석 어휘 우선

### 5.2 SSE 발송 포맷

```python
def format_sse(event: SseEvent) -> str:
    return f"event: {event.type}\ndata: {event.model_dump_json()}\n\nid: {event.seq}\n\n"
```

- SSE event name 헤더 = `event.type` 와 1:1
- `id:` 헤더 = `event.seq` (브라우저 자동 Last-Event-ID 헤더 복원)

### 5.3 Catch-up event

`_build_catchup_event(job: Job) -> SseEvent`:

| job 상태 | 반환 event |
|---|---|
| `status=running` | `StageEvent(seq=job.last_event_seq, stage=job.current_stage, stage_label=..., started_at=...)` |
| `status=queued` | `StageEvent(seq=job.last_event_seq, stage=JobStage.QUEUED, ...)` |
| `status=done` + `report_id IS NOT NULL` (Tier 1 hit) | `DoneEvent(seq, job_id, report_id, report=reports.row)` |
| `status=done` + `report_id IS NULL` + OptInStore exists | `DoneEvent(seq, job_id, report_id=None, report=restore_report_for_live(...))` |
| `status=done` + 결과 없음 (opt_in=false / timeout) | `ErrorEvent(seq, code="gone", message="분석 결과가 만료되었습니다")` |
| `status=failed` | `ErrorEvent(seq, code=<last_error_code>, message=...)` |
| `status=cancelled` | `CancelledEvent(seq)` |

catch-up event 의 의도: SSE 재연결 시점에 클라가 *현재 lifecycle 상태* 1개 event 로 복원. item-level history (progress event) 는 미보관 — 클라는 다음 live event 부터 누적.

### 5.4 Schema 동기화 (D-2)

**Backend export**:

```python
# backend/scripts/export_sse_schema.py
from pydantic import TypeAdapter
import json, pathlib
from app.sse.events import SseEvent

schema = TypeAdapter(SseEvent).json_schema()
pathlib.Path("backend/sse_schema.json").write_text(
    json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True)
)
```

- 결과 = `backend/sse_schema.json` git 커밋
- pre-commit hook (spec-1 §7.bis 의 OpenAPI export 패턴 동일) 이 자동 export + stage
- CI drift 검증: `python backend/scripts/export_sse_schema.py && git diff --exit-code backend/sse_schema.json`

**Frontend TS 생성**:

```json
// frontend/package.json
{
  "scripts": {
    "gen:openapi": "openapi-typescript ../backend/openapi.json -o src/api/openapi.ts",
    "gen:sse": "json-schema-to-typescript ../backend/sse_schema.json > src/api/events.ts",
    "gen:types": "pnpm gen:openapi && pnpm gen:sse"
  }
}
```

- `json-schema-to-typescript` 가 discriminated union 자동 생성
- `pnpm gen:types` 가 Vercel build 첫 step (spec-1 §7) — backend 부팅 무관

---

## 6. job sub-resource endpoint

### 6.1 GET /api/v1/jobs/{job_id}/result

**Response model**: `ReportResponse` (본체는 spec-9. 본 spec 은 top-level 모델 존재 + `parties: dict[str,str]` 필드만 강제 — spec-8 §7.2 의 `restore_report_for_live` walker 가 사용).

**Status 매트릭스** (spec-8 §7.5 닫음):

| 시나리오 | jobs.status | jobs.report_id | OptInStore | status | code |
|---|---|---|---|---|---|
| Tier 1 hit | done | NOT NULL | None | 200 + reports row (masked) | — |
| Tier 2 done + opt_in 미결정 | done | NULL | exists | 200 + `restore_report_for_live(entry.clean_report)` (live) | — |
| Tier 2 done + opt_in=true (영속 후) | done | NOT NULL | None | 200 + reports row (masked) | — |
| Tier 2 done + opt_in=false | done | NULL | None | **410** | `gone` |
| Tier 2 done + 30분 timeout (sweeper) | done | NULL | None | **410** | `gone` |
| crash 후 startup B 의 false 마킹 | done | NULL | None | **410** | `gone` |
| failed | failed | NULL | None | **410** | `gone` (detail 에 마지막 stage / error_code) |
| cancelled | cancelled | NULL | None | **410** | `gone` |
| pipeline 진행 중 | queued/running | NULL | None | **425** | `too_early` |
| unknown job_id | — | — | — | 404 | `not_found` |

failed / cancelled 통일을 410 (Gone) 으로 — "분석은 끝났는데 결과 없음" 의 RFC 시맨틱 + 클라 UX (재업로드 유도) 정합.

구현: spec-8 §7.5 의 `get_result` 핸들러를 본 매트릭스로 확장.

### 6.2 POST /api/v1/jobs/{job_id}/cancel

**Request**: body 없음.

**Status 매트릭스** (spec-8 §4.3 닫음):

| 시나리오 | status | code |
|---|---|---|
| 정상 cancel 발동 | 202 | — |
| unknown job_id | 404 | `not_found` |
| 이미 terminal (done/failed/cancelled) | 409 | `conflict` |

구현: spec-8 §4.3 의 `cancel_job` 핸들러를 본 매트릭스로 보정.

```python
@router.post("/jobs/{job_id}/cancel", status_code=202)
async def cancel_job(
    job_id: str,
    task_manager: TaskManager = Depends(get_task_manager),
    session: AsyncSession = Depends(get_session),
):
    job = await session.get(Job, job_id)
    if job is None:
        raise problem(404, code="not_found", title="알 수 없는 분석")
    if job.status in {JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED}:
        raise problem(409, code="conflict", title="이미 종료된 분석")
    task_manager.cancel(job_id)
    return Response(status_code=202)
```

(`problem(...)` helper 는 §9.2.)

### 6.3 POST /api/v1/jobs/{job_id}/opt-in

**Request body**:

```python
class OptInBody(BaseModel):
    opt_in: bool
```

**Status 매트릭스**:

| 시나리오 | status | code |
|---|---|---|
| opt_in=true + store entry exists → 영속 성공 | 200 | — |
| opt_in=true + store entry None (timeout / 이미 결정 / failed / cancelled) | 410 | `gone` (detail 에 jobs.status / completed_at 노출) |
| opt_in=false + 미결정 (정상 idempotent) | 200 | — |
| opt_in=false + 이미 false (idempotent 재요청) | 200 | — |
| opt_in=true + 이미 true 영속 (idempotent 재요청) | 200 | — (또는 409 — §6.3.1 미주) |
| unknown job_id (opt_in 값 무관) | 404 | `not_found` |

구현: spec-8 §7.3 의 핸들러를 본 매트릭스로 보정 (unknown job 사전 검증 추가).

```python
@router.post("/jobs/{job_id}/opt-in", status_code=200)
async def opt_in(
    job_id: str,
    body: OptInBody,
    session: AsyncSession = Depends(get_session),
    store: OptInStore = Depends(get_opt_in_store),
):
    job = await session.get(Job, job_id)
    if job is None:
        raise problem(404, code="not_found", title="알 수 없는 분석")
    if body.opt_in is True:
        entry = await store.pop(job_id)
        if entry is None:
            raise problem(
                410, code="gone", title="분석 결과가 만료되었습니다",
                detail=f"job 의 마지막 상태: {job.status} ({job.completed_at.isoformat() if job.completed_at else ''})",
            )
        await _commit_opt_in_true(session, entry)
    else:
        await _commit_opt_in_false(session, job_id)
        await store.pop(job_id)
    return Response(status_code=200)
```

### 6.3.1 미주 — 이미 true 영속된 후 재요청

opt_in=true 가 *이미* 영속된 후 (jobs.opt_in=true, report_id NOT NULL) 동일 endpoint 가 opt_in=true 로 재요청 받으면:
- spec-8 §7.4 의 `_commit_opt_in_true` 가 `WHERE opt_in IS NULL` 라 rowcount=0 silent. 200 idempotent
- 그러나 시맨틱상 "이미 결정된 선택을 재요청" 은 409 conflict 도 합리적
- 본 spec 채택 = **200 idempotent** (구현 단순 + 사용자 UX 부드러움). 시맨틱 정확성보다 멱등성 우선

---

## 7. reports / samples endpoint

### 7.1 GET /api/v1/reports/{report_id}

**Response**: `ReportResponse` (masked, spec-5 §5.4 P-1~P-5 정합).

**ReportResponse 본체 Pydantic 모델 8 클래스** (spec-9 §7.1 가 *내용*, 본 spec 가 *위치*). 위치 = `backend/src/app/api/models/report.py`:

| # | 클래스 | 역할 |
|---|---|---|
| 1 | `Mark` | `text_span: str`, `severity: Literal["red","amber","green"]` — paragraphs 인라인 하이라이트 |
| 2 | `Paragraph` | `text: str`, `marks: list[Mark]` — clauses 본문 단위 |
| 3 | `ClauseMetadata` | `has_table: bool`, `has_stamp: bool`, `has_handwriting: bool` — Document Parse 신호 |
| 4 | `StandardCell` | `relevant: bool`, optional `reason / diff_text / source_id / source_url / source_title / contract_type` |
| 5 | `PrecedentCell` | `relevant: bool`, optional `reason / diff_text / source_id / source_url / court / decided_at / case_number` |
| 6 | `StatCell` | `relevant: bool`, optional `reason / diff_text / source_id / source_url / value_label / industry / year` |
| 7 | `Comparisons` | `standard: StandardCell`, `precedent: PrecedentCell`, `stat: StatCell` |
| 8 | `ClauseCard` | `id / clause_order / page / dimension_keys / severity / summary / source_text / paragraphs / commentary_text / comparisons / metadata` |
| - | `RiskSummary` | `level / total_clauses / red_count / amber_count / green_count / score / lawyer_cta` (top-level) |
| - | `ReportResponse` | `id / created_at / contract_type_label / risk_summary / clauses[]` (top-level) |

`parties` 는 `ReportResponse` 의 필드 *아님* — `PendingOptIn` 의 별개 메모리 필드 (Q1, PII leak 회피). `restore_for_live(report, parties_mapping)` walker 가 호출 시점에 주입 (spec-5 §4.2 + spec-9 §7.4).

**Status**:

| 시나리오 | status | code |
|---|---|---|
| 정상 | 200 | — |
| unknown report_id | 404 | `not_found` |

구현:

```python
@router.get("/reports/{report_id}")
async def get_report(report_id: str, session: AsyncSession = Depends(get_session)) -> ReportResponse:
    row = await session.get(Report, report_id)
    if row is None:
        raise problem(404, code="not_found", title="알 수 없는 리포트")
    return ReportResponse.model_validate_json(row.report_json)
```

### 7.2 GET /api/v1/samples

**Response**:

```python
class SampleSummary(BaseModel):
    id: str                          # samples.id (UUID4 hex)
    title: str                       # "표준 근로계약서 — 외식업 정규직"
    industry: str                    # "외식업"
    description: str                 # 한 줄 요약, 카드 미리보기
    prebaked_report_id: str          # → GET /reports/{prebaked_report_id} 호출

class SamplesListResponse(BaseModel):
    samples: list[SampleSummary]
```

**Status**: 항상 200 (목록이 비면 빈 array).

선행 보정 trigger: spec-3 의 `samples` 테이블에 `description: TEXT NOT NULL` 컬럼 추가.

---

## 8. GET /api/v1/config — 클라 런타임 한도 동기화

### 8.1 Response

```python
class ConfigResponse(BaseModel):
    max_upload_mb: int                       # 30
    max_pages: int                           # 100
    supported_extensions: list[str]          # [".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".heic", ".hwp", ".hwpx"]
    supported_mime_types: list[str]          # ["application/pdf", "image/jpeg", "image/png", "image/tiff", "image/heic", ...]
```

- 동시성 한도 (per-IP / global / Upstage cap) 는 미노출
- IP cap 자체 제거됨 (spec-4 D-6)

### 8.2 Status

| 시나리오 | status |
|---|---|
| 정상 | 200 |

(에러 분기 0 — 정적 응답.)

### 8.3 캐싱 헤더

- FastAPI 기본 (헤더 미지정) — 매 요청 fetch. 해커톤 timeframe 단순화
- 향후 `Cache-Control: public, max-age=3600` 도입 여지 있음 (스펙 변경 시 클라 stale 가능성 trade-off)

---

## 9. ProblemDetails + error_code namespace (D-3)

### 9.1 모델

`backend/src/app/api/problem.py`:

```python
class ProblemDetails(BaseModel):
    type: str = "about:blank"                 # RFC 7807 — placeholder
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    # 확장 필드 (RFC 7807 §3.2 허용)
    code: str                                  # snake_case namespace
    stage: JobStage | None = None
    item_id: str | None = None
```

Content-Type: `application/problem+json`.

### 9.2 `problem()` helper

```python
class ProblemException(HTTPException):
    def __init__(self, status: int, *, code: str, title: str,
                 detail: str | None = None, stage: JobStage | None = None,
                 item_id: str | None = None) -> None:
        super().__init__(status_code=status)
        self.problem = ProblemDetails(
            title=title, status=status, detail=detail,
            code=code, stage=stage, item_id=item_id,
        )

def problem(status: int, *, code: str, title: str, **kw) -> ProblemException:
    return ProblemException(status, code=code, title=title, **kw)
```

### 9.3 전역 exception handler

`backend/src/app/api/exceptions.py`:

```python
def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemException)
    async def _problem(request: Request, exc: ProblemException) -> JSONResponse:
        body = exc.problem.model_copy(update={"instance": str(request.url.path)})
        return JSONResponse(
            status_code=exc.status_code,
            content=body.model_dump(exclude_none=True),
            media_type="application/problem+json",
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        body = ProblemDetails(
            status=422, code="validation_error",
            title="요청이 올바르지 않습니다",
            detail=str(exc.errors()[0]) if exc.errors() else None,
            instance=str(request.url.path),
        )
        return JSONResponse(422, body.model_dump(exclude_none=True),
                            media_type="application/problem+json")

    @app.exception_handler(UpstageError)                          # spec-7
    async def _upstage(request: Request, exc: UpstageError) -> JSONResponse:
        body = ProblemDetails(
            status=502, code=exc.error_code,                      # "upstage_5xx" 등
            title="Upstage API 호출 실패",
            detail=exc.message,
            instance=str(request.url.path),
        )
        return JSONResponse(502, body.model_dump(exclude_none=True),
                            media_type="application/problem+json")

    @app.exception_handler(Exception)
    async def _internal(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled", extra={"path": request.url.path})
        body = ProblemDetails(
            status=500, code="internal_error",
            title="내부 오류",
            instance=str(request.url.path),
        )
        return JSONResponse(500, body.model_dump(exclude_none=True),
                            media_type="application/problem+json")
```

### 9.4 error_code namespace

**정의 위치**: `backend/src/app/api/error_codes.py` 의 `class ErrorCode(StrEnum)` — ProblemDetails.code 와 SSE ErrorEvent.code 가 동일 enum 참조. 본 표가 단일 진실 공급원, drift 발생 시 본 spec 갱신 trigger.

| code | HTTP status | 사용처 |
|---|---|---|
| `validation_error` | 422 | Pydantic ValidationError, consent_acknowledged 누락 |
| `unsupported_format` | 422 | 확장자 UNKNOWN (`_detect_source_kind` UNKNOWN, spec-8 D-4) |
| `unsupported_media_type` | 415 | magic byte mismatch |
| `payload_too_large` | 413 | size > MAX_UPLOAD_MB |
| `forbidden_origin` | 403 | POST 의 Origin/Referer 검증 실패 |
| `not_found` | 404 | unknown id |
| `conflict` | 409 | cancel 의 이미 terminal |
| `gone` | 410 | opt_in=false / timeout / failed / cancelled GET /result, opt_in=true + store None |
| `too_early` | 425 | GET /result + queued/running |
| `analysis_no_clauses` | 422 | spec-9 `NoClausesError` — IE/dim 매핑 통과 카드 0개 (분석 fail). user-facing detail = "분석 가능한 조항을 찾지 못했습니다" |
| `upstage_5xx` / `upstage_parse_failed` / `parse_timeout` / `extract_schema_mismatch` / `classify_failed` / `chat_failed` / `embed_failed` | 502 | spec-7 의 코드 그대로 (`rerank_failed` 는 spec-9 §4 Reranker 미도입 결정으로 미사용 — namespace 보존만) |
| `internal_error` | 500 | unhandled |

SSE `ErrorEvent.code` 도 동일 namespace 사용.

### 9.5 Validation error 응답 예

```json
{
  "type": "about:blank",
  "title": "요청이 올바르지 않습니다",
  "status": 422,
  "detail": "consent_acknowledged is required",
  "instance": "/api/v1/jobs",
  "code": "validation_error"
}
```

### 9.6 410 Gone 응답 예 (failed)

```json
{
  "type": "about:blank",
  "title": "분석 결과가 없습니다",
  "status": 410,
  "detail": "stage=parsing 에서 실패: upstage_5xx",
  "instance": "/api/v1/jobs/abc123/result",
  "code": "gone",
  "stage": "parsing"
}
```

---

## 10. CORS / Origin·Referer / OpenAPI 컨벤션 (D-5 본체)

### 10.1 CORS

```python
# backend/src/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,        # exact list, "*" 금지
    allow_credentials=False,                    # 익명 — 쿠키 0
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Last-Event-ID"],
    expose_headers=[],
    max_age=600,                                # preflight 캐싱 10분
)
```

`settings.cors_origins` 예: `["https://contract-magnifier.vercel.app", "http://localhost:5173"]`. PR preview 도메인은 명시적으로 추가.

### 10.2 Origin / Referer 검증 (POST 3종)

```python
async def verify_origin(request: Request) -> None:
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin is None or not any(origin.startswith(o) for o in settings.cors_origins):
        raise problem(403, code="forbidden_origin", title="잘못된 Origin")

# 적용:
@router.post("/jobs", dependencies=[Depends(verify_origin)])
@router.post("/jobs/{job_id}/cancel", dependencies=[Depends(verify_origin)])
@router.post("/jobs/{job_id}/opt-in", dependencies=[Depends(verify_origin)])
```

- GET 은 CORS preflight 로 충분 → verify_origin 미적용
- `verify_origin` 은 CORS 와 별개 layer (CORS 가 preflight 차단 못 한 시나리오 cover)

### 10.3 OpenAPI 컨벤션

**Router prefix + tag**:

```python
# backend/src/app/api/__init__.py
jobs_router = APIRouter(prefix="/jobs", tags=["jobs"])
reports_router = APIRouter(prefix="/reports", tags=["reports"])
samples_router = APIRouter(prefix="/samples", tags=["samples"])
config_router = APIRouter(prefix="/config", tags=["config"])
health_router = APIRouter(tags=["health"])

# main.py
api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(jobs_router)
api_v1.include_router(reports_router)
api_v1.include_router(samples_router)
api_v1.include_router(config_router)
app.include_router(api_v1)
app.include_router(health_router)            # /healthz prefix 밖
```

**operationId**: `<resource>_<action>` snake_case. FastAPI 기본 operationId 가 함수명을 쓰므로, 함수명을 컨벤션에 맞춰 정의 (혹은 `operation_id="..."` 명시).

| 함수 | operationId |
|---|---|
| `create_job` | `jobs_create` |
| `stream_events` | `jobs_stream_events` |
| `get_result` | `jobs_get_result` |
| `cancel_job` | `jobs_cancel` |
| `opt_in` | `jobs_opt_in` |
| `get_report` | `reports_get` |
| `list_samples` | `samples_list` |
| `get_config` | `config_get` |
| `health_check` | `health_check` |

**responses dict**:

```python
@jobs_router.post(
    "",
    response_model=CreateJobResponse,
    status_code=202,            # 기본 (200 OK 는 Tier 1 hit 시 명시적 분기)
    responses={
        200: {"model": CreateJobResponse, "description": "Tier 1 cache hit"},
        413: {"model": ProblemDetails, "description": "payload_too_large"},
        415: {"model": ProblemDetails, "description": "unsupported_media_type"},
        422: {"model": ProblemDetails, "description": "validation_error / unsupported_format"},
        502: {"model": ProblemDetails, "description": "upstage_*"},
    },
)
```

- 모든 endpoint 가 4xx/5xx 응답을 ProblemDetails 로 명시 → openapi-fetch 가 TS union type 생성
- Pydantic `Field(..., description="...")` 로 한국어 노출

**SSE endpoint**:

```python
@jobs_router.get(
    "/{job_id}/events",
    response_class=EventSourceResponse,
    responses={
        200: {"description": "SSE stream", "content": {"text/event-stream": {}}},
        404: {"model": ProblemDetails},
    },
)
```

- OpenAPI body schema 0 — `backend/sse_schema.json` 별도 export (§5.4)

### 10.4 datetime / id 컨벤션

- 모든 datetime = ISO 8601 UTC `Z` suffix (Pydantic v2 기본)
- 모든 id = UUID4 hex (32자, no hyphen). 생성 = `uuid.uuid4().hex`
- 모든 필드 snake_case (Pydantic 기본)

---

## 11. GET /healthz — Liveness

```python
@health_router.get("/healthz")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
```

- 단순 liveness. DB readiness / Upstage reachable 검사 0
- Railway healthcheck (spec-1 §7) 가 이 endpoint hit
- `/api/v1/` prefix 밖 (Railway 기본 root path 정합)

---

## 12. 의존 / 위임

### 12.1 본 spec 의 확정 사항 (후속 spec 의 전제)

- REST endpoint 9종 + SSE 1종. 모두 `/api/v1/` prefix (`/healthz` 제외)
- Resource 자원 모델: jobs (sub-resource events/cancel/opt-in/result) + reports + samples + config
- SSE event 5종 (StageEvent / ProgressEvent / DoneEvent / ErrorEvent / CancelledEvent) + Annotated Discriminated Union
- catch-up event = 5종 중 적절한 것 재사용. `_build_catchup_event(job)` 가 status / current_stage 분기 (§5.3)
- ProblemDetails (RFC 7807) + 확장 필드 `code` + `application/problem+json`
- error_code namespace (§9.4) — ProblemDetails / SSE ErrorEvent 공통
- GET /result 의 status 매트릭스 10 시나리오 (spec-8 §7.5 닫음)
- POST /cancel 의 status 매트릭스 3 시나리오 (spec-8 §4.3 닫음)
- failed / cancelled / opt_in=false / timeout 모두 GET /result → 410 gone 통일
- POST /jobs 의 multipart 필수 필드 = file + consent_acknowledged
- `GET /config` 응답 = 4 필드 (max_upload_mb / max_pages / supported_extensions / supported_mime_types)
- CORS = exact whitelist + allow_credentials=False + methods 3종 + headers 3종 + max_age 600
- POST 3종 (jobs / cancel / opt-in) = `verify_origin` dependency 추가 검증
- operationId snake_case `<resource>_<action>`
- 모든 datetime = ISO 8601 UTC Z. 모든 id = UUID4 hex 32자
- SSE schema 동기화 = `backend/sse_schema.json` git 커밋 + `json-schema-to-typescript` (frontend `pnpm gen:sse`)
- CI drift 검증 = OpenAPI + SSE schema 2종

### 12.2 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-9 (comparison-engine) | `ReportResponse` 본체 (commentary / clauses / standard_match / precedent_match / industry_stats). `parties` 는 ReportResponse 필드 *아님* (PII leak 회피) — `PendingOptIn` 의 별개 메모리 필드 |
| spec-12 (frontend-architecture) | openapi-fetch 통합, `pnpm gen:types` 빌드 step, SSE EventSource 클라이언트 (Last-Event-ID 자동 처리) |
| spec-13 (ui-interactions) | SSE 소비 / catch-up UI 복원, opt-in 모달 dismiss 4 hook, cancel button, 410/425 응답 처리 (재업로드 안내 / 진행 중 메시지) |
| spec-14 (observability) | 응답 status 분포 metric, ProblemDetails code 별 카운터 |

### 12.3 선행 spec 보정 (본 spec 가 trigger)

| spec | 변경 |
|---|---|
| spec-1 §4 | `POST /api/v1/analyze` 표기 → `POST /api/v1/jobs` (Mode B 흐름 코드 블록 + §10 보안 표) |
| spec-1 §7.bis | SSE schema 도구 = `json-schema-to-typescript` 채택 명시 (`pnpm gen:sse` 스크립트) |
| spec-1 §10 | "Origin/Referer 검증" 구현 위치 = 본 spec §10.2 `verify_origin` dependency |
| spec-3 | `samples` 테이블 → `description: TEXT NOT NULL` 컬럼 추가. `jobs` 테이블 → `current_stage_started_at: DATETIME NULL` 컬럼 추가 (queued 상태에서는 NULL, 첫 stage 진입 시 SET) |
| spec-8 §3.3 `_enter_stage` | UPDATE 문에 `current_stage_started_at = CURRENT_TIMESTAMP` 추가 + RETURNING 에 컬럼 추가 → StageEvent.started_at 채움. catch-up 시 (`_build_catchup_event`) 도 동일 컬럼 사용 |
| spec-8 §4.3 | 미해결 (cancel 404 vs 409) → 본 spec §6.2 가 404 not_found / 409 conflict 로 닫음 |
| spec-8 §7.5 | 미해결 (failed/cancelled GET /result) → 본 spec §6.1 가 410 gone 통일로 닫음 |
| spec-8 §7.1 / §7.2 | `restore_report_for_live(clean_report, clean_report.parties)` 표기 → `restore_report_for_live(clean_report, entry.parties)` 로 (parties 는 `PendingOptIn` 의 별개 필드, ReportResponse 안에 두지 않음 — PII leak 회피). `PendingOptIn` 모델에 `parties: dict[str,str]` 필드 추가 |
| spec-8 §7.3 `opt_in` 핸들러 | unknown job 사전 검증 (`jobs.get(job_id)` 후 None → 404) 을 `body.opt_in` 분기 *이전* 에 추가. opt_in=false + unknown 도 404 (silent no-op 보다 명시적). 410 응답의 `detail` 에 jobs.status + completed_at 노출 (§6.3 매트릭스 정합) |

---

## 13. 실측 체크리스트 (plan 단계 검증)

```
[ ] POST /jobs Tier 1 hit 응답이 status=200 + report inline 동봉 정상
[ ] POST /jobs Tier 2 miss 응답이 status=202 + job_id only, report=null
[ ] POST /jobs consent_acknowledged=false → 422 validation_error
[ ] POST /jobs 확장자 .txt → 422 unsupported_format
[ ] POST /jobs magic byte mismatch (PDF 라고 했는데 PNG) → 415 unsupported_media_type
[ ] POST /jobs size 31MB → 413 payload_too_large
[ ] POST /jobs Origin 헤더 invalid → 403 forbidden_origin
[ ] GET /jobs/{id}/events unknown id → EventSourceResponse 진입 전 404 not_found (HTTP ProblemDetails)
[ ] GET /jobs/{id}/events TOCTOU race (handler 진입 후 jobs 지워진 mock) → 200 SSE + ErrorEvent(code="not_found") + close
[ ] GET /jobs/{id}/events terminal job → catch-up event 1개 + 즉시 close
[ ] GET /jobs/{id}/result 의 10 시나리오 매트릭스 모두 검증 (Tier 1 hit / Tier 2 + 미결정 / Tier 2 + true / Tier 2 + false / timeout / startup B / failed / cancelled / queued / running / unknown)
[ ] failed GET /result 응답의 detail 에 last error_code 포함
[ ] POST /cancel unknown → 404 not_found
[ ] POST /cancel 이미 done → 409 conflict
[ ] POST /cancel queued/running → 202
[ ] POST /opt-in unknown → 404 not_found
[ ] POST /opt-in true + store None → 410 gone
[ ] POST /opt-in false 두 번 → 둘 다 200 (idempotent)
[ ] GET /reports/{id} unknown → 404
[ ] GET /samples 빈 array 정상
[ ] GET /config 응답 4 필드 정상 + 동시성 한도 미노출
[ ] GET /healthz 200 + {status:"ok"}
[ ] ProblemDetails Content-Type = application/problem+json
[ ] ProblemDetails 응답에 instance 필드 = request.url.path
[ ] SSE event 5종 직렬화 후 클라가 type 으로 union 분기 정상 (json-schema-to-typescript 생성 TS)
[ ] SSE event name 헤더 = data.type 와 일치 (event: stage \n data: {"type":"stage",...})
[ ] SSE event id 헤더 = data.seq → 브라우저 자동 Last-Event-ID 복원
[ ] backend/sse_schema.json export 가 CI drift 검증 통과
[ ] frontend pnpm gen:sse 가 events.ts 생성 후 tsc --noEmit 통과
[ ] CORS preflight (OPTIONS) 가 Vercel origin allow, 외부 origin 403
[ ] CORS allow_credentials=False — 브라우저가 쿠키 전송 안 함
[ ] verify_origin dependency 가 POST 3종에 적용 (직접 fetch 시 403)
[ ] OpenAPI operationId 가 snake_case <resource>_<action> 형태로 export
[ ] OpenAPI responses dict 가 4xx/5xx ProblemDetails 모델 노출 (Swagger UI 확인)
[ ] /healthz 가 /api/v1/ prefix 밖에서 응답
[ ] datetime ISO 8601 UTC Z suffix
[ ] id UUID4 hex 32자 (no hyphen)
```

---

## 14. 미주 (plan / 후속 spec 에서 채울 빈칸)

- `ReportResponse` 본체 schema 는 spec-9 가 정의. 본 spec 은 top-level 모델 존재만 강제. `parties` 는 ReportResponse 의 필드 *아님* — `PendingOptIn` 별개 메모리 필드 (PII leak 회피, Q1).
- `UpstageError` 의 `error_code` enum 표는 spec-7 §5 와 정합 유지 (drift 시 본 spec §9.4 표 갱신).
- POST /jobs 의 Content-Length 사전 검증 / multipart streaming 차단 위치 = spec-8 §4.2 의 `_stream_and_hash` 직전. 본 spec 은 응답 status 만 규정.
- `verify_origin` 의 `startswith` 매칭은 *prefix 매칭* 의도. host 정확 매칭 아님. 데모앱 timeframe 이라 prefix 우회 공격 시나리오 미대비. 운영 단계 진입 시 `urlsplit().netloc` 기반 정확 매칭으로 보강.
- `application/problem+json` 의 Swagger UI 표시는 FastAPI 기본이 `application/json` 이라 약간 부정확. 시연 영향 없음, plan 단계 manual 검증.
- 425 Too Early 는 RFC 8470 표준 의미 (0-RTT TLS replay 보호) 와 다름. Cloudflare 등 "결과 아직 미준비" 의미로 misuse 가 일반적. 본 spec GET /result 진행 중 응답으로 425 채택. 클라는 SSE done event 받은 후에만 호출하므로 실제 발생 빈도 0 가까움.
- POST /opt-in 의 Content-Type = `application/json` 강제. 클라 beforeunload 흐름은 `fetch(..., {keepalive: true})` 사용 → sendBeacon 의 Content-Type 제약 (text/plain Blob) 회피. 정확 클라 구현은 spec-13.

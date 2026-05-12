# spec-14 — observability

해커톤 데모용 *최소* observability. 풀스택 모니터링 (Prometheus / Sentry / OpenTelemetry) 미도입, 시연 안전성 직결인 3축 (구조화 로그 / Upstage 비용·통계 영속 / 운영자 라이브 대시보드) 만 다룬다.

의존: spec-1 (system-architecture), spec-7 (upstage-integration), spec-8 (pipeline-orchestration). spec-3 (data-model), spec-11 (design-system) 도 본 spec 가 트리거하는 보정으로 영향.

## 1. Decision log

| ID | 주제 | 결정 |
|---|---|---|
| D-1 | 로깅 모델 | **structlog** 단일 라이브러리. stdlib `logging` 과 통합 (uvicorn / SQLAlchemy 로그도 같은 JSON 포맷). 필수 필드 7개 — `timestamp` / `level` / `logger` / `event` / `job_id` / `stage` / `mode` 등 §3 매핑 표 참고. `request_id` 미도입 (`job_id` 가 요청 1:1 대응) |
| D-2 | Upstage 비용·통계 영속 | `cost_events` 테이블 (spec-3 §3 에 6번째 테이블 추가, 본 spec 가 트리거). 매 Upstage 호출 후 client wrapper 가 *fire-and-forget* INSERT (실패해도 본 분석 흐름 영향 없음). 컬럼: `id` / `created_at` / `api` / `model` / `stage` / `mode` / `latency_ms` / `tokens_in` (NULL 허용) / `tokens_out` (NULL 허용) / `cost_usd` / `success` / `job_id` (NULL 허용, FK 없음). 목적은 *제품 추적* (시연/개발 며칠간 단위경제 누적) — 운영 임계 알람 미도입. retention 30일 안에서 전체 누적 |
| D-3 | 운영자 대시보드 | (a) JSON endpoint `GET /api/v1/admin/health-snapshot` / (b) React SPA 라우트 `/admin` (메인 SPA 통합, 컴포넌트 구조 / state mgmt / fetching 패턴은 spec-12 + spec-13 위임) / (c) `X-Admin-Token` 헤더 일치 검사, 미일치 401 / (d) 토큰 UX = 첫 진입 폼 → `sessionStorage` 저장 / (e) polling 주기 5초 / (f) 디자인은 spec-11 토큰 그대로 / (g) 카드 3개 = 실행 중 작업 / 총 누적 비용 / 분석 1건당 평균 비용 / (h) 시각 강조 룰 2개 (running_jobs ≥ 3 amber / recent_errors created_at ≤ 5분 red). 임계 magic number 미도입, SSE force-disconnect 카드 미도입 (stdout log 만) |

## 2. Scope

### 2.1 포함

- 백엔드 structlog 통합 + JSON 포맷 + 필드 표준
- `cost_events` 테이블 영속 + INSERT 패턴 (Upstage client wrapper 안에서 fire-and-forget)
- `GET /api/v1/admin/health-snapshot` JSON endpoint
- React `/admin` SPA 라우트 + 토큰 게이트 + polling + 시각 강조
- `X-Admin-Token` 인증 미들웨어
- 환경변수 2개 추가 (spec-1 §8 트리거)
- 일일 비용 임계 stdout WARN

### 2.2 제외 (해커톤 timeframe 대비 명시 폐기)

- Sentry / Datadog / Honeybadger 등 외부 에러 추적 SaaS
- Prometheus / OpenTelemetry / metrics export
- Grafana / Datadog dashboard
- 자동 알림 (Slack / 이메일 / SMS) — 운영자가 `/admin` 페이지 직접 봄
- 시계열 차트 (recharts / chart.js) — raw 표 + 색깔 강조만
- p95 / p99 latency — `AVG` / `MAX` 만, percentile 은 native SQLite 미지원 → 미도입
- 시크릿 rotation 자동화 — 절차 1줄도 본 spec 에서 제외 (운영 매뉴얼)
- `request_id` middleware (`job_id` 가 모든 요청에 1:1, 중복)
- 로그 파일 회전 (Railway stdout 수집이라 무관)

## 3. 로깅 모델 (D-1)

### 3.1 라이브러리

`structlog` 단일. stdlib `logging` 과 통합 (`structlog.stdlib.LoggerFactory` + `ProcessorFormatter`) — uvicorn / SQLAlchemy / Alembic 등 stdlib 의존 라이브러리의 로그도 같은 JSON 한 줄 포맷으로 통일된다.

### 3.2 필드 매핑

| 필드 | 타입 | 출처 | 포함 범위 |
|---|---|---|---|
| `timestamp` | ISO8601 UTC | structlog `TimeStamper` processor | 모든 로그 |
| `level` | string | structlog `add_log_level` | 모든 로그 |
| `logger` | string | structlog `add_logger_name` | 모든 로그 |
| `event` | string | 호출 site 의 첫 인자 (`log.info("parse.start")`) | 모든 로그 |
| `job_id` | string (uuid) | `run_pipeline` 진입 시 `log = log.bind(job_id=..., mode=...)` | job 관련 로그만 |
| `stage` | string | helper 내부 bind (`parse` / `extract` / `classify` / `match` / `synth` / `prebake` / `pipeline` / `sweeper`) | stage 로그만 |
| `mode` | string (`A` / `B`) | `run_pipeline` 진입 시 bind | job 관련 로그만 |
| `cache_tier` | int (`1` / `2`) 또는 NULL | POST /analyses 핸들러 / GET /result 핸들러 | 캐시 분기 로그만 |
| `duration_ms` | int | stage helper 가 `time.perf_counter()` 로 측정 | stage 완료 로그 |
| `upstage_api` / `upstage_latency_ms` / `upstage_status` / `upstage_cost_usd` / `upstage_tokens_in` / `upstage_tokens_out` | mixed | Upstage client wrapper 가 호출 후 bind 후 단발 로그 | Upstage 호출 로그 |

### 3.3 호출 패턴

```python
import structlog
log = structlog.get_logger(__name__)

async def run_pipeline(job_id: str, mode: str, ...) -> None:
    bound = log.bind(job_id=job_id, mode=mode)
    bound.info("pipeline.start")
    try:
        report = await _stage(bound, "parse", _parse_step, ...)
        ...
        bound.info("pipeline.done")
    except Exception:
        bound.exception("pipeline.failed")
        raise

async def _stage(log, stage: str, fn, *args):
    stage_log = log.bind(stage=stage)
    t0 = time.perf_counter()
    stage_log.info(f"{stage}.start")
    try:
        result = await fn(*args)
    except Exception:
        stage_log.exception(f"{stage}.failed",
                            duration_ms=int((time.perf_counter() - t0) * 1000))
        raise
    stage_log.info(f"{stage}.done",
                   duration_ms=int((time.perf_counter() - t0) * 1000))
    return result
```

### 3.4 Upstage client wrapper 의 로그 + cost_events INSERT

D-2 의 `cost_events` INSERT 와 D-1 의 단발 로그가 같은 try/finally 블록에서 한 번에 처리된다. 둘 다 *fire-and-forget* 으로 본 흐름의 latency 에 영향을 주지 않는다.

```python
async def _upstage_call(api: str, stage: str, mode: str, job_id: str | None,
                        request_fn) -> dict:
    t0 = time.perf_counter()
    success = False
    usage_in, usage_out, cost = None, None, 0.0
    try:
        resp = await request_fn()
        success = True
        usage_in, usage_out = _extract_usage(api, resp)
        cost = _price(api, resp)
        return resp
    finally:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        log.info("upstage.call",
                 upstage_api=api, upstage_latency_ms=latency_ms,
                 upstage_status="ok" if success else "fail",
                 upstage_cost_usd=cost,
                 upstage_tokens_in=usage_in, upstage_tokens_out=usage_out,
                 stage=stage, mode=mode, job_id=job_id)
        # fire-and-forget — 실패 시 본 흐름 영향 없음
        asyncio.create_task(_insert_cost_event(api, stage, mode, job_id,
                                                latency_ms, usage_in, usage_out,
                                                cost, success))
```

## 4. Upstage 비용·통계 영속 (D-2)

### 4.1 `cost_events` 테이블

```sql
CREATE TABLE cost_events (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    api          TEXT NOT NULL,                    -- 'document-parse' / 'information-extract' / ...
    model        TEXT NOT NULL,                    -- 'solar-pro-3' / 'embedding-passage' / ...
    stage        TEXT NOT NULL,                    -- 'parse' / 'extract' / 'classify' / 'match' / 'synth' / 'prebake'
    mode         TEXT NOT NULL,                    -- 'A' / 'B'
    latency_ms   INTEGER NOT NULL,
    tokens_in    INTEGER,                          -- usage.prompt_tokens, Parse/Extract/Classify 는 NULL
    tokens_out   INTEGER,                          -- usage.completion_tokens, Solar Chat 만 NOT NULL
    cost_usd     REAL NOT NULL,
    success      BOOLEAN NOT NULL,
    job_id       TEXT                              -- jobs.id 참조 (FK 없음, jobs 삭제돼도 통계 유지)
);

CREATE INDEX idx_cost_events_created_api ON cost_events(created_at, api);
CREATE INDEX idx_cost_events_created_stage ON cost_events(created_at, stage);
```

### 4.2 SQLModel

```python
class CostEvent(SQLModel, table=True):
    __tablename__ = "cost_events"
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    api: str
    model: str
    stage: str
    mode: str
    latency_ms: int
    tokens_in: int | None = None
    tokens_out: int | None = None
    cost_usd: float
    success: bool
    job_id: str | None = None
```

### 4.3 retention

spec-3 §5 의 retention 룰에 1건 추가 (본 spec 가 트리거): `cost_events` 는 30일 후 삭제. SQLite `DELETE FROM cost_events WHERE created_at < date('now','-30 days')` — daily sweeper 와 합쳐 1쿼리.

### 4.4 집계 SQL (admin endpoint 에서 사용)

WHERE 절 없음 — 본 spec 의 목적은 *제품 추적* (시연/개발 며칠간 단위경제 누적) 이라 24h / 일자별 윈도우 미도입. retention 30일 안에서 전체 row 가 집계 대상.

```sql
SELECT
    api, stage,
    COUNT(*)                                              AS calls,
    AVG(latency_ms)                                       AS avg_latency_ms,
    MAX(latency_ms)                                       AS max_latency_ms,
    AVG(tokens_in)  FILTER (WHERE tokens_in IS NOT NULL)  AS avg_tokens_in,
    AVG(tokens_out) FILTER (WHERE tokens_out IS NOT NULL) AS avg_tokens_out,
    AVG(cost_usd)                                         AS avg_cost_usd,
    SUM(cost_usd)                                         AS total_cost_usd
FROM cost_events
GROUP BY api, stage
ORDER BY total_cost_usd DESC;
```

분석 1건당 평균 비용 (단위경제 KPI):

```sql
SELECT
    SUM(cost_usd)                              AS total_cost_usd,
    (SELECT COUNT(*) FROM jobs WHERE status='done')  AS done_jobs,
    SUM(cost_usd) * 1.0
        / NULLIF((SELECT COUNT(*) FROM jobs WHERE status='done'), 0)
                                                AS cost_per_analysis_usd
FROM cost_events;
```

`FILTER` 절은 SQLite 3.30+ 지원 — spec-1 의 SQLite 버전 (3.45+) 안에서 정상 동작. `NULLIF` 는 done_jobs=0 일 때 div-by-zero 방지.

## 5. 운영자 대시보드 (D-3)

### 5.1 JSON endpoint

`GET /api/v1/admin/health-snapshot` — 인증 통과 시 단일 JSON 응답.

```json
{
  "uptime_sec": 170600,
  "running_jobs": 2,
  "total_cost_usd": 1.476,
  "done_jobs": 26,
  "cost_per_analysis_usd": 0.0568,
  "recent_errors": [
    {
      "created_at": "2026-05-13T14:06:14Z",
      "error_type": "UpstageRateLimitError",
      "job_id": "7c41ab92...",
      "mode": "B",
      "stage": "parse"
    }
  ],
  "per_api_stats": [
    {
      "api": "solar-pro-3",
      "stage": "synth",
      "calls": 47,
      "avg_latency_ms": 2840,
      "max_latency_ms": 4120,
      "avg_tokens_in": 1850,
      "avg_tokens_out": 420,
      "avg_cost_usd": 0.0023,
      "total_cost_usd": 0.108
    }
  ]
}
```

### 5.2 인증

```python
def require_admin_token(
    x_admin_token: Annotated[str | None, Header()] = None,
    settings: Annotated[Settings, Depends(get_settings)] = ...,
) -> None:
    if not x_admin_token or x_admin_token != settings.ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="invalid admin token")
```

`/api/v1/admin/*` 모든 라우트가 `Depends(require_admin_token)`. 본 spec 의 라우트 범위 = `/admin/health-snapshot` 1개.

### 5.3 React 라우트

`/admin` SPA 라우트. 다음을 *contract* 로만 명세 (실제 구현 패턴은 spec-12 / spec-13 위임):

| 항목 | contract |
|---|---|
| 라우트 | `/admin` (메인 SPA 통합, 별도 entry 아님) |
| 토큰 입력 화면 | 첫 진입 시 또는 `sessionStorage.admin_token` 없을 때 표시. 비밀번호 input + 접속 버튼 + 안내 텍스트. 401 응답 시 입력 화면 재표시 |
| 토큰 저장 | `sessionStorage.setItem("admin_token", ...)` — 탭 닫으면 폐기 |
| Polling | 5초 간격 `fetch("/api/v1/admin/health-snapshot", { headers: { "X-Admin-Token": token } })`. 401 → 토큰 폐기 후 입력 화면. 5xx → 마지막 성공 응답 유지 + 헤더에 stale indicator. 네트워크 에러 동일 |
| 표시 필드 | (i) 헤더 — LIVE pulse + uptime + 마지막 갱신 + 토큰 재설정 버튼 / (ii) 카드 3개 — running_jobs / total_cost_usd / cost_per_analysis_usd (단위경제 KPI) / (iii) Upstage 비용 분포 donut chart + 범례 (api 별 cost share, SVG 직접 구현, lib 0) / (iv) per_api_stats 표 (행별 inline CSS bar 로 누적 cost 비교) / (v) recent_errors 사이드 (스크롤) |
| 시각 강조 룰 | (a) `running_jobs >= 3` 시 카드 amber — 큐 적체 알람 / (b) `recent_errors[].created_at` 이 now 대비 5분 이내면 행 red 배경. spec-11 의 risk-bg-* + risk-* 토큰 그대로. cost / latency 임계 magic 룰 미도입 (제품 추적 목적, *알람* 이 아니라 *데이터 가시화*) |
| 토큰 재설정 | 헤더 우상단 버튼 → `sessionStorage.removeItem("admin_token")` → 입력 화면 |

목업 (mockup, gitignore): `_mockup-spec-14-admin-dashboard.html` — 본 contract 의 시각적 baseline.

### 5.4 backend → frontend boundary

이 spec 은 *backend endpoint + frontend contract* 까지만 정의한다. 컴포넌트 분해 / state mgmt 라이브러리 / data fetching 라이브러리 / SPA 라우터 / 토큰 입력 form validation 패턴 / 401 동작 등은 spec-12 와 spec-13 의 결정에 따른다. 본 spec 의 라우트 1개 (`/admin`) 는 spec-12 가 채택할 라우팅 라이브러리의 자연스러운 API 로 등록되면 충분하다.

## 6. 보안 / privacy

- `ADMIN_TOKEN` = 무작위 32 char (운영 시 1회 생성, `.env` 보관, Railway 환경변수 등록).
- raw exception 메시지를 DB 영속하지 않는다. 시연 컨텍스트의 PII 노출 경로가 사실상 닫혀 있지만 *기본 위생* 으로 `_record_job_error(job_id, exc)` helper 1개로 통일한다. helper 안에서 `error_type = type(exc).__name__` 만 jobs 컬럼에 기록하고, raw traceback 은 `log.exception()` 으로 stdout 에만 남긴다 (Railway 7일 retention 안에서 grep). admin endpoint 의 `recent_errors[].error_type` 만 외부 노출 — 사용자 raw 텍스트가 echo 될 경로 없음.
- `cost_events.job_id` 는 jobs 와 같은 retention (24h done / 7d opt_in) 의 영향을 받지 않는다 — 30일 별도 retention. 30일 안에 jobs 가 먼저 삭제될 수 있으나 cost_events 의 단순 통계용도라 FK 무관.
- `/api/v1/admin/*` 는 시연 며칠간 외부 IP 에 노출되지만 `X-Admin-Token` 으로 닫힌다.

## 7. 환경변수 (spec-1 §8 보정 trigger)

| 변수 | 기본 | 비고 |
|---|---|---|
| `ADMIN_TOKEN` | 미설정 시 본 endpoint 비활성 (401 반환) | 32 char 무작위, Railway 환경변수로만 |
| `LOG_LEVEL` | `INFO` (기존) | 본 spec 가 변경 없음 |

## 8. 실패 모드

| 시나리오 | 처리 |
|---|---|
| `cost_events` INSERT 실패 (DB lock 등) | fire-and-forget 의 task 내부에서 `log.warning("cost_events.insert.failed", ...)` 만 남기고 본 흐름 무영향 |
| admin endpoint 호출 중 DB lock | 마지막 성공 응답 유지 + 클라이언트가 stale indicator 표시. retry 는 다음 polling tick (5초 후) |
| `/admin` 페이지에서 401 응답 (토큰 만료 / 잘못) | `sessionStorage` 폐기 + 입력 화면 재표시 |
| structlog 가 어떤 이유로 stdout 가 닫힌 환경에서 import 실패 | 프로세스 startup 시점에 즉시 발견 (uvicorn 가 stdout 사용). Railway 환경에서 발생 가능성 0 |
| Upstage usage 응답이 비표준 (`prompt_tokens` 없음) | `_extract_usage` 가 None 반환, `tokens_in/out` NULL 로 INSERT. avg 집계 시 `FILTER (WHERE ... IS NOT NULL)` 로 안전 |
| `cost_events` row 폭증 | 30일 retention + Embed/Rerank batch 호출이라 시연 며칠간 수천 row, SQLite 무리 없음. 향후 batch INSERT 또는 `VACUUM` 은 spec 외 |

## 9. 테스트 (spec-16 위임 항목)

- structlog 출력이 JSON 1줄, 필수 필드 7개 포함 — unit 1건
- Upstage client wrapper 의 fire-and-forget INSERT — `cost_events` row 1개 생성 / 실패 시 본 흐름 ok — async 통합 1건
- `/api/v1/admin/health-snapshot` — 인증 401 / 정상 200 / DB 빈 상태에서 빈 배열 응답 — 통합 3건
- `/admin` 페이지 polling 동작 — spec-13 (ui-interactions) 의 e2e 묶음으로 위임

## 10. 위임 / 연계

| 외부 spec | 위임 항목 |
|---|---|
| spec-3 (data-model) | `cost_events` 테이블 + SQLModel + `idx_cost_events_*` 인덱스 (본 spec 가 트리거) |
| spec-7 (upstage-integration) | client wrapper 의 `_extract_usage` / `_price` 함수 (api 별 가격표 + usage 추출). 본 spec 의 §3.4 try/finally 패턴이 spec-7 의 client wrapper 안에서 호출됨 |
| spec-8 (pipeline-orchestration) | TaskManager.size 노출 메서드 (read-only). SSE force-disconnect 는 stdout `log.warning("sse.force_disconnect", ...)` 로만 — admin 화면 미노출 |
| spec-11 (design-system) | risk-* / risk-bg-* 토큰의 admin 카드 활용 — 사용처 표에 1줄 추가 권장 (선택) |
| spec-12 (frontend-architecture) | `/admin` 라우트 등록, sessionStorage 기반 token 보호 패턴, fetch wrapper 의 admin 헤더 주입, 401 → 입력 화면 흐름 |
| spec-13 (ui-interactions) | 5초 polling (useEffect + interval + AbortController), 시각 강조 룰 (a)~(d), 토큰 입력 form validation |
| spec-16 (dev-and-test-strategy) | §9 의 테스트 항목 |
| **CoT (Chain-of-Thought) 표시** | **본 spec scope 밖**. 운영자 데이터(observability) 와 고객 데이터(분석 결과)의 책임 분리. spec-9 (comparison-engine) 가 reasoning trace 추출 / 저장, spec-3 가 schema (reports JSON 필드 또는 별도 `reasoning_steps` 테이블), spec-13 가 펼침 UX. 본 spec 에서 결정하지 않는다 |

## 11. 선행 spec 보정 trigger (본 spec 가 trigger, plan 단계 진입 시 적용)

- **spec-1 §8 환경변수 표**: `ADMIN_TOKEN` 1건 추가
- **spec-1 §3 S-3**: 폰트 결정 줄에 *변경 없음* (spec-11 에서 이미 Pretendard 단일로 갱신됨)
- **spec-3 §3**: `cost_events` 6번째 테이블 + SQLModel + `idx_cost_events_created_api` / `idx_cost_events_created_stage` 인덱스 추가. ER 다이어그램에도 cost_events 노드 추가 (FK 없음, 독립)
- **spec-3 §5 retention 룰**: `cost_events` 30일 cleanup 1건 추가
- **spec-5 §X (PII)**: exception 메시지에 사용자 raw 텍스트 echo 금지 룰 1줄 — 본 spec §6 의 admin 노출 우려가 trigger
- **spec-7 §3 cost log 위치 표**: 호출 시점에 stage / mode / job_id 주입 받는 시그니처로 갱신. `_extract_usage` / `_price` 함수 정의 위치는 spec-7
- **spec-8 §X (TaskManager 메서드)**: TaskManager.size read-only 메서드 노출 추가. SsePublisher 의 force-disconnect 는 stdout `log.warning("sse.force_disconnect", ...)` 1줄만, admin endpoint 노출용 카운터 미도입
- **spec-11 §사용처 표**: risk-* / risk-bg-* 토큰의 admin 활용 1줄 추가 (선택)

## 12. 향후 확장 (해커톤 후)

- Sentry 도입 — `recent_errors` 가 부족해질 때 (시연 외 24/7 운영 시작 시점)
- Prometheus exporter — `cost_events` 의 daily SUM 을 `/metrics` 로 노출
- `/admin/jobs` 라우트 — 개별 job 추적 (timeline 뷰)
- `/admin/cost` 라우트 — 일자별 차트 (recharts), monthly burndown
- p95 / p99 latency — Python 측 percentile 계산 또는 PostgreSQL 이주 후
- 자동 알림 — Slack webhook on threshold exceed
- 시크릿 rotation 절차 운영 문서 (`docs/runbook/admin-token-rotation.md`)

## 13. 확정 사항 (후속 spec 의 전제)

- 본 spec 의 목적은 *제품 추적* (시연/개발 며칠간 단위경제 누적) — 운영 알람 / 임계 magic number 미도입
- structlog 단일 라이브러리, 필수 필드 7개 (§3.2)
- `cost_events` 테이블 1개 (spec-3 가 6번째 테이블로 추가), 30일 retention
- Upstage client wrapper 의 fire-and-forget INSERT 패턴 (§3.4)
- `GET /api/v1/admin/health-snapshot` 1개, 응답 schema 는 §5.1, WHERE 절 없는 전체 누적 집계
- React `/admin` 라우트 1개, `X-Admin-Token` + `sessionStorage`, 5초 polling
- 카드 3개 = running_jobs / total_cost_usd / cost_per_analysis_usd (단위경제 KPI = total_cost_usd / done_jobs)
- Upstage 비용 분포 donut chart (api 별 cost share, SVG 직접 구현, 차트 lib 미도입) + 행별 inline CSS bar
- 시각 강조 룰 2개 (running_jobs ≥ 3 / recent_errors ≤ 5분) — spec-11 risk-* 토큰
- Sentry / Prometheus / OpenTelemetry / 자동 알림 / p95 / 시계열 차트 / 시크릿 rotation 자동화 / 임계 색 룰 / SSE force-disconnect 카드 모두 미도입
- CoT 표시는 spec-9 / spec-13 의 책임, 본 spec 미관여

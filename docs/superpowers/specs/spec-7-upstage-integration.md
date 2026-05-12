# Spec 7 — Upstage Integration

계약돋보기 backend 의 Upstage API 통합 layer 의 단일 진실 공급원. spec-1 S-4.5 (hybrid: `openai` SDK + httpx + Pydantic) 결정의 코드 구조·정책을 닫는다.

본 spec 가 닫는 범위:
- Upstage 호출 코드의 모듈 구조 (`backend/src/app/upstage/`)
- 파일 입력 API 의 함수 시그니처 (`file_path: Path` 전달, retry 안전)
- per-API retry / timeout / backoff 정책 (`tenacity` + `RetryConfig` dataclass)
- per-API 동시 호출 cap 의 메커니즘과 수치 (Tier 0 기준 module-level `asyncio.Semaphore`)
- Embedding 호출 패턴 (retrieving 진입 시 batch=100 1회 호출 + vector dict lookup)
- Upstage 응답 → user-facing `error_code` 매핑
- **모든 stage fail-fast 정책** (partial 결과 미노출, threshold 미도입)
- libreoffice subprocess 호출 패턴 + timeout + warmup + HwpSource 휴리스틱 수치
- post-conversion page_count 검증 방법

위임 (본 spec 가 닫지 않음):
- `cache_entries` 조회 / Tier 1·2 분기 → spec-4
- `jobs` row 의 state machine, `run_pipeline` 함수 구현, asyncio.create_task / TaskManager, cancel UX, SSE event 발송 → spec-8
- 조항별 retrieving 의 RAG 알고리즘 (BM25 + Dense + RRF + Reranker, query rewriting), Reranker 채택 여부 (plan 실측 결과로 RRF 만 채택 가능), 비교 프롬프트 설계 → spec-9
- REST endpoint / SSE event Pydantic 모델 / RFC 7807 ProblemDetails 표현 / error_code → HTTP status 매핑 → spec-10
- 표준조항 / 판례 / 통계 fixture, 한국 표준 근로계약서 5종 자료, libreoffice warmup 의 dummy `.hwp` fixture → spec-15
- 로깅 / 호출 비용 dashboard / 잔여 크레딧 모니터링 → spec-14
- PII 마스킹 → spec-5

선행 spec 갱신 필요 (본 spec 의 결정이 영향):
- spec-1 §4.1 Layer 3 표 — Embedding 호출이 *조항별 호출이 아니라 retrieving 진입 시 batch 1회 + 조항별 gather 는 vector dict lookup* 으로 정정.
- spec-1 §6 실패 모드 표 — Doc Classify / Solar Pro 3 chat / Embedding 의 fallback 항목을 fail-fast 로 정정. Reranker 도 fail-fast (spec-9 가 미채택 결정 가능).
- spec-1 §5 환경변수 표 + spec-1 §8 환경변수 — `UPSTAGE_PARSE_CONCURRENCY=1`, `UPSTAGE_EXTRACT_CONCURRENCY=2`, `UPSTAGE_CLASSIFY_CONCURRENCY=2`, `UPSTAGE_CHAT_CONCURRENCY=5`, `UPSTAGE_EMBED_CONCURRENCY=1` 신설. 기존 `UPSTAGE_RERANKER_CONCURRENCY=5` 유지. `LIBREOFFICE_TIMEOUT_SEC=60`, `HWP_PRE_VALIDATE_MAX_MB=10`, `HWP_POST_VALIDATE_THRESHOLD_MB=5` 신설.
- spec-1 §11 향후 확장 경로 — "Document Parse Sync → Async polling swap" 1행 추가.
- spec-1 §3.4 HwpSource 휴리스틱 수치 (5MB / 10MB) 가 본 spec §6 으로 확정.

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | Upstage client 통합 구조 | API 별 모듈 + 함수 표면. `backend/src/app/upstage/` 하위 `parse.py` / `extract.py` / `classify.py` / `chat.py` / `embed.py` / `rerank.py` 6 모듈. 공통 자원 (`httpx.AsyncClient`, `openai.AsyncOpenAI`) 은 FastAPI lifespan 에서 생성·종료. 파일 입력 API 는 `file_path: Path` 시그니처 (retry 안전). 호출자가 client 인자로 받음. Protocol 미도입 |
| D-2 | retry / timeout 정책 | `tenacity` 데코레이터 + per-module `RetryConfig` dataclass. retry 1회 (총 2회 호출), backoff 5s 고정 + ±2s jitter. retry 트리거: 5xx / `httpx.TimeoutException` / `httpx.ConnectError` / Solar chat JSON parse 실패. 비트리거: 429 / 402 / 4xx. **client default timeout=30s (안전 fallback), per-call timeout 명시 override**. Parse 300s / Extract 30s / Classify 20s / Chat 30s / Embed 15s / Rerank 10s |
| D-3 | rate limit / concurrency | module-level `asyncio.Semaphore` (Python 3.12 lazy loop binding). cap (Tier 0): Parse=1 / Extract=2 / Classify=2 / Chat=5 / Embed=1 / Rerank=5. Document Parse Sync API 만 채택 (Async 미도입). **Embedding 은 retrieving 진입 시 batch=100 1회 호출 → vector dict lookup**. cap=1 은 stage 진입 1회 호출만 영향, 조항 단위 동시성 무영향 |
| D-4 | 실패 매핑 / fail-fast | **모든 stage fail-fast**. retry 1회 (D-2) 후 실패 시 분석 전체 fail. partial 결과 미노출, threshold 미도입. error_code 매핑 표 §5.1. 시연 안전성은 (i) Mode A 카드 cache hit 의존, (ii) 시연 중 fail 발생 시 운영자 "재업로드" 안내. Reranker 의 실측 불안정성은 spec-9 가 RRF 미채택 으로 대응 |
| D-5 | libreoffice subprocess + HwpSource 휴리스틱 | `asyncio.create_subprocess_exec("soffice", "--headless", ...)` CLI. subprocess timeout 60s + SIGTERM 5s grace → SIGKILL. `LIBREOFFICE_CONCURRENCY=2`. `LIBREOFFICE_WARMUP=true` 기본 (best-effort, 실패 시 startup 진행). HwpSource pre-validate: ≤5MB 통과 / 5~10MB 통과 후 post-validate / >10MB 거부. post-validate 는 pypdf 로 page_count 추출 |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션 + grill 5 라운드 기록에 보존. 본 문서는 결과만.

---

## 2. 모듈 구조 (D-1)

### 2.1 디렉토리

```
backend/src/app/upstage/
  __init__.py          # public export
  client.py            # UpstageClients dataclass + lifespan helper
  parse.py             # async def parse(clients, file_path: Path) -> ParseResult
  extract.py           # async def extract(clients, text: str, schema: type[BaseModel]) -> ExtractResult
  classify.py          # async def classify(clients, text: str) -> ClassifyResult
  chat.py              # async def chat_json(clients, messages, model: str) -> dict
  embed.py             # async def embed(clients, texts: list[str]) -> list[list[float]]
  rerank.py            # async def rerank(clients, query: str, docs: list[str]) -> list[RerankedDoc]
  models.py            # 공통 Pydantic: ParseResult / ExtractResult / ClassifyResult / RerankedDoc + RetryConfig dataclass
  errors.py            # UpstageError 계층 (§5.1)
```

호출자 (`run_pipeline` of spec-8) 는 namespace import: `from app.upstage import parse, extract, chat, embed, rerank`.

`classify.py` 는 모듈 형태는 유지하되 spec-8 의 stage 5 가 Solar chat 으로 대체 시 (spec-1 §6 가 "대체로 Solar Pro 3 사용" 명시) 미사용 가능.

### 2.2 공통 자원 (client.py)

```python
import httpx
from dataclasses import dataclass
from openai import AsyncOpenAI

@dataclass
class UpstageClients:
    httpx: httpx.AsyncClient
    openai: AsyncOpenAI

async def create_clients(settings) -> UpstageClients:
    httpx_client = httpx.AsyncClient(
        base_url="https://api.upstage.ai/v1",
        headers={"Authorization": f"Bearer {settings.upstage_api_key}"},
        timeout=httpx.Timeout(connect=5.0, read=30.0, write=10.0, pool=5.0),  # 안전 default
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
    )
    openai_client = AsyncOpenAI(
        api_key=settings.upstage_api_key,
        base_url="https://api.upstage.ai/v1",
        timeout=30.0,
    )
    return UpstageClients(httpx=httpx_client, openai=openai_client)

async def close_clients(clients: UpstageClients) -> None:
    await clients.httpx.aclose()
    await clients.openai.close()
```

- **client default read timeout=30s** (안전 fallback). 각 API 호출은 본인 `RetryConfig.timeout` 으로 per-call override (§3.1).
- Doc Parse 만 per-call 300s override 필요 (다른 API 의 30s 보다 큰 값).
- FastAPI `lifespan` 안에서 `create_clients` → `app.state.upstage = clients` → 종료 시 `close_clients`.
- `Depends(get_upstage_clients)` 로 service 에 주입.

### 2.3 Pydantic 모델 위치 (models.py)

- 응답: `ParseResult` / `ExtractResult` / `ClassifyResult` / `RerankedDoc` — Upstage 응답을 검증·정규화한 결과.
- 입력 schema (Info Extract 의 추출 schema 등): `domain` 모듈 (spec-6) 에서 정의 후 import.
- `RetryConfig` (per-module constant 의 모음):

```python
from dataclasses import dataclass
import httpx

@dataclass(frozen=True)
class RetryConfig:
    timeout: httpx.Timeout
    retry_attempts: int = 2          # 총 호출 횟수 (초기 1 + retry 1)
    backoff_sec: float = 5.0
    backoff_jitter_sec: float = 2.0
```

### 2.4 파일 입력 API 의 시그니처

Doc Parse / Info Extract / Doc Classify 등 파일 입력 API 는 **`file_path: Path` 인자**. spec-4 의 stream-to-disk 가 만든 `tmp_path` 를 spec-8 의 pipeline 이 그대로 전달. 함수 본문에서 `with file_path.open("rb") as f:` 로 chunked multipart upload → 메모리 O(chunk size), retry 시에도 `open` 이 함수 안에 있어 안전.

### 2.5 Protocol 미도입 근거

호출당 메서드 1~2개라 abstract layer 의 의미 작음. 테스트는 `respx.mock` (httpx 용) + `AsyncMock`/`monkeypatch.setattr(parse, "_call_parse", fake)` 로 충분. 강한 타입은 Pydantic 모델이 책임.

### 2.6 cost log + usage 추출 (spec-14 §3.4 정합)

본 모듈의 호출 wrapper 가 cost_events INSERT 와 단발 structured log 를 fire-and-forget 으로 한 번에 처리. *호출 site 가* `stage` / `mode` / `job_id` 를 인자로 주입한다 (spec-14 §11 trigger).

`backend/src/app/upstage/cost.py`:

```python
import asyncio, time
from typing import Awaitable, Callable, Any
import structlog
log = structlog.get_logger(__name__)

async def _upstage_call(
    api: str,                       # 'document-parse' / 'information-extract' / 'document-classification' / 'solar-pro-3' / 'embedding-passage' / 'embedding-query' / 'rerank'
    stage: str,                     # 'parse' / 'extract' / 'classify' / 'compare' / 'prebake' / 'pipeline' / 'sweeper'  (spec-14 §3.3, spec-9 §1 D-3 의 match/synth 폐기 + compare 단일)
    mode: str,                      # 'A' (Mode A 샘플) / 'B' (사용자 업로드)
    job_id: str | None,             # prebake / sweeper 등은 None
    request_fn: Callable[[], Awaitable[Any]],
) -> Any:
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
        log.info(
            "upstage.call",
            upstage_api=api, upstage_latency_ms=latency_ms,
            upstage_status="ok" if success else "fail",
            upstage_cost_usd=cost,
            upstage_tokens_in=usage_in, upstage_tokens_out=usage_out,
            stage=stage, mode=mode, job_id=job_id,
        )
        # fire-and-forget — 실패 시 본 흐름 무영향 (spec-14 §3.4)
        asyncio.create_task(
            _insert_cost_event(api, stage, mode, job_id,
                               latency_ms, usage_in, usage_out, cost, success)
        )

def _extract_usage(api: str, resp: Any) -> tuple[int | None, int | None]:
    """api 별 token usage 추출. Parse / Extract / Classify 는 (None, None). Solar Chat 만 (prompt, completion). Embedding 은 (prompt, None)."""
    ...

def _price(api: str, resp: Any) -> float:
    """api 별 가격표 + usage 의 가격 계산. 가격표는 단일 함수에서 관리 (Upstage 가격 개정 시 1곳 수정)."""
    ...

async def _insert_cost_event(api, stage, mode, job_id, latency_ms, ti, to, cost, success) -> None:
    """spec-3 §3.6 cost_events 테이블 INSERT. 실패 시 log.warning 만."""
    ...
```

### cost log 위치 표

| 호출 site | api 인자 | stage 인자 | mode 출처 | job_id 출처 |
|---|---|---|---|---|
| `parse.call_document_parse` | `document-parse` | `parse` | pipeline | `run_pipeline(job_id)` |
| `extract.call_information_extract` | `information-extract` | `extract` | pipeline | `run_pipeline(job_id)` |
| `classify.call_document_classification` | `document-classification` | `classify` | pipeline | `run_pipeline(job_id)` |
| `chat.call_solar_pro3` (classifying batch dimension 매핑) | `solar-pro-3` | `classify` | pipeline | `run_pipeline(job_id)` |
| `chat.call_solar_pro3` (per-card 비교 prompt) | `solar-pro-3` | `compare` | pipeline | `run_pipeline(job_id)` |
| `embed.call_embedding_passage` (retrieving batch) | `embedding-passage` | `compare` | pipeline | `run_pipeline(job_id)` |
| `embed.call_embedding_query` (retrieving query) | `embedding-query` | `compare` | pipeline | `run_pipeline(job_id)` |
| prebake script | (위 api 모두) | `prebake` | `A` | None |

호출 site = 각 모듈의 단일 함수. 함수 시그니처 `(file_path: Path, *, stage: str, mode: str, job_id: str | None)` 패턴으로 spec-8 의 pipeline 이 주입.

---

## 3. retry / timeout (D-2)

### 3.1 데코레이터 + RetryConfig 패턴

각 모듈 상단에 `_CFG` constant. tenacity decorator 가 retry 정책을 declarative 로 표현.

```python
# upstage/parse.py
import asyncio
from pathlib import Path
import httpx
from tenacity import retry, stop_after_attempt, wait_fixed, wait_random, retry_if_exception_type
from .errors import UpstageRetryableError, _map_status_to_error
from .models import RetryConfig, ParseResult

_CFG = RetryConfig(
    timeout=httpx.Timeout(connect=5.0, read=300.0, write=10.0, pool=5.0),
)
_PARSE_SEM = asyncio.Semaphore(settings.upstage_parse_concurrency)

@retry(
    stop=stop_after_attempt(_CFG.retry_attempts),
    wait=wait_fixed(_CFG.backoff_sec) + wait_random(0, _CFG.backoff_jitter_sec),
    retry=retry_if_exception_type(UpstageRetryableError),
    reraise=True,
)
async def parse(clients, file_path: Path) -> ParseResult:
    async with _PARSE_SEM:
        try:
            with file_path.open("rb") as f:
                response = await clients.httpx.post(
                    "/document-digitization",
                    files={"document": (file_path.name, f, "application/pdf")},
                    data={"model": "document-parse"},
                    timeout=_CFG.timeout,
                )
            response.raise_for_status()
            return ParseResult.model_validate(response.json())
        except httpx.HTTPStatusError as e:
            raise _map_status_to_error(e)
        except httpx.TimeoutException:
            raise UpstageTimeout(stage="parse")
        except httpx.ConnectError:
            raise UpstageRetryableError(stage="parse", cause="connect")
```

```python
# upstage/embed.py
_CFG = RetryConfig(
    timeout=httpx.Timeout(connect=5.0, read=15.0, write=10.0, pool=5.0),
)
_EMBED_SEM = asyncio.Semaphore(settings.upstage_embed_concurrency)

@retry(stop=stop_after_attempt(_CFG.retry_attempts), wait=..., retry=...)
async def embed(clients, texts: list[str]) -> list[list[float]]:
    async with _EMBED_SEM:
        chunks = [texts[i:i + 100] for i in range(0, len(texts), 100)]
        out: list[list[float]] = []
        for chunk in chunks:
            response = await clients.openai.embeddings.create(
                model="solar-embedding-1-large-passage",
                input=chunk,
                timeout=_CFG.timeout.read,
            )
            out.extend([d.embedding for d in response.data])
        return out
```

retry decorator 는 함수 표면 밖. semaphore 는 함수 안. 즉 retry backoff 5s 동안 semaphore release → 대기 호출이 끼어들 수 있음 (의도된 fairness).

### 3.2 timeout 값 (per-API)

| API | read timeout | RetryConfig 위치 |
|---|---|---|
| Document Parse | **300s** | `parse.py` _CFG |
| Information Extract | **30s** | `extract.py` _CFG |
| Doc Classify | **20s** | `classify.py` _CFG |
| Solar Pro 3 chat | **30s** | `chat.py` _CFG |
| Solar Embedding (batch=100) | **15s** | `embed.py` _CFG |
| Reranker | **10s** | `rerank.py` _CFG |

connect timeout 은 모두 5s, write 10s, pool 5s 공통. **per-call 명시 override 강제** (client default 30s 는 휴먼 에러 fallback).

### 3.3 retry 트리거 / 비트리거

| 응답 | 분류 | 처리 |
|---|---|---|
| `httpx.TimeoutException` | retryable | 5s±2 후 1회 재시도 |
| 5xx (500/502/503/504) | retryable | 동일 |
| `httpx.ConnectError` / network | retryable | 동일 |
| Solar chat JSON parse 실패 | retryable (chat 만) | 동일 요청 1회 재시도 |
| 429 (quota) | non-retryable | 즉시 `UpstageQuotaExceeded` |
| 402 / "insufficient credit" 응답 body | non-retryable | 즉시 `UpstageCreditExhausted` |
| 400 / 422 | non-retryable | 즉시 `UpstageBadRequest` |
| 401 / 403 | non-retryable | 즉시 `UpstageAuthError` |

### 3.4 비결정 호출 (Solar Pro 3 chat) 의 재시도 안전성

- chat 응답은 같은 입력에도 응답이 달라질 수 있음. retry 비용 = 호출 1회 추가.
- 해커톤 시연 안전성 우선: retry 허용. retry 후도 실패 시 **fail-fast** (§5).
- temperature=0 + seed (Upstage 지원 시) 로 결정성 보강 — spec-9 가 결정.

---

## 4. rate limit / concurrency (D-3)

### 4.1 메커니즘 — module-level `asyncio.Semaphore`

각 `upstage/<api>.py` 상단에 module global 로 선언. Python 3.12 의 lazy event-loop binding 으로 import 시점·테스트 loop 와 분리 안전.

테스트 시 cap 변경: `monkeypatch.setattr(parse_module, "_PARSE_SEM", asyncio.Semaphore(N))`.

### 4.2 cap 표 (Tier 0 기준)

| API | cap | 환경변수 | 실효 RPS (latency × cap) |
|---|---|---|---|
| Document Parse (Sync) | **1** | `UPSTAGE_PARSE_CONCURRENCY=1` | 0.003~0.1 (안전, Tier 0 = 1 RPS) |
| Information Extract | **2** | `UPSTAGE_EXTRACT_CONCURRENCY=2` | 0.13~0.4 (안전, Tier 0 = 1 RPS) |
| Doc Classify | **2** | `UPSTAGE_CLASSIFY_CONCURRENCY=2` | 0.2~0.4 (안전, Tier 0 = 1 RPS) |
| Solar Pro 3 chat | **5** | `UPSTAGE_CHAT_CONCURRENCY=5` | 0.33~1 (안전, Tier 0 = 100 RPM ≈ 1.67 RPS) |
| Solar Embedding | **1** | `UPSTAGE_EMBED_CONCURRENCY=1` | batch 호출 패턴 (§4.4) 이라 stage 진입 1회만 영향 |
| Reranker | **5** | `UPSTAGE_RERANKER_CONCURRENCY=5` | 2.5~10 (불명, plan 실측 §8) |

**단위 주의**: Upstage RPS 는 throughput 기준. semaphore(N) 은 concurrent N 보장. latency >> 1s 인 API 는 두 값이 거의 일치하지만 단위가 다름.

### 4.3 Document Parse Sync 만 채택

- `POST /document-digitization` 단일 호출로 결과까지.
- Async API (request_id + polling, 2 RPS) 는 미채택. 시연 흐름이 Mode A (cache hit) 우선이라 동시 2명 처리 ROI 작음.
- 향후 확장: `upstage/parse.py` 의 함수 표면 유지 → 내부 swap 가능. spec-1 §11 에 1행 추가.

### 4.4 Embedding 호출 패턴 — batch + vector dict lookup

`embed(clients, texts)` 가 내부에서 100 단위 chunk 로 자동 분할. **spec-9 의 retrieving stage 가 진입 시 모든 조항 query 를 batch 로 묶어 1회 호출 → vector dict 보유 → 조항별 gather 의 Dense 단계는 dict lookup**.

```python
# spec-9 의 retrieving 흐름 (의사 코드)
async def run_retrieving(clauses):
    queries = [c.query_text for c in clauses]
    vectors = await embed(clients, queries)  # 1회 호출, cap=1 적용
    query_vec = dict(zip([c.id for c in clauses], vectors))
    
    async def retrieve_one(clause):
        bm25_task = asyncio.create_task(bm25_lookup(clause.query_text))
        dense_task = asyncio.create_task(chroma_query(query_vec[clause.id]))
        bm25_result, dense_result = await asyncio.gather(bm25_task, dense_task)
        # RRF 결합 + Reranker (spec-9 정의)
        return ...
    
    async with asyncio.Semaphore(settings.retrieval_concurrency):  # 10 동시
        return await asyncio.gather(*[retrieve_one(c) for c in clauses])
```

- cap=1 은 stage 진입 1회 호출만 영향. 조항 단위 동시성 (RETRIEVAL_CONCURRENCY=10) 무손상.
- 50 조항 × 4096 dim ≈ 200KB. 메모리 안전.
- UI 표현 (stage 헤더 단위 substep + 조항 단위 BM25/rerank stagger) 은 spec-13.

### 4.5 queue 길이 cap 미도입

- 동시 N건 대기열의 길이 제한 미도입 (spec-4 D-6 과 정합).
- 시연 규모 (평가단 ≤10명, Mode A 우선) 가정.

---

## 5. 실패 매핑 / fail-fast (D-4)

### 5.1 error_code 매핑

`backend/src/app/upstage/errors.py`:

```python
class UpstageError(Exception):
    error_code: str
    stage: str

class UpstageRetryableError(UpstageError): ...           # tenacity retry 대상
class UpstageQuotaExceeded(UpstageError): ...            # 429
class UpstageCreditExhausted(UpstageError): ...          # 402 또는 body 키워드
class UpstageBadRequest(UpstageError): ...               # 400 / 422
class UpstageAuthError(UpstageError): ...                # 401 / 403
class UpstageTimeout(UpstageRetryableError): ...
class UpstageParseFailed(UpstageRetryableError): ...     # Doc Parse 응답 schema 비정상
class UpstageSchemaMismatch(UpstageError): ...           # Info Extract validation 실패 (non-retry, fail-fast)
class UpstageJsonParseFailed(UpstageRetryableError): ... # Solar chat JSON parse 실패
class LibreofficeFailed(UpstageError): ...               # subprocess return code ≠ 0
class LibreofficeTimeout(UpstageError): ...              # subprocess timeout
class PageCountExceeded(UpstageError): ...               # post-conversion page count > MAX_PAGES
# spec-9 §10 정의 (위치는 backend 분석 layer): IE/dim 매핑 통과 카드 0개 → fail-fast.
# error_code 표 정합용 행만 본 spec 가 보유.
class NoClausesError(Exception):                         # 카드 0개 (analysis_no_clauses)
    error_code: str = "analysis_no_clauses"
```

| error_code | 트리거 | retry? | user-facing 메시지 |
|---|---|---|---|
| `upstage_5xx` | 500/502/503/504 | YES | "Upstage 일시 장애. 잠시 후 재시도" |
| `upstage_timeout` | `httpx.TimeoutException` | YES | "응답 지연. 잠시 후 재시도" |
| `upstage_quota_exceeded` | 429 | NO | "분석 한도 초과. 잠시 후 재시도" |
| `upstage_credit_exhausted` | 402 *or* 429 + body 키워드 | NO | "분석 한도 소진. 운영자 문의" |
| `upstage_bad_request` | 400 / 422 | NO | "파일 형식 오류 또는 손상" |
| `upstage_auth` | 401 / 403 | NO | "서비스 오류. 운영자 문의" |
| `upstage_parse_failed` | Doc Parse 응답 schema 비정상 | YES | "계약서 분석 실패. PDF 로 재업로드" |
| `upstage_schema_mismatch` | Info Extract Pydantic validation 실패 | NO | "추출 실패. 잠시 후 재시도 또는 운영자 문의" |
| `upstage_json_parse_failed` | Solar chat JSON parse 실패 | YES | "AI 해석 실패. 잠시 후 재시도" |
| `libreoffice_failed` | subprocess return code ≠ 0 | NO | "HWP 변환 실패. PDF 로 재업로드" |
| `libreoffice_timeout` | `asyncio.TimeoutError` (60s) | NO | "변환 지연. PDF 로 재업로드" |
| `page_count_exceeded` | post-conversion page_count > MAX_PAGES | NO | "100페이지 초과. 분할 후 재업로드" |
| `hwp_size_exceeded` | HwpSource pre-validate (>10MB) | NO | "10MB 초과 HWP 는 PDF 로 재업로드" |
| `analysis_no_clauses` | spec-9 `NoClausesError` — IE 결과 후 dim 매핑 통과 카드 0개 | NO | "분석 가능한 조항을 찾지 못했습니다. 다른 계약서로 재업로드 부탁드립니다" |

`credit_exhausted` 의 정확 응답 body 키워드는 plan 단계 실측 (§8) 후 finetune. 우선 402 status + 429 body 의 `insufficient credit` / `credit` 키워드 휴리스틱.

### 5.2 stage 별 정책 — 모두 fail-fast

| stage | 정책 |
|---|---|
| 1. format_conversion (libreoffice) | fail-fast |
| 2. validate_post_conversion | fail-fast |
| 3. parsing (Doc Parse) | fail-fast (retry 1회 후) |
| 4. extracting (Info Extract) | fail-fast (retry 1회 후, schema_mismatch 도 fail) |
| 5. classifying | fail-fast (Solar chat 통합 시 chat fail = stage fail). spec-8 가 별도 stage 유지 여부 결정 |
| 6. retrieving | fail-fast — Embedding 실패 시 전체 fail. Reranker 미도입 (spec-9 §4 BM25 + Dense → RRF 단일) |
| 7. comparing (Solar chat) | fail-fast — 조항 1개라도 retry 후 실패 시 전체 fail |
| 8. assembling | fail-fast |

**partial 결과 미노출**. `PARTIAL_FAILURE_THRESHOLD` 환경변수 / per-clause threshold 미도입. UI 의 누락 뱃지 / 알림 배너 폐기 (spec-13).

### 5.3 시연 안전성

- **Mode A 카드 cache hit** 이 시연 메인 진입점. Tier 2 호출 발생 최소화.
- 시연 누적 ~500 호출 가정 시 retry 후 per-call 성공률 99.99% 가정으로 1회 fail 위험 ~5%.
- fail 발생 시 운영자 "재업로드 부탁드립니다" 안내 → 회복 가능.
- Upstage 인프라 5xx burst (uptime 99.9% 가정 시 1시간 중 6% 확률) 는 어떤 정책도 못 막음. Mode A 가 cover.

### 5.4 Solar chat JSON mode 안정성에 의존

- chat 의 JSON parse 성공률이 99% 미만으로 실측되면 fail-fast 가 시연 안전 마지노선 위협.
- plan 단계 실측 항목 (§8): "Solar Pro 3 chat (JSON mode) 100회 호출 중 JSON parse 성공률".
- 95% 미만으로 실측되면 본 spec 의 fail-fast 정책 재검토. stage 7 만 graceful + threshold 환경변수 toggle 도입 가능 — 별도 spec 결정.

---

## 6. libreoffice subprocess + HwpSource 휴리스틱 (D-5)

### 6.1 subprocess 호출 패턴

```python
# backend/src/app/services/document_sources/hwp_source.py
async def _convert(self, input_path: Path, tmpdir: Path) -> bytes:
    async with _LIBREOFFICE_SEM:  # spec-1 §5 의 LIBREOFFICE_CONCURRENCY=2
        proc = await asyncio.create_subprocess_exec(
            "soffice",
            "--headless",
            "--convert-to", "pdf:writer_pdf_Export",
            "--outdir", str(tmpdir),
            str(input_path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            await asyncio.wait_for(proc.wait(), timeout=settings.libreoffice_timeout_sec)
        except asyncio.TimeoutError:
            proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
            raise LibreofficeTimeout(stage="format_conversion")
        if proc.returncode != 0:
            stderr = (await proc.stderr.read()).decode(errors="ignore")
            raise LibreofficeFailed(stage="format_conversion", detail=stderr[:500])
        output_pdf = tmpdir / (input_path.stem + ".pdf")
        return output_pdf.read_bytes()
```

- module-level `_LIBREOFFICE_SEM = asyncio.Semaphore(settings.libreoffice_concurrency)`.
- subprocess timeout 기본 60s (`LIBREOFFICE_TIMEOUT_SEC=60`).
- SIGTERM 5s grace → SIGKILL.

### 6.2 warmup

```python
async def lifespan(app):
    ...
    if settings.libreoffice_warmup:
        try:
            await _warmup_libreoffice()
        except Exception as e:
            logger.warning("libreoffice warmup failed: %s. cold start will be slower.", e)
    yield
```

- startup 시 dummy `.hwp` 1회 변환.
- 실패 시 startup 진행 (best-effort), 첫 사용자 cold start 30s 감수.
- `LIBREOFFICE_WARMUP=true` 기본.
- dummy fixture (`backend/seed/warmup.hwp`) 는 spec-15 자료 도착 시 함께 추가.

### 6.3 HwpSource pre-validate (파일 크기 휴리스틱)

| 파일 크기 | 동작 | error_code (위반 시) |
|---|---|---|
| ≤ 5MB | 통과. post-validate 만 수행 | - |
| 5~10MB | 통과 + post-conversion 에서 pypdf 로 page_count 정밀 검증 | `page_count_exceeded` 가능 |
| > 10MB | 즉시 거부 | `hwp_size_exceeded` |

환경변수:
- `HWP_PRE_VALIDATE_MAX_MB=10`
- `HWP_POST_VALIDATE_THRESHOLD_MB=5`

### 6.4 post-conversion page count 추출

```python
from pypdf import PdfReader

async def validate_post_conversion(self, parse_bytes: bytes) -> None:
    pdf_reader = PdfReader(io.BytesIO(parse_bytes))
    page_count = len(pdf_reader.pages)
    if page_count > settings.max_pages:
        raise PageCountExceeded(page_count=page_count, max_pages=settings.max_pages)
```

- pypdf 는 PdfSource 에서도 사용 중. 의존 추가 0.
- HwpSource / DocxSource 는 변환 후 page_count 정확 확정.
- PdfSource / ImageSource 의 post-validate 는 no-op.

### 6.5 환경변수 정리

| 변수 | 기본값 | 위치 |
|---|---|---|
| `LIBREOFFICE_CONCURRENCY` | 2 | spec-1 §5 (변동 없음) |
| `LIBREOFFICE_TIMEOUT_SEC` | 60 | 본 spec 신설 |
| `LIBREOFFICE_WARMUP` | true | 기본값 true 로 변경 |
| `HWP_PRE_VALIDATE_MAX_MB` | 10 | 본 spec 신설 |
| `HWP_POST_VALIDATE_THRESHOLD_MB` | 5 | 본 spec 신설 |

Upstage cap 환경변수 (§4.2) 와 함께 spec-1 §8 의 환경변수 표에 병합.

---

## 7. 의존 / 위임

### 7.1 본 spec 의 확정 사항 (후속 spec 의 전제)

- `backend/src/app/upstage/` 의 모듈 구조와 함수 표면. 파일 입력 API 는 `file_path: Path` 시그니처.
- 각 API 의 retry / timeout / cap — `RetryConfig` per-module constant + module-level `asyncio.Semaphore`.
- Embedding 은 retrieving 진입 시 batch=100 1회 호출 + vector dict lookup 패턴 (spec-9 가 따름).
- error_code 매핑 — spec-10 의 ProblemDetails 표현과 SSE `error` event 의 `code` 필드가 이 매핑 사용.
- **모든 stage fail-fast**. `PARTIAL_FAILURE_THRESHOLD` 미존재.
- libreoffice subprocess 패턴 — spec-1 §3 의 HwpSource 구현 본체.
- HwpSource 휴리스틱 수치 — spec-1 §3.4 갱신.

### 7.2 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-5 (pii-masking) | PII 마스킹 룰. 본 spec §5.1 의 error mapping 은 PII 무관 |
| spec-6 (domain-schema) | Info Extract 의 추출 schema (TopicCode 별 필드), Solar Pro 3 chat 의 system prompt |
| spec-8 (pipeline-orchestration) | `run_pipeline` 함수의 stage 분리, asyncio.create_task / TaskManager 등록, SSE event 발송, transition() 함수, cancel UX, classify stage 의 Solar chat 통합 여부, tmp_path 의 lifecycle (retry 후 finally unlink), **retrieving stage 의 item 단위 emit (running + done 두 단계) = spec-8 §2.5 helper (`_emit_retrieve_item_start` / `_done`) 책임** — 본 spec §4.4 의 Embedding batch 1회 호출과는 별개 |
| spec-9 (comparison-engine) | RAG 알고리즘 (BM25 + Dense + RRF + Reranker, query rewriting). **Reranker 채택 여부** — plan 실측에서 endpoint 부재 / 429 빈발 시 RRF 만 사용 결정 가능. 비교 프롬프트 설계, temperature / seed 결정성. retrieving 의 batch embed 호출 패턴 (§4.4) 구현 |
| spec-10 (api-contract) | `CreateJobResponse` / SSE event Pydantic 모델 / ProblemDetails / error_code → HTTP status 매핑 |
| spec-13 (ui-interactions) | retrieving stage 의 UI 표현 (embed batch 1~3s 동안 stage 헤더 substep 표시, BM25/rerank 단계 조항 단위 stagger). fail-fast 정책 하의 에러 표시 (분석 실패 화면) |
| spec-14 (observability) | (1) `cost_events` INSERT wrapper + `_extract_usage` / `_price` 함수 = 본 spec §2.6 에 닫힘. (2) admin dashboard 의 누적 비용 query, Upstage 잔여 크레딧 모니터링 = spec-14 가 닫음 |
| spec-15 (domain-knowledge) | 한국 표준 근로계약서 5종 HWP/PDF 실측 자료 → HwpSource 휴리스틱 finetune. libreoffice warmup 의 dummy `.hwp` fixture |

### 7.3 선행 spec 갱신 필요

| spec | 변경 항목 |
|---|---|
| spec-1 §3.4 | HwpSource 휴리스틱 수치 확정 (5MB / 10MB) + `HWP_PRE_VALIDATE_MAX_MB` / `HWP_POST_VALIDATE_THRESHOLD_MB` 환경변수 추가 |
| spec-1 §4.1 Layer 3 | "6.단일 조항 내 BM25 + Dense (Embedding) gather" 의 Dense 의미를 *batch 결과 dict lookup* 으로 정정. footnote: "Dense 의 Embedding 호출은 retrieving 진입 시 batch=100 1회 (spec-7 §4.4)" |
| spec-1 §5 | `UPSTAGE_PARSE_CONCURRENCY=1`, `UPSTAGE_EXTRACT_CONCURRENCY=2`, `UPSTAGE_CLASSIFY_CONCURRENCY=2`, `UPSTAGE_CHAT_CONCURRENCY=5`, `UPSTAGE_EMBED_CONCURRENCY=1` 신설. 기존 `UPSTAGE_RERANKER_CONCURRENCY=5` 유지 |
| spec-1 §6 | 실패 모드 표를 fail-fast 정책으로 정정. Doc Classify / Solar Pro 3 chat / Embedding 의 fallback 항목 모두 "fail-fast" 로 갱신. Reranker 도 fail-fast (spec-9 가 미채택 결정 가능) |
| spec-1 §8 | 환경변수 표에 위 Upstage cap 5개 + `LIBREOFFICE_TIMEOUT_SEC=60`, `HWP_PRE_VALIDATE_MAX_MB=10`, `HWP_POST_VALIDATE_THRESHOLD_MB=5` 추가. `LIBREOFFICE_WARMUP` 기본값 false → true |
| spec-1 §11 | "향후 확장 경로" 표에 "Document Parse Sync → Async polling swap (cap=2 으로 throughput ↑)" 1행 추가 |
| spec-1 §12 | plan 단계 실측 체크리스트에 본 spec §8 의 항목 병합 |

---

## 8. 실측 체크리스트 (plan 단계)

```
[ ] Upstage console (https://console.upstage.ai/billing) 에서 본인 tier (Tier 0 가정) 확인
[ ] 잔여 크레딧 모니터링 룰 설정 (< 20$ 경고, spec-14 위임 항목)
[ ] 첫 Document Parse 호출의 응답 헤더 dump (X-RateLimit-Limit / X-RateLimit-Remaining 노출 여부)
[ ] Upstage 크레딧 소진 시 응답 body 의 정확 키워드 확인 (insufficient_credit / quota_exceeded / 기타) → error_code 분기 룰 finetune
[ ] Document Parse Sync API 의 100p PDF 실측 latency (목표 ≤ 5분)
[ ] Information Extract 의 schema_mismatch 응답 형태 (status code, body) 확인 → UpstageSchemaMismatch 트리거 조건 finetune
[ ] Solar Pro 3 chat (JSON mode) 의 Upstage 지원 여부 확인 (response_format={"type":"json_object"} 또는 schema)
[ ] Solar Pro 3 chat 의 정확 모델명 (solar-pro2 / solar-pro3 / solar-pro2-preview 중) 확정
[ ] Solar Pro 3 chat 100회 호출 중 JSON parse 성공률 실측
    → 95% 미만이면 §5.2 fail-fast 정책 재검토 (stage 7 만 graceful + threshold 환경변수 toggle 별도 spec)
[ ] Embedding cap=1 + batch=100 으로 50 query 처리 latency (목표 ≤ 5s)
[ ] Reranker endpoint 존재 + 정상 응답 확인
    → 미확인 / 429 빈발 시 spec-9 에서 Reranker 미채택 + RRF 만 채택 결정
[ ] Reranker 의 rate limit 실측 (1초 N회 호출 시 429 발생 임계). cap=5 가 안전한지 검증
[ ] 동시 2명 업로드 시 사용자 B 가 Parse semaphore 에서 대기 → 자기 차례에 정상 진행 (queue_position event - spec-8)
[ ] tenacity retry 가 정확 1회 (총 2번 호출) + 5s±2 backoff 적용 (5xx 인공 mock)
[ ] 각 API 모듈의 _CFG.timeout 이 의도값과 일치 (코드 review + slow mock server 로 검증)
[ ] 429 / 402 응답이 retry 안 함 (즉시 UpstageQuotaExceeded / UpstageCreditExhausted)
[ ] file_path 시그니처의 retry 안전성 검증 (5xx 인위 mock + retry 시 file 재 open 정상)
[ ] libreoffice headless 가 Railway 컨테이너에서 정상 동작 (HWP / HWPX 둘 다)
[ ] LIBREOFFICE_WARMUP 후 첫 사용자 변환 latency ≤ 10s, warmup 없을 때 30s
[ ] 60s timeout 의 hanging 변환 강제 종료 (인위적 corrupt HWP). SIGTERM 5s grace 후 SIGKILL
[ ] 동시 2건 변환 (LIBREOFFICE_CONCURRENCY=2) + 세번째 요청이 정확히 대기 후 진행
[ ] 10MB HWP 가 pre-validate 에서 즉시 거부 + 5~10MB HWP 가 post-validate 에서 page_count 정밀 검증
[ ] post-validate 의 pypdf 페이지 추출이 변환 결과 PDF 의 실제 페이지 수와 일치
[ ] 한국 표준 근로계약서 5종 HWP/PDF 의 실측 변환 + 사이즈 / page 분포 (spec-15 자료 도착 후)
```

---

## 9. 미주 (plan / 후속 spec 에서 채울 빈칸)

- `solar-pro2` / `solar-pro3` 의 정확 모델명: Upstage 의 "Solar Pro 3" 출시 시점에 따라 `model=` 파라미터 값 확인. plan 단계에 실측.
- `Document Parse` 의 `model=document-parse` 외 `model=ocr` (이미지 OCR 전용) 분기 검토 — ImageSource 호출 시 OCR 모델이 정확도 높을 가능성. spec-9 와 함께 결정.
- Reranker 의 정확 endpoint 와 request schema 는 Upstage docs 추가 확인 필요. for-agents/raw 에서 미명시였음. plan 실측으로 채택 여부 결정.
- `seed` / `temperature` 옵션의 Upstage Solar Pro 3 지원 여부: 미지원이면 결정성 보강 불가. spec-9 가 결정.
- libreoffice 의 HWP → PDF 변환 정확도 (특히 손글씨 / 도장 / 표 보존). 변환 후 Doc Parse 인식 정확도 저하 가능성. spec-15 자료로 실측.
- `httpx.AsyncClient` 의 `limits=Limits(max_connections=100, ...)` 의 적정 수치 — Tier 0 RPS 가 낮아 100 connection 이 과잉일 수 있음. plan 실측 후 조정.
- `UpstageCreditExhausted` 의 트리거가 402 인지 429+body 인지 둘 다인지 — 실측 후 확정.
- prebake script 는 별도 process. spec-7 의 module-level semaphore 의 cap 보호를 받지 못함 (process-별 instance). Upstage Tier 0 의 1 RPS / 100 RPM 은 *계정 단위* 가정 → production server 와 동시 실행 시 quota 경쟁 발생 가능. 운영 룰 (시연 중 prebake 미실행) 로 회피. 본 프로젝트는 시연 중 prebake 실행 시나리오가 없다고 가정.
- Solar Pro 3 chat JSON mode 의 OpenAI 호환 여부 확인 필요 — `response_format={"type":"json_object"}` 가 작동하는지, schema-based mode 가 있는지. 미지원 시 prompt-engineering 으로 JSON 강제 (덜 안정).

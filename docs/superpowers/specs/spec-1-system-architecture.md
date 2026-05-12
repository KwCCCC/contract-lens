# Spec 1 — System Architecture

계약돋보기 (Contract Magnifier). 한국 근로계약서 PDF / 이미지 / HWP / HWPX 업로드 → 표준조항·판례·통계 비교 리포트.

본 문서는 시스템 전체 골격의 단일 진실 공급원 (SSOT). Stack 선택 / 런타임 모델 / 데이터 흐름 / 외부 의존 / 배포 환경 / 동시성 / 보안의 거시 결정만 다룸. DB 스키마 세부는 spec-3·6, RAG 알고리즘은 spec-9, UI 인터랙션은 spec-13, 테스트 전략은 spec-16 으로 위임.

---

## 1. 컴포넌트 다이어그램

```
                        [Vercel]                          [Railway]
                        ┌──────────────────┐              ┌──────────────────────────────┐
[Browser] ─SPA assets─> │ Frontend         │ ─REST/JSON─> │ FastAPI app (단일 워커)      │
   │  │                 │ Vite + React TS  │ <─JSON/SSE── │  - routes, services         │
   │  │                 │ shadcn/ui + TW   │              │  - TaskManager (lifespan)   │
   │  ▼                 │ openapi-fetch    │              │  - DocumentSource 전략 패턴 │
   │ EventSource        └──────────────────┘              │  - SSE via sse-starlette    │
   │ (GET /jobs/{id}/events)                              └──────┬───────────┬──────────┘
   │                                                             │           │
   │                                                             ▼           ▼
   │                                                       ┌──────────┐ ┌────────────────────┐
   │                                                       │ Volume   │ │ Upstage API        │
   │                                                       │ /data    │ │  - Document Parse  │
   │                                                       │  cm.db   │ │  - Info Extract    │
   │                                                       │  chroma/ │ │  - Doc Classify    │
   │                                                       │ (SQLite  │ │  - Solar Pro 3     │
   │                                                       │  + Vector│ │  - Solar Embedding │
   │                                                       │  + BM25  │ │                    │
   │                                                       │  cache)  │ └────────────────────┘
   │                                                       └──────────┘
```

- **Frontend**: 정적 SPA. Vite 빌드 결과를 Vercel 이 호스팅. 백엔드는 호출만.
- **Backend**: FastAPI 단일 컨테이너 + 단일 워커 (`uvicorn --workers 1`). 모든 async I/O.
- **저장소**: Railway Volume `/data` 한 곳에 SQLite (관계형) + Chroma (벡터). BM25 인덱스는 부팅 시 메모리에 로드 (`rank-bm25`).
- **외부 의존**: Upstage API 5종. langchain-upstage 미도입. `openai` SDK (Solar Pro 3 + Embedding) + raw httpx (Document Parse / Info Extract / Doc Classify).

---

## 2. Stack 선택 (decision log)

| ID | 항목 | 결정 | 근거 핵심 |
|---|---|---|---|
| S-0 | Stack 통합 모델 | Vite SPA + FastAPI 분리 | Python 강점 보존, SSE 단일 프로세스, 배포·롤백 독립 |
| S-1 | Frontend FW + 언어 | Vite + React + TypeScript | shadcn / AI Elements 호환, Pydantic ↔ TS schema 동기화 |
| S-2 | Backend FW + 언어 | FastAPI + Python 3.12 | Pydantic v2 native, SSE 1급, httpx async |
| S-3 | UI library / CSS | shadcn/ui + Tailwind v3 + lucide-react + Pretendard (Noto Sans KR fallback) | 소스 복붙 모델, Trust & Authority 톤 자유. Pretendard self-host woff2 subset (spec-11 D-2) |
| S-4 | DB | SQLite (JSON1) + Chroma (persist_directory) | 인프라 0, 파일 기반, 100MB 미만 데이터에 충분 |
| S-4.5 | Upstage 통합 | hybrid — `openai` SDK + httpx + Pydantic | 의존성 가벼움, schema 통제, OpenAI 호환 표준 활용 |
| S-4.6 | RAG 패턴 | Hybrid Retrieval (BM25 + Dense + Rerank) + Parent-Child chunking | 한국 법률 도메인 적합, Agentic RAG 대비 3.6배 저렴 |
| S-5 | ORM / migration | SQLModel + Alembic | 단일 모델 (DB row = Pydantic = API), tiangolo 라이브러리 |
| S-6 | 작업 실행 환경 | 하이브리드 — `asyncio.create_task` + lifespan TaskManager | race 회피 + graceful shutdown + 중앙 cleanup |
| S-7 | SSE 라이브러리 | `sse-starlette` | heartbeat 자동, disconnect 감지, Last-Event-ID 지원 |
| S-8 | API 계약 | OpenAPI 3.1 + `backend/openapi.json` git 커밋 + `openapi-fetch` (TS) + RFC 7807 + `/api/v1/` + CORSMiddleware | 단일 source, 타입 어긋남 컴파일 단계 캐치, Vercel build 시 backend 부팅 무관 |
| S-9 | 레포 구조 + 매니저 | 단일 git + `backend/` + `frontend/`, `uv` + `pnpm` | 해커톤 단순, 빠른 lock |
| S-10 | 배포 | Railway (backend) + Vercel (frontend) | 가입 빠름, free credit, Volume |
| S-11 | Auth / 한도 / 형식 | 익명 + 100p / 30MB + PDF/이미지/HWP/HWPX (libreoffice), abuse 방지는 Upstage quota 의존 | 데모 흐름 단순, libreoffice 로 한국 시장 cover (per-IP / global cap 미도입 — spec-4 D-6) |
| S-12 | Config 관리 | `pydantic-settings` BaseSettings + `GET /api/v1/config` | 타입 안전 + 클라 한도 동기화 |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 3. 입력 형식 — DocumentSource 전략 패턴

업로드 파일을 Upstage Document Parse 입력 (PDF 또는 이미지) 으로 정규화.

```python
# backend/src/app/services/document_sources/base.py
class DocumentSource(Protocol):
    mime_type: str                       # 정규화 후 mime
    estimated_page_count: int | None     # 변환 전 추정 (HWP 는 None)

    async def validate_pre_conversion(self) -> None:
        """변환 전 검증. magic byte / 파일 크기 / 휴리스틱 page 추정"""
        ...

    async def to_parse_bytes(self) -> bytes:
        """변환 (필요 시) + Upstage Document Parse 입력 생성"""
        ...

    async def validate_post_conversion(self, parse_bytes: bytes) -> None:
        """변환 결과 정밀 검증 (page_count). PDF/이미지 = no-op, HWP/HWPX 만 실제 검증"""
        ...
```

### 구현체

| 구현 | 입력 | 변환 | 변환 전 page 추정 | MVP |
|---|---|---|---|---|
| `PdfSource` | `application/pdf` | 그대로 | `pypdf` 로 정확 추출 | 예 |
| `ImageSource` | `image/jpeg` / `png` / `tiff` / `heic` | 그대로 | 1 (단일 이미지) | 예 |
| `HwpSource` | `.hwp` / `.hwpx` | libreoffice headless → PDF | None — 파일 크기 휴리스틱만 | 예 |
| `DocxSource` | `.docx` | libreoffice headless → PDF | None — 파일 크기 휴리스틱 | stub (stretch) |

**Factory**: `detect_source(file)` 가 magic byte + 확장자로 적절한 구현 선택.

본 spec 의 `detect_source` (magic byte + 확장자, DocumentSource 인스턴스 선택) 와 spec-8 D-4 의 `_detect_source_kind` (확장자 기반 사전 422 검증) 는 *별개 함수*. 전자는 본격 변환 단계 진입 시 사용, 후자는 POST 핸들러 입구의 빠른 거부 게이트.

### 동시성 모델

모든 DocumentSource 구현은 async. `HwpSource` 는 `asyncio.create_subprocess_exec` 로 libreoffice 호출하여 event loop blocking 회피. 동시 libreoffice 프로세스 수는 `LIBREOFFICE_CONCURRENCY` semaphore (기본 2) 로 cap. 변환 cap 초과 시 SSE event `progress data: {"stage":"waiting", "reason":"format_conversion_queue"}` 발송.

**warm-up**: backend startup 시 dummy 변환 1회 → libreoffice daemon 상주로 첫 사용자 변환 latency 1~2s 유지. env `LIBREOFFICE_WARMUP=true`.

### HwpSource 휴리스틱

| 파일 크기 | `validate_pre_conversion` 동작 |
|---|---|
| ≤ 5MB | 통과 (100p 이내 안전 추정) |
| 5~10MB | 통과, `validate_post_conversion` 에서 정밀 page_count 검증 |
| > 10MB | 즉시 거부 — "10MB 초과 HWP 는 PDF 로 재업로드 부탁드립니다" |

수치 확정 (5MB / 10MB) 은 spec-7 §6.3. 환경변수 `HWP_PRE_VALIDATE_MAX_MB=10`, `HWP_POST_VALIDATE_THRESHOLD_MB=5`.

### Cache key

`sha256(원본 upload bytes)`. 형식이 다르면 다른 key (의도된 동작). 같은 사용자가 같은 파일 재업로드 시 cache hit.

---

## 4. 분석 흐름

### Mode A — 샘플 분석 직접 조회 (시연용)

prebake 된 샘플 분석 결과를 *업로드 없이* 직접 노출. 시연장 wifi / Upstage 호출과 무관하게 항상 작동.

```
GET /api/v1/samples
  → [{id, title, industry, prebaked_report_id}, ...]

GET /api/v1/reports/{prebaked_report_id}
  → 200 OK + 전체 분석 리포트 JSON (즉시)
```

평가단 시연 시나리오:
1. 메인 화면 → "샘플 분석 결과 보기" 카드 → 즉시 리포트 페이지 (Trust & Authority UI, 4단 비교 펼침, 위험 태그)
2. 평가단 "본인 PDF 도 되나요?" → Mode B 진입

### Mode B — 사용자 업로드 분석

#### Tier 1 — 캐시 hit (~100~500ms)

```
1. POST /api/v1/jobs (multipart)
2. backend: sha256(원본 bytes) 계산 (30MB max 시 ~0.3~0.5s)
3. SELECT report FROM cache_entries WHERE cache_key = ?
4. HIT → 200 OK + {status: "done", report: {...}} 즉시 반환
```

#### Tier 2 — 캐시 miss (~30s ~ 5분)

```
1. POST /api/v1/jobs (multipart) → cache miss
2. DocumentSource.validate_pre_conversion() → magic / 크기 / 휴리스틱 page
3. jobs row insert (status=queued)
4. asyncio.Queue 생성, TaskManager 가 등록
5. asyncio.create_task(run_pipeline(job_id, queue)) 즉시 spawn
6. 202 Accepted + {job_id} 반환

7. (병행) GET /api/v1/jobs/{job_id}/events 구독 (SSE)
   - sse-starlette EventSourceResponse 가 queue consume
   - 15s heartbeat 자동 발송
   - request.is_disconnected() polling → 끊김 시 task.cancel
```

### run_pipeline 의 stage

```
1. format_conversion      (HWP/HWPX/DOCX 만, libreoffice asyncio.subprocess)
2. validate_post_conversion (변환 결과 page_count 정밀 검증)
3. parsing                  (Upstage Document Parse, 10s~5분)
4. extracting               (Upstage Information Extract, topic_code 6개 스키마)
5. classifying              (Solar Pro 3 또는 Doc Classify, 조항 → topic_code)
6. retrieving               (Hybrid: rank-bm25 + Chroma + RRF, 조항별 top-k. Reranker 미도입 — spec-9 §4)
7. comparing                (Solar Pro 3 배치 1~2회로 비교 설명 생성)
8. assembling               (리포트 JSON 조립 + cache_entries / reports insert)
9. done                     (또는 error)
```

각 stage 시작 / 진행 / 완료 시 SSE event 발송:

```
event: stage     data: {"stage":"retrieving", "stage_label":"표준조항·판례·통계 매칭", "total_items": 20, "started_at": "...", "seq": 12}
event: progress  data: {"stage":"retrieving", "item_id":"clause_13", "item_label":"제13조 (해고)", "item_status":"running", "item_substep":"rerank", "items_done": 12, "items_total": 20, "seq": 28}
event: progress  data: {"stage":"retrieving", "item_id":"clause_13", "item_status":"done", "items_done": 13, "items_total": 20, "seq": 31}
event: done      data: {"job_id":"...", "report_id":"...", "seq": 42}
event: error     data: {"code":"upstage_5xx", "stage":"extracting", "item_id": null, "seq": 8}
```

이벤트 schema = Pydantic v2 모델. seq = jobs 테이블 컬럼 `last_event_seq` 의 monotonic counter — 재연결 시 Last-Event-ID 헤더와 비교해 누락 이벤트 catch-up.

UI 가 item 단위 progress (조항별 [v]/[~]/[ ] 표시 + substep 라벨) 를 그릴 수 있도록 `progress` event 는 다음 필드를 노출:

| 필드 | 의미 |
|---|---|
| `stage` | 현재 stage 코드 |
| `item_id` | 항목 식별자 (예: `clause_13`) — null 가능 (stage 자체 진행) |
| `item_label` | 사용자 표시 라벨 (예: `제13조 (해고)`) |
| `item_status` | `queued` / `running` / `done` / `failed` |
| `item_substep` | (선택) running 중 세부 도구 (`embedding` / `bm25` / `rerank`) — agent thought stream UX |
| `items_done` / `items_total` | 누적 완료 / 전체 (stage 헤더 progress bar 용) |

세부 schema 와 OpenAPI 표현은 spec-10.

### Proxy 호환성

sse-starlette 가 자동 헤더 설정: `Content-Type: text/event-stream`, `Cache-Control: no-cache`, `X-Accel-Buffering: no`, `Connection: keep-alive`. 15s heartbeat 자동 발송으로 Railway edge proxy 의 idle timeout (~100s) 안전 마진 확보.

---

## 4.1 단계 내 병렬 처리

본 아키텍처는 두 layer 의 동시성을 자연 지원. 단일 워커 + 전체 async + TaskManager dict[job_id, Task] 만으로 달성.

### Layer 1 — 사용자 / 분석 간 병렬

- 각 분석 = 독립 `asyncio.Task` + 독립 `asyncio.Queue` + 독립 SSE 채널
- TaskManager.tasks / .queues 가 job_id 단위 격리
- 한 사용자가 탭 N개로 N건 동시 분석 → N개 독립 SSE 채널
- cap 미도입 (spec-4 D-6 — Upstage quota 의존)

### Layer 3 — 단일 분석 내 stage 안의 조항 단위 병렬

| stage | 병렬 단위 | 동시성 cap |
|---|---|---|
| 3. parsing | Upstage Doc Parse 호출 1회 (전체 문서) | 호출 1회 (병렬 N/A) |
| 4. extracting | Upstage Info Extract 호출 1회 (전체 조항 한 번에) | 호출 1회 (병렬 N/A) |
| 5. classifying | Solar Pro 3 배치 1회 (모든 조항 한 번에) | 호출 1회 — 비용 절감 |
| **6. retrieving** | **조항 N개 동시 `asyncio.gather`** | `RETRIEVAL_CONCURRENCY=5` |
| 6.사전 embed | retrieving 진입 시 모든 조항 query 의 Upstage Embedding **batch=100 1회 호출** → vector dict | `UPSTAGE_EMBED_CONCURRENCY=1` |
| 6.단일 조항 내 | BM25 (local) + Dense (vector dict lookup, API 호출 아님) `asyncio.gather` | 2 |
| 7. comparing | Solar Pro 3 배치 1~2회 (조항 20개 / 배치) | 호출 1~2회 — 비용 절감 |

**stage 간은 본질적 직렬** (다음 stage 가 앞 결과 의존). **stage 내 조항 단위는 `asyncio.gather` 로 병렬**.

### 결합 시 시스템 부하 추정

- 단일 분석의 in-flight 외부 호출 = 최대 `5 retrieval × 1 (BM25 local + Dense lookup 모두 API 미호출, retrieving stage 의 외부 호출은 사전 embed batch 1회로 끝) ≈ 0` (retrieving 진입 시점 외부 호출 누적 0)
- 동시 50 가정 시 — retrieving stage 자체는 외부 호출 없음. parsing / extracting / classifying / comparing 의 Solar chat 5 cap 이 실효 상한
- 메모리 점유 (한 분석): 조항 50개 × 4096 dim 임베딩 (~800KB) + retrieved docs (~250KB) + LLM 응답 (~100KB) ≈ ~1.5MB
- 동시 50 가정 시 × 1.5MB = ~75MB. Railway free RAM 안전 (실측 traffic 은 위와 동일)

### UI 매핑

조항별 병렬은 SSE `progress` event 가 item 단위 정보를 노출하므로 UI 가 자연스럽게 표현 가능. 시각 디자인 reference: `demo/progress-mockup.html` (AI Elements `<Task>` 중첩 + 상단 progress 헤더 결합). 실제 컴포넌트 구현은 spec-13.

### partial failure 처리

`asyncio.gather(..., return_exceptions=True)` 로 1개 조항 실패해도 나머지 결과 보존. 실패 조항은 `progress event { item_status:"failed", error_code: ... }` 발송 후 리포트에서 해당 조항만 누락 표시. 세부 정책은 spec-7 / spec-8.

### 부분 실패 표현

- Information Extract 실패 → raw 조항 리스트만 유지, retrieving 단계 진입 시 `error` event 발송 후 가능한 stage 까지 진행
- Solar Pro 3 비교 단계 실패 → 표준조항·판례·통계 매칭 결과만 노출, 자연어 비교 설명 누락 표시
- Document Parse 실패 → 전체 fail, retry 1회 (5s 후), 재실패 시 사용자에 안내

---

## 5. 동시성 / 자원 한도

| 항목 | 한도 | 강제 위치 |
|---|---|---|
| `MAX_UPLOAD_MB` | 30 | FastAPI multipart 스트림 차단 |
| `MAX_PAGES` | 100 | DocumentSource (pre + post conversion 두 단계) |
| `LIBREOFFICE_CONCURRENCY` | 2 | asyncio.Semaphore, HWP/HWPX/DOCX 변환 동시 cap |
| `RETRIEVAL_CONCURRENCY` | 5 | 단일 분석 내 조항별 retrieving asyncio.gather cap (spec-9 §5) |
| `UPSTAGE_PARSE_CONCURRENCY` | 1 | Tier 0 1 RPS 보호 (spec-7 §4.2) |
| `UPSTAGE_EXTRACT_CONCURRENCY` | 2 | spec-7 §4.2 |
| `UPSTAGE_CLASSIFY_CONCURRENCY` | 2 | spec-7 §4.2 |
| `UPSTAGE_CHAT_CONCURRENCY` | 5 | Solar Pro 3 chat 동시 cap |
| `UPSTAGE_EMBED_CONCURRENCY` | 1 | batch 호출 패턴 (spec-7 §4.4) |
| `RRF_K` | 60 | Reciprocal Rank Fusion 의 k (spec-9 §4.3) |
| `RRF_MIN_SCORE` | 0.01 | RRF 후 미가용 처리 임계 (plan 실측 tuning, spec-9 §4.4) |
| Upstage Document Parse | 1 RPS (Tier 0, throughput 기준) | `UPSTAGE_PARSE_CONCURRENCY=1` 으로 직렬화 |
| `JOB_RETENTION_DAYS` | 7 | startup 시 cleanup |
| Frontend 동시 SSE 구독 | 5~10 (브라우저 HTTP/2 multiplexing 활용) | 클라 측 (spec-12) |

**탭 구조**: 사용자가 동시 여러 분석 진행. localStorage 에 `active_jobs[]` 저장. 새로고침 시 `GET /api/v1/jobs/{id}` 로 catch-up. 서버는 anon 모델이라 사용자별 목록 보관 안 함.

**대기 표시**: Upstage 1 RPS 직렬화로 뒤 작업이 대기할 때, queue 위치를 SSE `progress` event 로 전달:

```
event: progress  data: {"stage":"waiting", "queue_position": 2}
```

---

## 6. 외부 의존성 + 실패 모드

| 의존성 | 정상 latency | 실패 모드 | 대응 |
|---|---|---|---|
| Upstage Document Parse (동기) | 10s~5분 (5p~100p) | 5xx / timeout / 1 RPS 초과 | 1회 retry (5s 후), 재실패 시 fail-fast (spec-7 §5) |
| Upstage Information Extract | 5~15s | 5xx / schema mismatch | 1회 retry, schema_mismatch 도 fail-fast |
| Upstage Doc Classify (대체로 Solar Pro 3 사용) | 5~10s | 분류 실패 | spec-8 가 Solar chat 통합 결정. 어느 쪽이든 fail-fast |
| Upstage Solar Pro 3 (JSON mode) | 5~15s | JSON 파싱 실패 / timeout | 1회 retry, 재실패 시 fail-fast |
| Upstage Solar Embedding | 1~3s (batch 100) | 5xx | 1회 retry, 재실패 시 fail-fast |
| libreoffice | 1~10s (warm-up 후) | 변환 실패 | 사용자에 "HWP 변환 실패, PDF 로 재시도" 안내 |
| SQLite | <10ms | 파일 손상 | 시드 스크립트 재실행 (1분) |
| Chroma | <100ms | 인덱스 손상 | 시드 스크립트 재구축 (Solar Embedding 재호출, 5~10분) |
| Volume | - | full | 7일 retention cleanup, 운영자 수동 정리 |
| Railway edge proxy (SSE) | <100ms | 일부 사설 프록시 (회사 wifi) 가 SSE buffer | sse-starlette 자동 헤더 + 15s heartbeat. 사용자 측 폐쇄망은 시연 범위 외 |
| Railway SIGTERM (deploy / OOM / healthcheck) | grace 30s, 그 후 SIGKILL | in-flight task 잘림 | TaskManager.shutdown 가 in-flight task `.cancel()` + jobs row `status=cancelled` 마크. 사용자 재업로드 안내. Upstage 호출 도중 cancel 시 비용 결제됨 (우리 손실, 무시) |
| 시연장 wifi | - | 외부 호출 전체 실패 | Mode A (샘플 직접 조회) 로 시연 가능 (외부 호출 0) |

**원본 PDF 폐기 정책**: 분석 완료·실패 어느 경우든 in-memory bytes 명시 폐기. 캐시에는 cache_key + Document Parse 결과 (PII 마스킹 후) + 분석 리포트만 저장. 원본 파일은 디스크 미저장.

---

## 7. 배포 환경

### Backend — Railway

- 이미지: `python:3.12-slim` + `apt install libreoffice-core libreoffice-writer`
- 의존성: `uv` lock 기반 (`uv.lock` 커밋)
- Volume: `/data` 1GB (SQLite + Chroma + 시드 fixture)
- Healthcheck: `GET /healthz` → 200 OK
- 워커: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
- 도메인: 무료 `*.up.railway.app`
- 자동 deploy: main push (GitHub 연결)

### Frontend — Vercel

- Framework Preset: Vite
- Build: `pnpm gen:types && pnpm build` (gen:types 가 `backend/openapi.json` 을 읽어 TS 생성)
- 환경변수: `VITE_API_BASE_URL` (Railway URL)
- 도메인: 무료 `*.vercel.app`
- PR preview 자동

### CI (GitHub Actions, 최소)

- backend: `ruff` + `mypy --strict` + `pytest` + `scripts/export_openapi.py && git diff --exit-code backend/openapi.json` (drift 검증)
- frontend: `eslint` + `tsc --noEmit` + `vitest`
- 빌드 / deploy 자동 트리거는 PaaS 가 담당

(상세 CI matrix 와 coverage 목표는 spec-16)

### 시연 운영 규약

- 시연일 D-3 부터 Railway dashboard 의 auto-deploy off. main push 가 자동 deploy 트리거 안 되도록.
- 긴급 hotfix 만 manual deploy.
- 시연 직전 1시간 안에 deploy 금지.

---

## 7.bis 로컬 dev 환경

두 터미널 수동 실행.

```
# Terminal 1 — Backend
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
pnpm install
pnpm gen:types   # backend/openapi.json → src/api/types.ts
pnpm dev         # http://localhost:5173
```

### OpenAPI schema 동기화

- Backend pre-commit hook 이 `.py` 변경 시 `backend/openapi.json` 자동 export + git stage
- Frontend `pnpm gen:types` 는 같은 레포의 `backend/openapi.json` 직접 참조 → backend 부팅 무관
- CI 가 schema export 결과와 commit 된 파일 diff 검사 → drift 시 fail
- Vercel build 도 같은 흐름 → backend 부팅 불필요

### SSE event schema 동기화

- Pydantic v2 모델 (`StageEvent`, `ProgressEvent`, `DoneEvent`, `ErrorEvent`, `CancelledEvent`) 정의 (spec-10 §5.1)
- OpenAPI 가 SSE event 표현 약함 → `backend/scripts/export_sse_schema.py` 가 Pydantic → JSON Schema 변환 → `backend/sse_schema.json` git 커밋
- Frontend `pnpm gen:sse` 가 `json-schema-to-typescript` 로 `frontend/src/api/events.ts` 생성 (spec-10 D-2)
- CI drift 검증: `python backend/scripts/export_sse_schema.py && git diff --exit-code backend/sse_schema.json`

---

## 8. 환경변수

### Backend (`pydantic-settings`)

| 변수 | 기본값 | 설명 |
|---|---|---|
| `UPSTAGE_API_KEY` | (필수) | Upstage Console 발급 |
| `DATABASE_URL` | `sqlite+aiosqlite:///data/cm.db` | SQLite async |
| `CHROMA_PERSIST_DIR` | `data/chroma` | Vector DB |
| `CORS_ORIGINS` | `http://localhost:5173` | comma-sep |
| `LOG_LEVEL` | `INFO` | |
| `MAX_UPLOAD_MB` | `30` | |
| `MAX_PAGES` | `100` | |
| `LIBREOFFICE_CONCURRENCY` | `2` | 동시 변환 cap |
| `ADMIN_TOKEN` | (미설정 시 admin endpoint 비활성, 401) | 32 char 무작위, Railway 환경변수 (spec-14 §7) |
| `LAWSEARCH_API_KEY` | (선택) | 법제처 OpenAPI 인증키. spec-15 §8.3 경로 A 사용 시 (작업 시점만, 런타임 무관) |
| `LIBREOFFICE_TIMEOUT_SEC` | `60` | subprocess timeout (spec-7 §6.1) |
| `HWP_PRE_VALIDATE_MAX_MB` | `10` | HwpSource pre-validate 거부 임계 (spec-7 §6.3) |
| `HWP_POST_VALIDATE_THRESHOLD_MB` | `5` | post-validate 트리거 임계 (spec-7 §6.3) |
| `RETRIEVAL_CONCURRENCY` | `5` | 조항별 retrieving asyncio.gather cap (spec-9 §5) |
| `UPSTAGE_PARSE_CONCURRENCY` | `1` | Tier 0 1 RPS 보호 (spec-7 §4.2) |
| `UPSTAGE_EXTRACT_CONCURRENCY` | `2` | spec-7 §4.2 |
| `UPSTAGE_CLASSIFY_CONCURRENCY` | `2` | spec-7 §4.2 |
| `UPSTAGE_CHAT_CONCURRENCY` | `5` | Solar Pro 3 chat 동시 cap |
| `UPSTAGE_EMBED_CONCURRENCY` | `1` | batch 호출 패턴 (spec-7 §4.4) |
| `RRF_K` | `60` | Reciprocal Rank Fusion k (spec-9 §4.3) |
| `RRF_MIN_SCORE` | `0.01` | RRF 후 미가용 처리 임계 (plan 실측 tuning, spec-9 §4.4) |
| `COMPARE_SEED` | `42` | Solar chat 결정성 seed (지원 시) |
| `SOLAR_SEED_SUPPORTED` | `false` | Solar chat seed 인자 지원 여부 (실측 후 true) |
| `JOB_RETENTION_DAYS` | `7` | |
| `LIBREOFFICE_WARMUP` | `true` | startup dummy 변환 (best-effort) |
| `SEED_ON_BOOT` | `false` | reference 데이터 적재 |
| `PREBAKE_ON_BOOT` | `false` | 샘플 PDF 사전 분석 |

### Frontend (Vite)

| 변수 | 설명 |
|---|---|
| `VITE_API_BASE_URL` | Backend URL |

런타임 한도 (`MAX_UPLOAD_MB`, `MAX_PAGES`, `SUPPORTED_FORMATS`) 는 `GET /api/v1/config` 로 backend 에서 일괄 노출. Frontend 가 build 시 backend 한도를 알 필요 없음.

### `.env` 정책

- 로컬: `backend/.env` (gitignore), `frontend/.env.local` (gitignore)
- 커밋 대상: `.env.example` 만 (키 이름 + 더미값)
- CI: GitHub Actions secrets → env injection
- Prod: Railway dashboard / Vercel dashboard

---

## 9. 시드 / Prebake

### 시드 (`backend/scripts/seed_reference.py`)

- 표준조항 / 판례 / 업종 통계 / topic_codes 를 reference 데이터로 DB 적재
- 입력: `backend/seed/*.json` (spec-15 가 생성)
- 동작: alembic upgrade head → 모든 fixture UPSERT
- 멱등: 여러 번 실행해도 안전
- 트리거: `SEED_ON_BOOT=true` (lifespan startup) 또는 수동 `uv run python scripts/seed_reference.py`

### Prebake (`backend/scripts/prebake_samples.py`)

- 데모용 샘플 PDF **3건** (정상/주의/위법, spec-15 D-5) 을 실제 Upstage 파이프라인으로 분석 → `reports` 와 `cache_entries` 두 곳에 적재. spec-15 §10.5.2 의 narrative verify iterative 회로 책임은 spec-15 측 (HTML 수정 → re-prebake)
- 입력: `backend/seed/sample_pdfs/*.pdf` + 동일 폴더의 `samples.yaml` (id / title / industry / contract_type / description / risk_tier / prebaked_report_id 매핑)
- 출력:
  - `samples` 테이블 (id, title, industry, description, prebaked_report_id) — Mode A 의 진입점
  - `reports` row 3건 (실제 분석 결과) — Mode A 가 직접 조회 + `samples.prebaked_report_id` 와 1:1 매칭
  - `cache_entries` (sha256(원본 bytes) → report) — 같은 PDF 업로드 시 Tier 1 hit 보조
- 비용: ~$0.50~$1 (1회), Upstage 무료 크레딧 안에서 무료
- 멱등: 같은 sha256 = 중복 insert 없음
- 트리거: `PREBAKE_ON_BOOT=true` 또는 데모 직전 수동

### seed JSON 검증 룰 (prebake 진입 시, spec-15 §11.3)

`backend/seed/{standard_clauses,precedents,stats}.json` 적재 전 6 룰 검증. 미통과 row 는 제외 + WARN log (abort 아님):

1. JSON parse 성공 (실패 시 prebake abort)
2. 공통 필드 NOT NULL (`id` / `source_type` / `source_url` / `source_title` / `source_published_at` / `source_locator`)
3. dimension 매핑이 spec-15 §4 의 10 dimension enum 안 (`dimension_keys` list 또는 `dimension_key` 단수)
4. `source_type` ∈ {`standard`, `case`, `stat`}
5. `source_url` 의 host suffix 가 `.go.kr` 또는 `.or.kr`
6. `source_published_at` ISO8601 파싱 가능

배포 직후 1회 실행 → 환경변수를 false 로 토글. 시연 직전 추가 prebake 가 필요하면 수동.

**Mode A 의 주 목적**: 시연 안정성. Tier 1 cache hit 보조는 부수 효과.

---

## 10. 보안 / 개인정보

| 영역 | 정책 |
|---|---|
| 인증 | 없음 (익명) |
| Origin 검증 | POST 3종 (`/api/v1/jobs`, `/api/v1/jobs/{id}/cancel`, `/api/v1/jobs/{id}/opt-in`) 의 Origin/Referer 가 CORS_ORIGINS prefix 와 일치하지 않으면 403 (`verify_origin` dependency, spec-10 §10.2) |
| Upload Content-Type | PDF / 이미지 / HWP / HWPX 화이트리스트 + magic byte 검증 |
| PII 마스킹 | 분석 결과 저장 전 주민번호·계좌·연락처·이름 일부 redact (spec-5 의 핵심) |
| 원본 PDF | 디스크 미저장, 분석 후 in-memory bytes 폐기 |
| IP 저장 | 저장 안 함 (spec-4 D-6 — IP 관련 컬럼·해싱·SALT 모두 제거). 시연 timeframe abuse 방지는 Upstage quota 의존 |
| 시크릿 | env only, `Settings.__repr__` 마스킹 |
| TLS | Railway / Vercel 자동 HTTPS |
| 시간대 | 서버 UTC, DB UTC, 클라 사용자 로컬 |

세부 마스킹 룰과 PII 정의는 spec-5.

---

## 11. 향후 확장 경로 (해커톤 미구현, 인터페이스만 유지)

| 항목 | 현재 | 확장 시 swap |
|---|---|---|
| 단일 워커 in-process queue | asyncio.Queue + TaskManager | Redis Streams + Arq, `--workers N` |
| 단일 backend 컨테이너 | Railway 1대 | docker-compose 또는 k8s, worker / api 분리 |
| libreoffice 변환 부담 | 같은 컨테이너 (asyncio.subprocess) | 변환 전용 마이크로서비스 (HTTP). `HwpSource.to_parse_bytes()` 내부만 swap |
| Document Parse Sync | 단일 호출 (1 RPS) | Async API + polling (2 RPS, PPM 4배). `upstage/parse.py` 의 함수 표면 유지하고 내부 swap |
| SQLite | 단일 파일 | Postgres + pgvector (Chroma 통합) |
| Reranker | 미도입 (spec-9 §4 BM25 + Dense → RRF 단일) | Upstage Reranker API 채택 (endpoint 안정화 시) 또는 sentence-transformers 자체 호스팅 |
| 한국어 형태소 분석 | BM25 토큰화 = 공백 + char-bigram 휴리스틱 (spec-9 §4.2) | Mecab / Khaiii 도입 — 자료 규모 확대 시 retrieval 정확도 미달 발생하면 별도 spec |
| 인증 | 익명 | Magic link → 결제 ID 매핑 |
| 알림 | 없음 | 분석 완료 시 이메일 / 카카오톡 webhook |
| 재기동 시 job loss | cancel + 사용자 재업로드 | 진행 stage 별 checkpoint (jobs 테이블) → 재개 |

인터페이스 (`DocumentSource`, `TaskManager`, jobs 테이블 source-of-truth) 가 추상화 layer 라 swap 비용 작음.

---

## 12. plan 단계 실측 체크리스트

spec-1 단계에서 검증 못한 가정. 첫 plan 실행 시 확인 후 결과를 본 spec 의 미주에 기록.

```
[ ] Railway 배포 직후 curl 로 SSE chunk 즉시 도착 (buffering 안 됨)
    $ curl -N https://<backend>/api/v1/jobs/test/events
[ ] SSE 5분 idle 시 sse-starlette heartbeat 가 실제 발송되는지
[ ] Railway 의 ProxyHeadersMiddleware 적용 후 X-Forwarded-For 가 클라이언트 IP 로 정확히 set
[ ] libreoffice headless 가 Railway 컨테이너에서 정상 동작 (HWP / HWPX 둘 다)
[ ] libreoffice warm-up 후 첫 사용자 변환 latency
[ ] 100p PDF Document Parse 실제 latency
[ ] Tier 1 30MB 파일 sha256 + DB query 실제 latency (목표 < 500ms)
[ ] 평가장 wifi 에서 SSE 안정성 (시연 리허설)
```

---

## 13. 의존 spec / 다음 작업

### 본 spec 가 닫지 않은 결정 (다른 spec 으로 위임)

| 위임 대상 | 항목 |
|---|---|
| spec-3 (data-model) | jobs / cache_entries / reports / samples / daily_usage 테이블 컬럼 정의, 인덱스, retention 쿼리 |
| spec-4 (cache-strategy) | Tier 1 / Tier 2 분기 세부, cache_entries 의 invalidation 정책 |
| spec-5 (pii-masking) | PII 마스킹 룰, regex 패턴, 보존 정책 |
| spec-6 (domain-schema) | StandardClause / PrecedentClause / IndustryStats 의 필드 정의, topic_code 분류 체계, 시드 fixture 형식 |
| spec-7 (upstage-integration) | DocumentSource 구현 세부, Upstage 호출 retry / timeout / rate-limit semaphore, libreoffice subprocess 호출, HwpSource 휴리스틱 수치, 각 Upstage API 의 정확한 동시 호출 한도 확인 + backend semaphore fine-tune, 조항 간 asyncio.gather 의 partial failure 처리 (`return_exceptions=True` 로 나머지 결과 보존) |
| spec-8 (pipeline-orchestration) | run_pipeline 의 stage 별 함수 분리, 부분 실패 핸들링, 이벤트 schema, retry / backoff 정책 |
| spec-9 (comparison-engine) | RAG 알고리즘 세부 (BM25 / Dense / RRF / Reranker / Parent-Child chunking, query rewriting 옵션 도입 여부), 비교 프롬프트 설계 |
| spec-10 (api-contract) | REST endpoint 정의, SSE event Pydantic 모델, OpenAPI 응답 schema, ProblemDetails 모델, Mode A endpoint (samples / reports) |
| spec-11 (design-system) | shadcn 컴포넌트 셋, Tailwind 토큰, 타이포그래피 |
| spec-12 (frontend-architecture) | Vite 구조, openapi-fetch 클라이언트, `useEventSource` 훅, localStorage `active_jobs` 관리, 탭 사이드바, Mode A / Mode B 진입 분기 |
| spec-13 (ui-interactions) | 위험 태그 → 4단 비교 펼침, SSE event → UI 매핑, AI Elements `<Task>` 중첩 + 상단 progress 헤더 결합 (시각 reference: `demo/progress-mockup.html`), 샘플 카드 vs 업로드 카드, 조항별 병렬 진행 표시 (substep 라벨) |
| spec-14 (observability) | 로깅 라이브러리, 에러 추적, 메트릭, 시크릿 rotation |
| spec-15 (domain-knowledge) | 표준근로계약서 3종 (정규직/기간제/단시간) PDF 변환·조항 분리, 법제처 (OpenAPI 또는 웹사이트) 판례 수집, 공공기관 dataset 통계 수기 입력 |
| spec-16 (dev / test 전략, 신규) | TDD 흐름, ruff / mypy / pytest / vitest / playwright 셋업, coverage 목표, pre-commit, CI 매트릭스 |

### 본 spec 의 확정 사항 (다른 spec 의 전제)

- 단일 워커 + 단일 컨테이너 + 단일 SQLite 파일 + 단일 Chroma persist_dir
- SSE 채널 = source-of-truth 아님 (jobs 테이블이 source-of-truth, SSE 는 push 채널)
- 모든 외부 호출은 async httpx 또는 openai SDK
- 인증 없음, 익명 job_id 만으로 분석 식별
- DocumentSource 전략 패턴 layer 존재 (two-phase validate)
- TaskManager + lifespan graceful shutdown (Railway SIGTERM 30s grace 가정)
- Mode A (샘플 직접 조회) 와 Mode B (업로드 분석) 두 진입점
- OpenAPI schema git 커밋 + pre-commit drift 검증

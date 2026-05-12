# Spec 8 — Pipeline Orchestration

계약돋보기 backend 의 분석 pipeline orchestration layer 의 단일 진실 공급원. spec-1 S-9 (asyncio.create_task + lifespan TaskManager), S-11 (sse-starlette), spec-4 §3.2 (Tier 2 miss 시 task 생성), spec-7 D-4 (모든 stage fail-fast) 의 outer skeleton 안쪽 — `run_pipeline` 본체와 그 부수효과 (stage transition / SSE 전달 / task lifecycle / tmp 파일 / opt-in 대기 / prebake 공유) — 를 코드 흐름으로 닫는다.

본 spec 가 닫는 범위:
- `run_pipeline` 의 분해 / 실행 흐름 (단일 async 함수 + helper)
- 분석 stage 들의 *순수 분석* 함수 (`analyze_to_clean_report`) 와 *event 발송 래퍼* (`_analyze_with_stage_events`) 분리 — prebake script 와의 공유
- stage transition + SSE event 전달 메커니즘 (in-memory pub/sub + DB-first commit → publish + subscribe-before-read + seq dedup)
- `last_event_seq` 의 atomic 증가 패턴 (SQLite RETURNING)
- TaskManager 구조 (`dict[job_id, Task]` + done callback)
- 사용자 cancel / SIGTERM graceful shutdown / uncaught exception
- 재진입(resume) 없음 정책
- `tmp_path` lifecycle (POST 핸들러 try/finally + `_stream_and_hash` 내부 안전판 + pipeline finally + `tempfile.TemporaryDirectory` + lifespan startup 안전판)
- source 종류 판별 (`_detect_source_kind` 확장자 기반)
- opt-in 모달 대기 메모리 store + 30분 timeout sweeper
- opt_in=true 시 redact-then-insert 트랜잭션 (`UPDATE jobs` 먼저 → `INSERT reports` → `INSERT OR IGNORE cache_entries`) — dangling 0 보장 순서
- `OptInStore` = 미결정 결과의 source-of-truth + `GET /result` 응답 매트릭스 + 410 Gone 조건
- async engine pool 정책 (pool_size=1 + max_overflow=0)
- SSE slow consumer 회복 (QueueFull 시 EOF sentinel force-disconnect)

위임 (본 spec 가 닫지 않는 범위):
- 각 stage 의 Upstage 호출 본체, retry / timeout / cap, error_code 매핑 → spec-7
- RAG 알고리즘 (BM25 + Dense + RRF + Reranker), 비교 prompt 설계 → spec-9
- POST /jobs / SSE event / POST /opt-in / cancel endpoint / GET /result 의 정확 Pydantic schema, HTTP status, RFC 7807 ProblemDetails → spec-10
- PII 마스킹 룰 본체, `redact_report` / `pre_mask_for_external` / `restore_for_live` / `mask_for_db` 정의 → spec-5
- cache lookup / Tier 1 hit 분기 / sha256 stream-to-disk → spec-4
- 4 테이블 컬럼 정의 / retention SQL → spec-3
- 화면 측 SSE 소비, opt-in 모달 dismiss hook, cancel UI → spec-13
- log retention, 호출 비용 dashboard → spec-14

선행 spec 보정 필요 (본 spec 의 결정이 trigger):
- spec-4 §3.2: "pipeline 완료 시 reports + cache_entries 즉시 insert" 의 영속 시점을 opt_in=true 핸들러 (본 spec §7) 로 이동. "Tier 2 완료 3-statement 트랜잭션" 표현을 "pipeline 완료 시 jobs UPDATE done + 메모리 store put. reports / cache_entries 는 opt_in=true 시 insert (spec-8 §7)" 로 갱신.
- spec-4 §10.2 위임 표: spec-8 행에 "reports / cache_entries 의 영속 시점 = opt_in=true 핸들러" 1행 추가.
- spec-5 §4.2 호출 site 표: "live 응답 path — `restore_report_for_live` walker" 1행 추가. spec-8 §4.2 이 호출 site.
- spec-1 §7 Procfile: Railway start command 의 `--workers 1` 강제 1행. workers > 1 시 SSE in-memory pub/sub (본 spec §3.1) 깨짐.
- spec-1 §3.3 source 분기: source 판별 위치 = 본 spec `_detect_source_kind` 명시.

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | pipeline 분해 / 실행 흐름 | **단일 `async def run_pipeline()` + 순차 await + helper**. stage 추상화 (Stage class / Pipeline orchestrator / async generator) 미도입. stage 진입 / 종료 부수효과 (`jobs.current_stage` UPDATE + `last_event_seq+1` + SSE publish) 는 `_enter_stage()` helper 로 추출. error 분기는 try/except 3단 (CancelledError / UpstageError / Exception). **분석 stage 들은 `analyze_to_clean_report` (순수) 와 `_analyze_with_stage_events` (event 발송 래퍼) 로 분리 — prebake script 가 순수 함수 재사용** |
| D-2 | stage transition + SSE 전달 메커니즘 | **(a) in-memory pub/sub** — lifespan singleton `SsePublisher` 가 `dict[job_id, list[asyncio.Queue]]` 보유. SSE GET 이 connect 시 **subscribe → DB read → catch-up event 발송 → live queue pull (`event.seq > catchup_seq` 만 yield, dedup)**. **(b) DB-first 순서** — `UPDATE jobs SET current_stage=?, last_event_seq=last_event_seq+1 RETURNING last_event_seq` 단일 statement (SQLite 3.35+ RETURNING) → commit → publish. **(c) slow consumer 회복** — `queue.put_nowait()` QueueFull 시 EOF sentinel push → SSE handler stream close → 클라 자동 reconnect → catch-up 으로 회복. **(d) 단일 워커 강제** — uvicorn `--workers 1` (spec-1 §7 보정). multi-worker 시 in-memory pub/sub 깨짐 |
| D-3 | TaskManager + cancel + shutdown | `dict[job_id, asyncio.Task]` strong ref + done callback 으로 자동 unregister. 사용자 cancel = `POST /api/v1/jobs/{id}/cancel` 가 `task.cancel()` 호출 (jobs 마킹은 pipeline 안 except 분기). SIGTERM = lifespan teardown 이 모든 task cancel + 5s grace + force exit. uncaught exception 은 try/except 3단으로 잡고, 마지막 안전판으로 done callback 의 `task.exception()` 검사 (logger only, DB 마킹은 retention 안전판 의존). **재진입(resume) 없음** — process 가 죽으면 in-flight 는 다음 부팅 retention (1) 이 cancelled 마킹, 사용자 "재업로드" 안내. **`_mark_cancelled` WHERE `status IN ('queued','running')`** — cancel-before-running 도 cover. `_transition_running` rowcount=0 시 RuntimeError (asyncio CancelledError 시맨틱 오용 회피) |
| D-4 | tmp_path lifecycle + source 판별 | (i) **parse 까지만 디스크, 이후 메모리** — 원본 tmp_path + format_conversion 결과 PDF 만 디스크 (spec-7 의 `file_path: Path` 시그니처 정합). parse 결과 text 부터는 메모리. (ii) **cleanup 책임 4단** — `_stream_and_hash` 내부 except (부분 작성 보장) + POST 핸들러 try/finally (lookup / register 실패 cover) + pipeline finally (정상 / 예외 / cancel cover) + `TemporaryDirectory` 자동 + lifespan startup 안전판. (iii) **위치** = `UPLOAD_TMP_DIR=/tmp/cm-uploads`. 변환 디렉토리는 동일 mount point 의 `TemporaryDirectory`. (iv) **source 판별** = `_detect_source_kind(filename)` 확장자 기반 (`.pdf` / `.hwp` / `.hwpx` / `.docx` / `.png` / `.jpg` / `.jpeg`). UNKNOWN 은 POST /jobs 핸들러 사전 422 거부. 거짓 확장자는 fail-fast (Doc Parse 실패 → upstage_parse_failed 응답) 수용 |
| D-5 | opt-in store + 30분 timeout + redact-then-insert + GET /result invariant | (i) **메모리 store** = `dict[job_id, PendingOptIn]` singleton, strong ref. (ii) **pipeline 완료 시** = jobs done 마킹 + memory put + SSE done event. reports / cache_entries INSERT 안 함 (spec-5 §6.1 디폴트 폐기 정합 — spec-4 §3.2 보정 trigger). seq 발급은 `UPDATE ... RETURNING last_event_seq` 단일 statement. (iii) **opt_in=true 트랜잭션** = `UPDATE jobs` 먼저 (rowcount=0 시 short-circuit) → `INSERT reports` → `INSERT OR IGNORE cache_entries` — 단일 트랜잭션, dangling 0 보장. (iv) **opt_in=false** = jobs UPDATE first-write-wins + store evict, idempotent. (v) **30분 timeout** = 글로벌 sweeper task (60s 주기, lifespan task). (vi) **GET /result invariant** = `OptInStore[job_id]` 가 미결정 결과 source-of-truth. `jobs.report_id IS NOT NULL` → DB reports / `OptInStore` exists → live restore / 둘 다 없음 → 410 Gone. (vii) **`restore_report_for_live` walker helper** — ReportResponse 의 commentary / clauses[].commentary_text / clauses[].source_text 의 placeholder 를 IE 실제 값으로 복원 (spec-5 §4.2 호출 site 보정 trigger) |
| D-6 | async engine pool | **pool_size=1 + max_overflow=0**. 단일 워커 (spec-1 S-9) + WAL (spec-3 D-8) + SQLite 자체의 single-writer 직렬화와 자연 align. PRAGMA hook 첫 connect 1회만 발동 (pool 재사용). _enter_stage / opt-in POST / SSE catch-up 의 DB touch < 1ms 라 동시 30 task 의 worst-case 합산 30ms 무시 가능 |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션 + grill 6 라운드 기록에 보존. 본 문서는 결과만.

---

## 2. run_pipeline 구조 (D-1)

### 2.1 함수 표면

`backend/src/app/services/pipeline.py`:

```python
# 의존: asyncio, sqlmodel, pathlib, tempfile, datetime
# 의존 spec: spec-3 Job/Report/CacheEntry, spec-4 cache_key, spec-7 upstage.*, spec-5 redact_*

async def run_pipeline(
    job_id: str,
    tmp_path: Path,
    cache_key: str,
    deps: PipelineDeps,
) -> None:
    """Tier 2 miss 의 background task entry point. spec-4 §3.2 의 POST /jobs 핸들러가 호출.

    종료 경로 = (정상 / CancelledError / UpstageError / Exception) 4가지.
    어떤 경로로 끝나도 (1) jobs row terminal state 도달, (2) tmp_path unlink, (3) SSE 적절 event publish 보장.
    """
    current_stage = JobStage.QUEUED
    try:
        await _transition_running(deps, job_id)

        current_stage = JobStage.FORMAT_CONVERSION
        await _enter_stage(deps, job_id, current_stage)
        with tempfile.TemporaryDirectory(prefix="cm-conv-", dir=settings.upload_tmp_dir) as conv_dir:
            pdf_path = await _convert_if_needed(tmp_path, Path(conv_dir))
            # stage 2~7 진입 event 발송 래퍼. AnalysisResult { report, parties } 반환 (spec-9 §7.4).
            analysis = await _analyze_with_stage_events(deps, job_id, pdf_path)

        # === pipeline 완료. spec-5 §6.1 디폴트 폐기 → 메모리 store put ===
        await _complete_pipeline_pending_optin(deps, job_id, cache_key, analysis)

    except asyncio.CancelledError:
        await _mark_cancelled(deps, job_id)
        new_seq = await _bump_seq(deps, job_id)
        await deps.publisher.publish(job_id, CancelledEvent(seq=new_seq))
        await deps.publisher.close(job_id)
        raise  # asyncio 룰: CancelledError 는 re-raise
    except NoClausesError as e:
        # spec-9 §10 — IE/dim 매핑 통과 카드 0개. RFC 7807 `analysis_no_clauses` (spec-10 §9.4).
        await _fail_stage(deps, job_id, "analysis_no_clauses", str(e))
        new_seq = await _bump_seq(deps, job_id)
        await deps.publisher.publish(job_id, ErrorEvent(seq=new_seq, code="analysis_no_clauses", message=str(e)))
        await deps.publisher.close(job_id)
    except UpstageError as e:
        await _fail_stage(deps, job_id, e.error_code, str(e))
        new_seq = await _bump_seq(deps, job_id)
        await deps.publisher.publish(job_id, ErrorEvent(seq=new_seq, code=e.error_code, message=str(e)))
        await deps.publisher.close(job_id)
    except Exception as e:  # noqa: BLE001
        logger.exception("unexpected pipeline failure", extra={"job_id": job_id, "stage": current_stage.value})
        await _fail_stage(deps, job_id, "internal_error", "내부 오류")
        new_seq = await _bump_seq(deps, job_id)
        await deps.publisher.publish(job_id, ErrorEvent(seq=new_seq, code="internal_error", message="내부 오류"))
        await deps.publisher.close(job_id)
    finally:
        tmp_path.unlink(missing_ok=True)
```

### 2.2 분석 stage 분리 — `analyze_to_clean_report` / `_analyze_with_stage_events`

`backend/src/app/services/analysis_steps.py`:

```python
@dataclass(frozen=True)
class AnalysisResult:
    """spec-9 §7.4 contract — analyze_to_clean_report 의 산출.

    report 는 placeholder 형태 (Solar 응답 그대로 = `[PERSON_1]` / `[ADDRESS_1]`).
    parties 는 placeholder ↔ IE 실제값 mapping — spec-8 PendingOptIn.parties 의 source.
    """
    report: ReportResponse
    parties: dict[str, str]


async def analyze_to_clean_report(
    clients: UpstageClients,
    pdf_path: Path,
) -> AnalysisResult:
    """jobs/SSE/store 부수효과 없는 순수 분석 흐름.

    run_pipeline (production) 과 prebake script (seed) 둘 다 호출.

    classifying stage 의 의미 = spec-9 D-1 — IE 추출 조항을 dimension 매핑 (10 dimension 중 N개).
    매핑 통과 카드가 0건이면 `NoClausesError` raise (spec-9 §10).
    """
    parse_result = await upstage.parse(clients, pdf_path)
    masked_text, parties = pre_mask_for_external(parse_result.text, parties=None)  # IE 송신용 (parties 미정)
    extract_result = await upstage.extract(clients, masked_text, ContractSchema)
    # IE 결과의 parties (이름/주소) → enumerated placeholder mapping 누적
    parties = _merge_parties_mapping(extract_result.parties)
    cards = await _classify_dimensions(clients, extract_result, parties)  # spec-9 §3.x dimension 매핑
    if not cards:
        raise NoClausesError("분석 가능한 조항을 찾지 못했습니다")
    retrieved = await _run_retrieving(clients, cards)
    compared = await _run_comparing(clients, cards, retrieved, parties)
    report = assemble_report(extract_result.clauses, cards, retrieved, compared)
    return AnalysisResult(report=report, parties=parties)
```

production path 의 event 발송 래퍼:

```python
async def _analyze_with_stage_events(
    deps: PipelineDeps,
    job_id: str,
    pdf_path: Path,
) -> AnalysisResult:
    """analyze_to_clean_report 의 각 stage 진입 직전에 _enter_stage 호출.

    classifying = 조항별 dimension 매핑 (spec-9 D-1). 매핑 0건 시 NoClausesError raise — run_pipeline 의 catch 가 analysis_no_clauses 로 분기.
    """
    await _enter_stage(deps, job_id, JobStage.PARSING)
    parse_result = await upstage.parse(deps.clients, pdf_path)

    await _enter_stage(deps, job_id, JobStage.EXTRACTING)
    masked_text, _ = pre_mask_for_external(parse_result.text, parties=None)
    extract_result = await upstage.extract(deps.clients, masked_text, ContractSchema)
    parties = _merge_parties_mapping(extract_result.parties)

    await _enter_stage(deps, job_id, JobStage.CLASSIFYING)
    cards = await _classify_dimensions(deps.clients, extract_result, parties)
    if not cards:
        raise NoClausesError("분석 가능한 조항을 찾지 못했습니다")

    await _enter_stage(deps, job_id, JobStage.RETRIEVING)
    retrieved = await _run_retrieving(deps.clients, cards)

    await _enter_stage(deps, job_id, JobStage.COMPARING)
    compared = await _run_comparing(deps.clients, cards, retrieved, parties)

    await _enter_stage(deps, job_id, JobStage.ASSEMBLING)
    report = assemble_report(extract_result.clauses, cards, retrieved, compared)
    return AnalysisResult(report=report, parties=parties)
```

본 spec 는 *event 발송이 stage 별 1회씩* 임을 invariant 로 박는다. spec-16 의 contract test 에서 강제 (각 stage 마다 last_event_seq +1, SSE publish 1회).

### 2.3 prebake script 의 공유

`scripts/seed_reference.py` 의사:

```python
async def prebake_one(clients, sample_yaml_entry, session):
    raw_bytes = read_bytes(sample_yaml_entry.path)
    cache_key = hashlib.sha256(raw_bytes).hexdigest()

    with tempfile.NamedTemporaryFile(suffix=".bin", dir=settings.upload_tmp_dir, delete=False) as tmp:
        tmp.write(raw_bytes)
        tmp_path = Path(tmp.name)
    try:
        with tempfile.TemporaryDirectory(prefix="cm-conv-", dir=settings.upload_tmp_dir) as conv_dir:
            pdf_path = await _convert_if_needed(tmp_path, Path(conv_dir))
            analysis = await analyze_to_clean_report(clients, pdf_path)
        # spec-5 §6.6 P-2: prebake 도 redact_report 강제 통과
        masked = redact_report(analysis.report)
        # placeholder → 영구 마스킹 (parties mapping 폐기, prebake 는 opt-in 모달 우회)
        masked = _walk_and_mask_for_db(masked)
        report_id = uuid4().hex
        async with session.begin():
            session.add(Report(id=report_id, report_json=masked.model_dump_json(), ...))
            session.add(CacheEntry(cache_key=cache_key, report_id=report_id, ...))
            session.add(Sample(
                id=sample_yaml_entry.slug,
                title=sample_yaml_entry.title,
                industry=sample_yaml_entry.industry,
                contract_type=sample_yaml_entry.contract_type,
                prebaked_report_id=report_id,
                display_order=sample_yaml_entry.display_order,
            ))
    finally:
        tmp_path.unlink(missing_ok=True)
```

prebake 는 jobs row / SSE / OptInStore / opt-in 모달 우회. redact_report 만 공유.

### 2.4 PipelineDeps

```python
@dataclass(frozen=True)
class PipelineDeps:
    session_factory: Callable[[], AsyncSession]  # async session per call
    clients: UpstageClients                      # spec-7 §2.2
    publisher: SsePublisher                      # §3.1
    opt_in_store: OptInStore                     # §6.1
```

각 helper 는 `async with deps.session_factory() as session: ...` 패턴. 한 트랜잭션 단위마다 새 session — pool_size=1 (D-6) 와 정합.

### 2.5 helper 표면

| helper | 위치 | 책임 |
|---|---|---|
| `_detect_source_kind(filename)` | services/pipeline.py | 확장자 → `SourceKind` enum. UNKNOWN 은 POST 핸들러 사전 422 |
| `_convert_if_needed(tmp_path, conv_dir)` | services/pipeline.py | SourceKind 기반 분기. HWP/HWPX/DOCX → libreoffice, PDF/IMAGE → tmp_path 그대로 반환 |
| `_transition_running(deps, job_id)` | services/pipeline.py | `UPDATE jobs SET status='running', started_at=NOW WHERE id=? AND status='queued'`. rowcount=0 → RuntimeError ("queued state lost") |
| `_enter_stage(deps, job_id, stage)` | services/pipeline.py | §3.3 의 atomic UPDATE + commit + publish |
| `_bump_seq(deps, job_id)` | services/pipeline.py | `UPDATE jobs SET last_event_seq = last_event_seq + 1 RETURNING last_event_seq`. terminal event (cancelled/error) 의 seq 발급 |
| `_mark_cancelled(deps, job_id)` | services/pipeline.py | `UPDATE jobs SET status='cancelled', error_code='cancelled', completed_at=NOW WHERE id=? AND status IN ('queued','running')`. cancel-before-running cover. current_stage 는 그대로 유지 (디버깅용, spec-3 §3.1) |
| `_fail_stage(deps, job_id, error_code, error_message)` | services/pipeline.py | `UPDATE jobs SET status='failed', current_stage='error', error_code=?, error_message=?, completed_at=NOW WHERE id=? AND status='running'` |
| `_complete_pipeline_pending_optin(deps, job_id, cache_key, clean_report)` | services/pipeline.py | jobs UPDATE done + RETURNING seq + memory store put + SSE done event + close. §7.1 |
| `restore_report_for_live(report, parties)` | pii/restore.py (spec-5 §4.2 호출 site) | ReportResponse 의 6 필드 placeholder 복원 (spec-9 §7.4): clauses[].source_text / paragraphs[].text / marks[].text_span / commentary_text / comparisons.standard.diff_text / comparisons.precedent.diff_text. 안전판 comparisons.stat.diff_text 도 walk. parties 인자 출처 = `PendingOptIn.parties` = `AnalysisResult.parties` (PII leak 회피 — spec-10 §12.3) |
| `_emit_retrieve_item_start(deps, job_id, item_id, item_label)` | services/pipeline.py | retrieving stage item 진입 시 `_bump_seq` + `ProgressEvent(stage=retrieving, item_id, item_label, item_status='running')` publish. spec-13 §9.3 ItemDrilldown source |
| `_emit_retrieve_item_done(deps, job_id, item_id, items_done)` | services/pipeline.py | retrieving stage item 완료 시 `_bump_seq` + `ProgressEvent(stage=retrieving, item_id, item_status='done', items_done, items_total)` publish. **running 시작 + done 완료 두 단계 모두 emit 명시** — backend 가 done 만 emit 하면 클라 Tier 1 fake 시각과 mismatch (spec-13 §17) |
| `analyze_to_clean_report(clients, pdf_path)` | services/analysis_steps.py | 순수 분석. run_pipeline 과 prebake script 공유 |
| `_analyze_with_stage_events(deps, job_id, pdf_path)` | services/pipeline.py | analyze_to_clean_report 의 stage 진입 event 래퍼. retrieving 단계는 item 별 위 2 helper 호출 |

### 2.6 stage 추상화 미도입 근거

- stage 수 = 7개 (format_conversion → parsing → extracting → classifying → retrieving → comparing → assembling). 향후 추가 빈도 거의 0.
- stage 간 데이터 흐름 = 단방향 누적. local 변수가 가장 자연.
- fail-fast (spec-7 D-4) 와의 정합 — error 분기가 한 곳 (`except UpstageError as e:`) 에서 `current_stage` 변수로 error_code 매핑.
- helper 호출 누락 위험은 spec-16 contract test 로 잡음.

---

## 3. stage transition + SSE 전달 메커니즘 (D-2)

### 3.1 SsePublisher

`backend/src/app/sse/publisher.py`:

```python
_EOF_SENTINEL = object()   # module-level singleton

class SsePublisher:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[asyncio.Queue]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, job_id: str) -> asyncio.Queue:
        async with self._lock:
            queue: asyncio.Queue = asyncio.Queue(maxsize=128)
            self._subscribers.setdefault(job_id, []).append(queue)
            return queue

    async def unsubscribe(self, job_id: str, queue: asyncio.Queue) -> None:
        async with self._lock:
            subs = self._subscribers.get(job_id, [])
            if queue in subs:
                subs.remove(queue)
            if not subs:
                self._subscribers.pop(job_id, None)

    async def publish(self, job_id: str, event: SseEvent) -> None:
        async with self._lock:
            queues = list(self._subscribers.get(job_id, []))
        for queue in queues:
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                # slow consumer — EOF sentinel 로 force-disconnect. 클라가 자동 reconnect → catch-up 회복
                logger.warning("sse queue full, force-disconnecting subscriber",
                               extra={"job_id": job_id})
                try:
                    queue.put_nowait(_EOF_SENTINEL)
                except asyncio.QueueFull:
                    pass

    async def close(self, job_id: str) -> None:
        """terminal event (done / error / cancelled) 발송 후 모든 queue 에 EOF sentinel push."""
        async with self._lock:
            queues = list(self._subscribers.get(job_id, []))
        for queue in queues:
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(_EOF_SENTINEL)
```

- lifespan singleton: `app.state.sse_publisher = SsePublisher()`.
- 단일 워커 가정 (spec-1 S-9 + 본 spec D-2(d)). uvicorn `--workers 1` 강제.

### 3.2 SSE GET handler 흐름 — subscribe-before-read + seq dedup

`backend/src/app/api/sse.py`:

```python
@router.get("/api/v1/jobs/{job_id}/events")
async def stream_events(
    job_id: str,
    request: Request,
    last_event_id: str | None = Header(None, alias="Last-Event-ID"),
    publisher: SsePublisher = Depends(get_publisher),
    session_factory: Callable = Depends(get_session_factory),
):
    async def gen():
        # 1. subscribe 먼저 — 이후 publish 도 queue 에 들어감 (catch-up race 방지)
        queue = await publisher.subscribe(job_id)
        try:
            # 2. DB read — catch-up event 구성용
            async with session_factory() as session:
                job = await session.get(Job, job_id)
            if job is None:
                yield _sse_format(ErrorEvent(seq=0, code="not_found", message="알 수 없는 분석"))
                return
            last_seen = int(last_event_id) if last_event_id else 0
            catchup_seq = job.last_event_seq

            # 3. catch-up event 1개 — last_seen 보다 크면 발송 (현재 stage 만 보장)
            if catchup_seq > last_seen:
                yield _sse_format(_build_catchup_event(job))

            # 4. terminal state 면 즉시 close (subscribe 등록은 finally 가 정리)
            if job.status in {JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED}:
                return

            # 5. live queue pull — event.seq > catchup_seq 만 yield (dedup: catch-up 과 중복 방지)
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if event is _EOF_SENTINEL:
                    return
                if event.seq <= catchup_seq:
                    continue  # 이미 catch-up 으로 보낸 event
                yield _sse_format(event)
                if isinstance(event, (DoneEvent, ErrorEvent, CancelledEvent)):
                    return
        finally:
            await publisher.unsubscribe(job_id, queue)

    return EventSourceResponse(gen())
```

흐름의 정합:
- subscribe → DB read 사이에 publish 가 오면 queue 에 누적 (drop 0). catch-up event 발송 후 dedup 으로 중복 제거.
- catch-up event 는 *현재 stage 1개* 만 보장. 중간 stage history 미보관 (spec-3 의 jobs row single-row source-of-truth 의 정합 결정).
- 15s heartbeat 로 Railway / Vercel proxy idle timeout 회피.

### 3.3 `_enter_stage` 의 atomic 패턴

```python
async def _enter_stage(deps: PipelineDeps, job_id: str, stage: JobStage) -> None:
    async with deps.session_factory() as session:
        result = await session.execute(
            text("""
                UPDATE jobs
                SET current_stage = :stage,
                    current_stage_started_at = CURRENT_TIMESTAMP,
                    last_event_seq = last_event_seq + 1
                WHERE id = :id
                RETURNING last_event_seq, current_stage_started_at
            """),
            {"stage": stage.value, "id": job_id},
        )
        new_seq, new_started_at = result.one()
        await session.commit()
    await deps.publisher.publish(
        job_id,
        StageEvent(
            seq=new_seq,
            stage=stage,
            stage_label=STAGE_LABELS[stage],     # spec-10 §5.1.1
            started_at=new_started_at,
        ),
    )
```

- 단일 statement 안의 `last_event_seq + 1` + `current_stage_started_at = CURRENT_TIMESTAMP` 은 SQLite write lock 으로 atomic — spec-3 D-9 정합.
- `RETURNING last_event_seq, current_stage_started_at` 는 SQLite 3.35+ (2021-03 release). plan 실측 §9 의 첫 항목 검증.
- publish 이벤트 = `StageEvent` (spec-10 §5.1 의 stage 전이 모델). `ProgressEvent` 는 item 단위 emit 전용 (§2.5 의 `_emit_retrieve_item_*` helper).
- commit 후 publish — DB-first. 누락 시 catch-up 회복.

### 3.4 terminal event 의 seq

| event | seq 발급 |
|---|---|
| progress | `_enter_stage` 의 RETURNING |
| done | `_complete_pipeline_pending_optin` 의 RETURNING |
| error | except 분기의 `_bump_seq` |
| cancelled | CancelledError 분기의 `_bump_seq` |

terminal event 발송 후 `publisher.close(job_id)` 호출 → 모든 subscriber 에 EOF sentinel → SSE handler stream 종료.

### 3.5 catch-up 일관성 보장

| 시나리오 | DB 상태 | 클라 본 마지막 | 재연결 catch-up | 일관성 |
|---|---|---|---|---|
| 정상 흐름 | jobs.last_event_seq=N | N | N+1 부터 live | OK |
| publish 직전 crash | jobs.last_event_seq=N | N-1 | N (catch-up event 1개) | OK (앞으로만 감) |
| commit 직전 crash | jobs.last_event_seq=N-1 | N-1 | live wait | OK (publish 도 안 됐음) |
| slow consumer drop | jobs.last_event_seq=N | M (M<N, drop 발생) | EOF sentinel → reconnect → catch-up seq=N | OK |

DB-first 순서 + subscribe-before-read 가 *역행 0 보장 + drop 회복* 모두 cover.

---

## 4. TaskManager (D-3)

### 4.1 구조

`backend/src/app/services/task_manager.py`:

```python
class TaskManager:
    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}

    def register(self, job_id: str, coro: Coroutine) -> asyncio.Task:
        task = asyncio.create_task(coro, name=f"pipeline:{job_id}")
        self._tasks[job_id] = task
        task.add_done_callback(lambda t: self._on_done(job_id, t))
        return task

    def _on_done(self, job_id: str, task: asyncio.Task) -> None:
        self._tasks.pop(job_id, None)
        if task.cancelled():
            return
        exc = task.exception()
        if exc is not None:
            # run_pipeline 의 try/except 3단을 빠져나간 BaseException 만 도달
            logger.exception("pipeline task escaped unhandled", exc_info=exc, extra={"job_id": job_id})

    def cancel(self, job_id: str) -> bool:
        task = self._tasks.get(job_id)
        if task is None:
            return False
        return task.cancel()

    def size(self) -> int:
        """read-only — admin endpoint `/health-snapshot` 의 `running_jobs` 카드 source (spec-14 §5.1)."""
        return len(self._tasks)

    async def shutdown(self, timeout: float = 5.0) -> None:
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.wait(tasks, timeout=timeout, return_when=asyncio.ALL_COMPLETED)
```

- lifespan singleton: `app.state.task_manager = TaskManager()`.
- strong ref → GC 안전. done callback 이 자동 unregister + 안전망 logging.
- DB 마킹은 best-effort. `BaseException` 누락 시 retention 안전판 의존.

### 4.2 POST /jobs 의 Tier 2 miss 흐름

```python
@router.post("/api/v1/jobs")
async def create_job(
    file: UploadFile,
    body: CreateJobBody,
    task_manager: TaskManager = Depends(get_task_manager),
    ...,
):
    # spec-5 §9.5 consent_acknowledged 사전 검증
    if not body.consent_acknowledged:
        raise HTTPException(422, "consent_acknowledged 필수")

    # source 확장자 사전 거부
    kind = _detect_source_kind(file.filename or "")
    if kind == SourceKind.UNKNOWN:
        raise HTTPException(422, "지원하지 않는 형식")

    tmp_path: Path | None = None
    try:
        tmp_path, cache_key = await _stream_and_hash(file)
        entry = await _cache_lookup(session, cache_key)
        if entry is not None:
            return await _tier1_hit_response(session, cache_key, entry.report_id)

        job = await _insert_job_queued(session)
        task_manager.register(job.id, run_pipeline(job.id, tmp_path, cache_key, deps))
        tmp_path = None  # 소유권을 task 로 이전
        return CreateJobResponse(job_id=job.id, status="queued", report_id=None)
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
```

`_stream_and_hash` 내부 안전판:

```python
async def _stream_and_hash(file: UploadFile) -> tuple[Path, str]:
    tmp_path = settings.upload_tmp_dir / f"{uuid4().hex}.bin"
    hasher = hashlib.sha256()
    try:
        async with aiofiles.open(tmp_path, "wb") as out:
            while chunk := await file.read(64 * 1024):
                hasher.update(chunk)
                await out.write(chunk)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return tmp_path, hasher.hexdigest()
```

POST 핸들러 try/finally + 함수 내부 except 가 이중 안전판 — leak window = 0.

### 4.3 cancel endpoint

```python
@router.post("/api/v1/jobs/{job_id}/cancel", status_code=202)
async def cancel_job(
    job_id: str,
    task_manager: TaskManager = Depends(get_task_manager),
    session: AsyncSession = Depends(get_session),
):
    # spec-10 §6.2 매트릭스 — 404 vs 409 분기
    job = await session.get(Job, job_id)
    if job is None:
        raise problem(404, code="not_found", title="알 수 없는 분석")
    if job.status in {JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED}:
        raise problem(409, code="conflict", title="이미 종료된 분석")
    task_manager.cancel(job_id)
    return Response(status_code=202)
```

- 202 즉시 반환. cleanup (jobs UPDATE cancelled + tmp unlink + SSE cancelled event) 은 `run_pipeline` 의 CancelledError 분기에서 수행.
- `_mark_cancelled` 의 WHERE `status IN ('queued','running')` 가 cancel-before-running 도 cover.
- `problem(...)` helper 는 spec-10 §9.2.

### 4.4 SIGTERM graceful shutdown

`backend/src/app/main.py` lifespan:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # === startup ===
    app.state.engine = create_async_engine(
        settings.database_url,
        pool_size=1,
        max_overflow=0,
        pool_pre_ping=False,
        pool_recycle=-1,
    )
    app.state.session_factory = async_sessionmaker(app.state.engine, expire_on_commit=False)
    _attach_sqlite_pragma_hook(app.state.engine)  # spec-3 §3.5

    await _run_alembic_upgrade()
    await _startup_retention()                   # spec-3 §5 (1)~(4)
    await _startup_cleanup_uploads()             # §5.4
    await _startup_cleanup_pending_optin()       # spec-5 §6.3 B

    app.state.upstage_clients = await create_clients(settings)
    app.state.sse_publisher = SsePublisher()
    app.state.task_manager = TaskManager()
    app.state.opt_in_store = OptInStore()

    sweeper = asyncio.create_task(_opt_in_sweeper(app), name="opt-in-sweeper")

    if settings.libreoffice_warmup:
        with contextlib.suppress(Exception):
            await _warmup_libreoffice()
    try:
        yield
    finally:
        # === teardown ===
        sweeper.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await sweeper
        await app.state.task_manager.shutdown(timeout=5.0)
        await close_clients(app.state.upstage_clients)
        await app.state.engine.dispose()
```

- Railway SIGTERM grace 30s 안에 5s shutdown + cleanup 여유.
- 5s 안 미완료 task 는 force exit → 다음 부팅 시 spec-3 §5 retention (1) 이 cancelled 마킹.

### 4.5 재진입 없음 정책

본 spec 의 **확정 정책**: process 가 죽으면 in-flight pipeline 의 resume 시도 없음.
- jobs row 의 stage / 호출 진행도 보관 컬럼 미도입 (checkpoint 컬럼 없음).
- Upstage idempotency key 미사용.
- 다음 부팅 시:
  - spec-3 §5 retention (1) = `status IN ('queued','running')` → `cancelled` 일괄 마킹
  - spec-5 §6.3 B = `status='done' AND opt_in IS NULL` → `opt_in=false` 마킹
  - 본 spec §5.4 = `UPLOAD_TMP_DIR` 잔존 파일 일괄 삭제
- 사용자 안내 = "분석 실패. 다시 업로드해주세요" (SSE catch-up 의 cancelled current_stage 가 클라 측 메시지 trigger).
- 도입 trigger = 운영 단계 (장기 운영 + 대용량 contract 단위 분석 시간 ↑ + Upstage 비용 누수 ↑) 진입 시 별도 spec.

---

## 5. tmp_path lifecycle + source 판별 (D-4)

### 5.1 디렉토리 구조

```
/tmp/cm-uploads/                   ← 원본 stream-to-disk (UPLOAD_TMP_DIR)
  ├─ <uuid1>.bin
  └─ <uuid2>.bin

/tmp/cm-uploads/cm-conv-<random>/  ← libreoffice 변환 결과 (TemporaryDirectory)
  └─ <stem>.pdf
```

환경변수:

| 변수 | 기본값 | 비고 |
|---|---|---|
| `UPLOAD_TMP_DIR` | `/tmp/cm-uploads` | lifespan startup 시 `mkdir -p` |

변환 디렉토리는 `tempfile.TemporaryDirectory(prefix="cm-conv-", dir=settings.upload_tmp_dir)` — 동일 mount point. cross-device 이동 비용 0.

### 5.2 source 판별

```python
class SourceKind(str, Enum):
    PDF = "pdf"
    HWP = "hwp"
    HWPX = "hwpx"
    DOCX = "docx"
    IMAGE = "image"
    UNKNOWN = "unknown"

_EXT_TO_KIND = {
    ".pdf": SourceKind.PDF,
    ".hwp": SourceKind.HWP,
    ".hwpx": SourceKind.HWPX,
    ".docx": SourceKind.DOCX,
    ".png": SourceKind.IMAGE,
    ".jpg": SourceKind.IMAGE,
    ".jpeg": SourceKind.IMAGE,
}

def _detect_source_kind(filename: str) -> SourceKind:
    suffix = Path(filename).suffix.lower()
    return _EXT_TO_KIND.get(suffix, SourceKind.UNKNOWN)
```

- POST /jobs 핸들러: UNKNOWN → 422 사전 거부.
- 거짓 확장자 (예: HWP 를 .pdf 로 rename) → Doc Parse 가 raw HWP binary 받음 → Upstage 가 `upstage_parse_failed` 응답 → fail-fast (spec-7 D-4) → 사용자 "재업로드" 안내.

### 5.3 `_convert_if_needed`

```python
async def _convert_if_needed(tmp_path: Path, conv_dir: Path) -> Path:
    kind = _detect_source_kind(tmp_path.name)  # 또는 핸들러에서 받은 kind 인자
    if kind in (SourceKind.PDF, SourceKind.IMAGE):
        return tmp_path
    if kind in (SourceKind.HWP, SourceKind.HWPX, SourceKind.DOCX):
        return await _libreoffice_convert(tmp_path, conv_dir)
    # 핸들러 사전 거부로 도달 불가, 안전판으로 raise
    raise UnsupportedSourceKind(kind)
```

POST 핸들러가 사전 판별한 kind 를 task 인자로 전달하면 재계산 회피 가능 — 본 spec 는 invariant 만 박고 detail 은 plan 단계 판단.

### 5.4 cleanup 책임 매트릭스

| 종료 경로 | 원본 tmp_path | 변환 PDF |
|---|---|---|
| 정상 완료 | run_pipeline finally | TemporaryDirectory `__exit__` |
| asyncio.CancelledError | run_pipeline finally | 동일 |
| UpstageError | run_pipeline finally | 동일 |
| Exception | run_pipeline finally | 동일 |
| SIGTERM + graceful (5s grace) | task.cancel() → CancelledError → finally | 동일 |
| SIGKILL / OOM | 컨테이너 재시작 시 `/tmp` 자동 cleanup + lifespan startup 안전판 | 동일 |
| `_stream_and_hash` 도중 raise | 함수 내부 except → unlink | 안 만들어짐 |
| POST 핸들러의 `_cache_lookup` / `_insert_job_queued` raise | POST 핸들러 try/finally → unlink | 안 만들어짐 |
| POST 핸들러의 task_manager.register 실패 | POST 핸들러 try/finally → unlink | 안 만들어짐 |
| Tier 1 hit return | POST 핸들러 try/finally → unlink | 안 만들어짐 |

### 5.5 lifespan startup 안전판

```python
async def _startup_cleanup_uploads() -> None:
    upload_dir = settings.upload_tmp_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    for p in upload_dir.iterdir():
        if p.is_file():
            with contextlib.suppress(OSError):
                p.unlink()
        elif p.is_dir() and p.name.startswith("cm-conv-"):
            with contextlib.suppress(OSError):
                shutil.rmtree(p)
```

### 5.6 디스크 풋프린트 가정

- 동시 Tier 2 진행 ≤5 건 (해커톤 규모)
- 1건당: 원본 ≤30MB + 변환 PDF ≤30MB = ≤60MB
- 합계 ≤300MB. Railway free tier 컨테이너 디스크 (1GB 가정) 안전.

---

## 6. opt-in 메모리 store + 30분 timeout (D-5 일부)

### 6.1 OptInStore

`backend/src/app/services/opt_in_store.py`:

```python
@dataclass(frozen=True)
class PendingOptIn:
    job_id: str
    cache_key: str
    clean_report: ReportResponse   # placeholder 미복원, redact 미적용
    parties: dict[str, str]        # spec-10 §12.3 — IE 추출 인적 정보 (placeholder 복원용). ReportResponse 안 두지 않음 (PII leak 회피)
    expires_at: datetime           # = analysis_completed_at + 30min (UTC)


class OptInStore:
    def __init__(self) -> None:
        self._entries: dict[str, PendingOptIn] = {}
        self._lock = asyncio.Lock()

    async def put(self, entry: PendingOptIn) -> None:
        async with self._lock:
            self._entries[entry.job_id] = entry

    async def get(self, job_id: str) -> PendingOptIn | None:
        async with self._lock:
            return self._entries.get(job_id)

    async def pop(self, job_id: str) -> PendingOptIn | None:
        async with self._lock:
            return self._entries.pop(job_id, None)

    async def expired_ids(self, now: datetime) -> list[str]:
        async with self._lock:
            return [jid for jid, e in self._entries.items() if e.expires_at <= now]
```

- lifespan singleton: `app.state.opt_in_store`.
- strong ref → entry 가 store 만 보유. 결정 / sweep 시 pop 자동 GC.

### 6.2 메모리 풋프린트

| 항목 | 값 |
|---|---|
| entry 1건 | clean_report ~100KB + 메타 ~수백 B |
| 동시 미결정 최대 | 30분 × 분당 신규 N건 (해커톤 가정 5/min 미만) → 동시 ≤30건 |
| 합계 | ≤3MB |

### 6.3 30분 timeout — 글로벌 sweeper

```python
async def _opt_in_sweeper(app: FastAPI) -> None:
    interval = 60.0
    while True:
        try:
            await asyncio.sleep(interval)
        except asyncio.CancelledError:
            return
        try:
            now = datetime.now(timezone.utc)
            expired = await app.state.opt_in_store.expired_ids(now)
            for job_id in expired:
                entry = await app.state.opt_in_store.pop(job_id)
                if entry is None:
                    continue  # race: 사용자 결정이 먼저 도착
                async with app.state.session_factory() as session:
                    await _commit_opt_in_false(session, job_id)
                logger.info("opt-in timeout expired", extra={"job_id": job_id})
        except Exception:
            logger.exception("opt_in sweeper iteration failed")
            # sweeper 자체는 죽지 않음, 다음 iteration 진행
```

- 정확도 ±60s. timeout 30분 대비 무시 가능.
- lifespan teardown 시 sweeper.cancel().

### 6.4 30분 시작 시점

분석 완료 = `_complete_pipeline_pending_optin` 의 SSE done event publish 시점 (= analysis_completed_at). 모달 표시 시점이 아니라 분석 완료 시점 — spec-5 §6.3 결정과 정합.

---

## 7. opt-in 결정 핸들러 + GET /result invariant (D-5 핵심)

### 7.1 pipeline 완료 직후 — jobs done + memory put + SSE done

```python
async def _complete_pipeline_pending_optin(
    deps: PipelineDeps,
    job_id: str,
    cache_key: str,
    analysis: AnalysisResult,
) -> None:
    completed_at = datetime.now(timezone.utc)
    async with deps.session_factory() as session:
        result = await session.execute(
            text("""
                UPDATE jobs
                SET status='done',
                    current_stage='done',
                    completed_at=:ts,
                    last_event_seq=last_event_seq+1
                WHERE id=:id AND status='running'
                RETURNING last_event_seq
            """),
            {"ts": completed_at, "id": job_id},
        )
        new_seq = result.scalar_one()
        await session.commit()
    # report_id / cache_key 는 NULL 유지 — opt_in=true 시 set

    await deps.opt_in_store.put(PendingOptIn(
        job_id=job_id,
        cache_key=cache_key,
        clean_report=analysis.report,
        parties=analysis.parties,                          # spec-9 §7.4 — placeholder ↔ 실제값 mapping
        expires_at=completed_at + timedelta(minutes=30),
    ))

    live_report = restore_report_for_live(analysis.report, analysis.parties)
    await deps.publisher.publish(job_id, DoneEvent(seq=new_seq, report=live_report))
    await deps.publisher.close(job_id)
```

DB 영속 = jobs done 마킹뿐. analysis.report 는 메모리 only, parties 는 PendingOptIn 안에만 (PII leak 회피).

### 7.2 `restore_report_for_live` walker (spec-5 §4.2 호출 site 보정)

`backend/src/app/pii/restore.py`:

```python
def restore_report_for_live(report: ReportResponse, parties: dict[str, str]) -> ReportResponse:
    """6 필드 placeholder 복원 (spec-9 §7.4):

      1. clauses[].source_text
      2. clauses[].paragraphs[].text
      3. clauses[].paragraphs[].marks[].text_span
      4. clauses[].commentary_text
      5. clauses[].comparisons.standard.diff_text
      6. clauses[].comparisons.precedent.diff_text
      안전판: clauses[].comparisons.stat.diff_text (Solar 환각 placeholder 대비)
    """
    result = report.model_copy(deep=True)
    for c in result.clauses:
        c.source_text = _sub(c.source_text, parties)
        c.commentary_text = _sub(c.commentary_text, parties)
        for p in c.paragraphs:
            p.text = _sub(p.text, parties)
            for m in p.marks:
                m.text_span = _sub(m.text_span, parties)
        if c.comparisons.standard.diff_text:
            c.comparisons.standard.diff_text = _sub(c.comparisons.standard.diff_text, parties)
        if c.comparisons.precedent.diff_text:
            c.comparisons.precedent.diff_text = _sub(c.comparisons.precedent.diff_text, parties)
        if c.comparisons.stat.diff_text:
            c.comparisons.stat.diff_text = _sub(c.comparisons.stat.diff_text, parties)
    return result


def _sub(text: str, parties: dict[str, str]) -> str:
    for ph, val in parties.items():
        text = text.replace(ph, val)
    return text
```

spec-5 §4.2 호출 site 표 보정 trigger — 새 행 추가:

| Site | 호출 위치 | 비고 |
|---|---|---|
| **live restore** | `pipeline._complete_pipeline_pending_optin` + `api/result.GET /result` (미결정 경로) | placeholder → IE 실제 값 복원. spec-8 §7.1 / §7.5 |

### 7.3 POST /opt-in 핸들러

```python
@router.post("/api/v1/jobs/{job_id}/opt-in", status_code=200)
async def opt_in(
    job_id: str,
    body: OptInBody,
    session: AsyncSession = Depends(get_session),
    store: OptInStore = Depends(get_opt_in_store),
):
    # spec-10 §6.3 — unknown job 사전 검증 (opt_in 값 무관)
    job = await session.get(Job, job_id)
    if job is None:
        raise problem(404, code="not_found", title="알 수 없는 분석")

    if body.opt_in is True:
        entry = await store.pop(job_id)
        if entry is None:
            raise problem(
                410, code="gone",
                title="분석 결과가 만료되었습니다",
                detail=f"job 의 마지막 상태: {job.status} ({job.completed_at.isoformat() if job.completed_at else ''})",
            )
        await _commit_opt_in_true(session, entry)
    else:
        await _commit_opt_in_false(session, job_id)
        await store.pop(job_id)
    return Response(status_code=200)
```

### 7.4 redact-then-insert 트랜잭션 — dangling 0 보장 순서

```python
async def _commit_opt_in_true(session: AsyncSession, entry: PendingOptIn) -> None:
    masked = redact_report(entry.clean_report)
    masked.commentary = mask_for_db(masked.commentary)  # spec-5 §5.4.3 placeholder → OOO / 시·도·구
    masked_json = masked.model_dump_json()
    new_report_id = uuid4().hex

    async with session.begin():
        # 1. jobs UPDATE 먼저 — first-write-wins. rowcount=0 시 short-circuit.
        result = await session.execute(
            text("""
                UPDATE jobs
                SET opt_in=true,
                    report_id=:rid,
                    cache_key=:ck
                WHERE id=:jid AND opt_in IS NULL
            """),
            {"rid": new_report_id, "ck": entry.cache_key, "jid": entry.job_id},
        )
        if result.rowcount == 0:
            # race: sweeper 가 먼저 opt_in=false 마킹. 영속 0, dangling 0.
            logger.info("opt_in race lost to sweeper", extra={"job_id": entry.job_id})
            return
        # 2. reports INSERT
        session.add(Report(
            id=new_report_id,
            report_json=masked_json,
            created_at=datetime.now(timezone.utc),
        ))
        # 3. cache_entries INSERT OR IGNORE — spec-4 §7.1 race 패턴
        await session.execute(
            text("""
                INSERT OR IGNORE INTO cache_entries (cache_key, report_id, created_at, hit_count)
                VALUES (:ck, :rid, CURRENT_TIMESTAMP, 0)
            """),
            {"ck": entry.cache_key, "rid": new_report_id},
        )
```

**dangling 0 보장 근거**:
- jobs UPDATE 가 먼저. rowcount=0 (race 진 경우) 면 reports INSERT 안 함 → orphan 0.
- jobs UPDATE 성공 후 INSERT 실패해도 트랜잭션 rollback → jobs 원상복귀.
- 다른 사용자가 같은 cache_key 로 동시 opt_in=true 한 극단 race 의 후승자 reports 만 dangling 가능. spec-3 §5 retention (4) 가 7일 후 정리.

### 7.5 GET /result invariant — OptInStore 가 미결정 결과의 source-of-truth

본 spec 가 박는 invariant:

> **opt-in 결정 전 분석 결과의 source-of-truth = `OptInStore[job_id]` 메모리 entry**. DB 의 `reports` row 는 *opt_in=true 결정 이후* 또는 *prebake / Tier 1 hit 경유* 일 때만 존재.

`GET /api/v1/jobs/{job_id}/result` 응답 매트릭스 (정확한 endpoint schema 는 spec-10 위임):

| 시나리오 | jobs.status | jobs.report_id | OptInStore[job_id] | 응답 |
|---|---|---|---|---|
| Tier 1 cache hit | done | NOT NULL | None | 200 + `reports.report_json` (masked) |
| Tier 2 완료 + opt_in 미결정 | done | NULL | exists | 200 + `restore_report_for_live(entry.clean_report)` (live) |
| Tier 2 완료 + opt_in=true (영속 후) | done | NOT NULL | None (pop 됨) | 200 + `reports.report_json` (masked) |
| Tier 2 완료 + opt_in=false | done | NULL | None | **410 Gone** |
| Tier 2 완료 + 30분 timeout (sweeper) | done | NULL | None | **410 Gone** |
| crash 후 startup B 의 false 마킹 + 메모리 소실 | done | NULL | None | **410 Gone** |
| pipeline 진행 중 | queued/running | NULL | None | **425 Too Early** |
| failed | failed | NULL | None | **410 Gone** (detail 에 last error_code, spec-10 §6.1) |
| cancelled | cancelled | NULL | None | **410 Gone** (spec-10 §6.1 통일) |
| unknown job_id | — | — | — | **404 not_found** |

구현 의사:

```python
@router.get("/api/v1/jobs/{job_id}/result")
async def get_result(job_id: str, store, session):
    job = await session.get(Job, job_id)
    if job is None:
        raise problem(404, code="not_found", title="알 수 없는 분석")
    # spec-10 §6.1 매트릭스
    if job.status in {JobStatus.QUEUED, JobStatus.RUNNING}:
        raise problem(425, code="too_early", title="분석이 아직 진행 중입니다")
    if job.status in {JobStatus.FAILED, JobStatus.CANCELLED}:
        raise problem(
            410, code="gone",
            title="분석 결과가 없습니다",
            detail=(f"stage={job.current_stage} 에서 실패: {job.error_code}" if job.status == JobStatus.FAILED else "cancelled"),
            stage=job.current_stage,
        )
    # job.status == DONE
    if job.report_id is not None:
        report = await session.get(Report, job.report_id)
        return ReportResponse.model_validate_json(report.report_json)
    entry = await store.get(job_id)
    if entry is None:
        raise problem(410, code="gone", title="분석 결과가 만료되었습니다")
    return restore_report_for_live(entry.clean_report, entry.parties)   # spec-10 §12.3 — parties 는 PendingOptIn 별개 field
```

### 7.6 `_commit_opt_in_false`

```python
async def _commit_opt_in_false(session: AsyncSession, job_id: str) -> None:
    await session.execute(
        text("UPDATE jobs SET opt_in=false WHERE id=:id AND opt_in IS NULL"),
        {"id": job_id},
    )
    await session.commit()
```

- idempotent. 두 번째 호출은 rowcount=0 (no-op).

### 7.7 Mode A / Tier 1 hit 와의 분리

- **Mode A** (samples 직접 조회): jobs row 자체 없음. opt-in 흐름 X.
- **Tier 1 cache hit**: spec-4 §3.1 의 jobs done insert 직접. opt-in 흐름 X. jobs.opt_in 은 NULL 유지 (audit 디스플레이용). 이전 opt_in=true 한 사용자가 만든 cache 의 재사용.
- **Tier 2 miss**: 본 spec §6~§7 흐름.

---

## 8. 의존 / 위임

### 8.1 본 spec 의 확정 사항 (후속 spec 의 전제)

- `run_pipeline` = 단일 async 함수 + helper. stage 추상화 미도입.
- 분석 stage = `analyze_to_clean_report` (순수) + `_analyze_with_stage_events` (event 래퍼) 분리. prebake script 가 순수 함수 공유.
- stage transition = DB-first commit → publish. RETURNING 으로 atomic seq.
- SSE 전달 = in-memory pub/sub (`dict[job_id, list[Queue]]`). subscribe-before-read + seq dedup. 단일 워커 가정 (uvicorn `--workers 1`).
- slow consumer 회복 = QueueFull 시 EOF sentinel force-disconnect → 클라 reconnect → catch-up.
- TaskManager = dict strong ref + done callback. SIGTERM 시 cancel + 5s grace.
- **재진입 없음**. crash 시 retention 안전판 의존, 사용자 "재업로드" 안내.
- `_mark_cancelled` WHERE `status IN ('queued','running')` — cancel-before-running cover.
- `_transition_running` rowcount=0 시 RuntimeError (CancelledError 시맨틱 오용 회피).
- tmp_path 4단 cleanup: `_stream_and_hash` 내부 except + POST try/finally + pipeline finally + lifespan startup.
- source 판별 = `_detect_source_kind` 확장자 기반. UNKNOWN 사전 422.
- pipeline 완료 시 reports / cache_entries INSERT 안 함. clean_report 는 메모리 store. (spec-4 §3.2 보정)
- `restore_report_for_live` walker = spec-5 §4.2 호출 site 보정 trigger.
- opt_in=true 트랜잭션 = jobs UPDATE 먼저 (rowcount short-circuit) → reports INSERT → cache_entries INSERT OR IGNORE.
- opt_in=false = jobs UPDATE first-write-wins, idempotent.
- 30분 timeout = 글로벌 sweeper 60s 주기.
- `OptInStore` = 미결정 결과 source-of-truth. GET /result 응답 매트릭스 §7.5.
- 410 Gone = `opt_in=true` 요청 + store entry None, 또는 GET /result 의 store entry None + jobs.report_id NULL.
- async engine pool = **pool_size=1 + max_overflow=0** (D-6).

### 8.2 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-9 (comparison-engine) | classify stage 의 Solar chat 통합 여부, retrieving 의 RAG (BM25 + Dense + RRF + Reranker), 비교 prompt 설계, `_assemble` 함수의 ReportResponse 조립, `_run_retrieving` / `_run_comparing` / `_classify` 구현 |
| spec-10 (api-contract) | CreateJobBody / CreateJobResponse / SSE event Pydantic / ProblemDetails / cancel endpoint (404 vs 409 등) / POST /opt-in body / GET /result (410 / 425 응답) |
| spec-13 (ui-interactions) | SSE 소비 / catch-up Last-Event-ID / cancel button / opt-in 모달 dismiss 4 hook / GET /result fallback (SSE 미연결 시) |
| spec-14 (observability) | logger structured field (job_id / stage), TaskManager.size 모니터링, sweeper iteration metric, SsePublisher 의 force-disconnect 빈도 |

### 8.3 선행 spec 보정 (본 spec 가 trigger)

| spec | 변경 |
|---|---|
| spec-1 §7 Procfile | Railway start command 에 `--workers 1` 명시 — workers > 1 시 본 spec §3.1 의 in-memory pub/sub 깨짐 |
| spec-1 §3.3 source 분기 | source 판별 위치 = 본 spec `_detect_source_kind` (확장자 기반) 명시. spec-1 본문엔 detection 함수 위치 언급만 추가 |
| spec-4 §3.2 | "Tier 2 완료 3-statement 단일 트랜잭션" 표현 갱신 — reports / cache_entries 의 INSERT 시점 = opt_in=true 핸들러 (본 spec §7.4). pipeline 완료 시점에는 jobs done 마킹 + memory store put 만 |
| spec-4 §10.2 위임 표 | spec-8 행에 "reports / cache_entries 의 영속 시점 = opt_in=true 핸들러" 1행 추가 |
| spec-5 §4.2 호출 site 표 | "live restore — `restore_report_for_live` walker (pipeline §7.1 + GET /result §7.5)" 1행 추가 |

---

## 9. 실측 체크리스트 (plan 단계 검증)

```
[ ] SQLite 3.35+ RETURNING 구문이 Railway python:3.12-slim 의 libsqlite3 에서 작동 (PRAGMA compile_options + sqlite_version() 확인)
[ ] _enter_stage 의 UPDATE ... RETURNING 단일 statement 가 SQLAlchemy text() 로 정상 동작
[ ] _complete_pipeline_pending_optin 의 UPDATE ... RETURNING 결과로 seq 1회 fetch 정상
[ ] 동시 N 사용자 pipeline 실행 시 각자 last_event_seq monotonic 증가 (다른 job 간 간섭 0)
[ ] DB-first 순서로 publish 누락 시 catch-up event 1개 발송으로 클라 복구 (인위 publish skip 후 재연결)
[ ] SSE GET 의 subscribe-before-read 순서 검증 — DB read 직전 publish 가 queue 에 들어가는지 (인위 timing mock)
[ ] SSE handler 의 seq dedup — catchup_seq 이하 event 가 queue 에서 무시되는지
[ ] SsePublisher.publish 의 QueueFull 시 EOF sentinel push → SSE handler stream close → 클라 reconnect → catch-up 회복 (인위 slow consumer mock)
[ ] SSE handler 의 15s heartbeat 가 Railway / Vercel proxy idle timeout 회피 (deploy 환경 실측)
[ ] TaskManager.register 후 task 가 정상 종료 시 _on_done 의 unregister 호출 — _tasks dict 비어있음 확인
[ ] task.exception() 이 BaseException 누락 시 callback 의 logger.exception 발동 확인
[ ] POST /api/v1/jobs/{id}/cancel 호출 시 task.cancel() 호출 + 1~2초 안 jobs.status='cancelled' 도달
[ ] cancel-before-running 시나리오 — register 직후 cancel 호출 → _mark_cancelled WHERE IN ('queued','running') 매칭 → jobs.status='cancelled' 마킹 (queued 영구 잔존 0)
[ ] cancel 시 tmp_path unlink 정상 (orphan 파일 0)
[ ] _transition_running 의 rowcount=0 인위 mock (status='queued' 가 아닌 jobs) 시 RuntimeError raise + Exception 분기 logger
[ ] SIGTERM 후 lifespan teardown 의 TaskManager.shutdown(5s) 이 모든 task cancel + completion
[ ] SIGTERM 5s grace 안 미완료 task → 다음 부팅 시 spec-3 §5 (1) 가 cancelled 마킹 (jobs.status running/queued 잔존 0)
[ ] sweeper 가 60s 주기로 expired_ids 순회 (인위 expires_at 조작)
[ ] sweeper 가 iteration 안 예외로 죽지 않음 (인위 raise 후 다음 iteration 진행)
[ ] lifespan teardown 시 sweeper.cancel() 정상 종료
[ ] _commit_opt_in_true 의 jobs UPDATE rowcount=0 short-circuit — sweeper 가 먼저 마킹한 시나리오 mock
[ ] _commit_opt_in_true 의 INSERT 도중 raise 시 jobs UPDATE 도 rollback (트랜잭션 일관)
[ ] _commit_opt_in_false 의 두 번째 호출 (이미 false) 가 200 OK 조용히 무시 (rowcount=0)
[ ] opt_in=true POST 에 store entry 없음 시 410 Gone
[ ] opt_in=false POST 에 store entry 없음 시 200 OK
[ ] GET /result 의 응답 매트릭스 7 시나리오 모두 검증 (Tier 1 / Tier 2 done+true / Tier 2 미결정 / Tier 2 false / timeout / startup B / pipeline 중)
[ ] restore_report_for_live walker 가 commentary / clauses[].commentary_text / clauses[].source_text 모두 통과 — placeholder 0 잔존
[ ] PendingOptIn 의 expires_at = 분석 완료 시점 (publish 직후) 으로 set
[ ] UPLOAD_TMP_DIR 의 mkdir -p 가 lifespan startup 실행
[ ] _startup_cleanup_uploads 가 이전 process 의 .bin / cm-conv-* 디렉토리 모두 삭제
[ ] TemporaryDirectory __exit__ 가 변환 PDF 디렉토리 정리 (정상 / 예외 / cancel 모두)
[ ] _stream_and_hash 도중 raise 시 함수 내부 except 가 부분 작성 파일 unlink
[ ] POST 핸들러의 _cache_lookup / _insert_job_queued / task_manager.register 실패 인위 mock 시 tmp_path unlink (try/finally)
[ ] _detect_source_kind 의 UNKNOWN 확장자 → POST /jobs 422 사전 거부 (분석 시작 0)
[ ] 거짓 확장자 (HWP 를 .pdf 로 rename) → libreoffice 호출 0, Doc Parse fail → upstage_parse_failed 응답
[ ] 동시 5건 pipeline 진행 시 디스크 풋프린트 < 300MB
[ ] SSE GET 에서 catch-up event 의 stage 가 jobs.current_stage 와 일치
[ ] terminal state (done/failed/cancelled) jobs row 에 SSE connect 시 즉시 catch-up event 1개 + close
[ ] keepalive heartbeat 가 15s 마다 발송 (long-running pipeline 중 SSE network 모니터 확인)
[ ] pool_size=1 + max_overflow=0 환경에서 동시 30 _enter_stage 호출 worst-case 합산 < 100ms
[ ] PRAGMA hook 이 첫 connect 1회만 발동 (pool 재사용 시 hook 중복 호출 0)
[ ] prebake script 가 analyze_to_clean_report 직접 호출 후 redact_report 강제 통과 + reports/cache_entries/samples 단일 트랜잭션 insert
[ ] uvicorn --workers 1 강제 설정 — workers 2 로 deploy 시 SSE 깨짐 재현 (negative test, deploy 룰 검증)
```

---

## 10. 미주 (plan / 후속 spec 에서 채울 빈칸)

- SQLite RETURNING 의 Railway libsqlite3 버전 확인 — Python 3.12 stdlib 의 sqlite3 는 시스템 libsqlite3 의존. python:3.12-slim 의 base image 의 libsqlite3 = 3.40+ 가정 (plan 실측 §9 첫 항목). 만약 3.35 미만이면 2-statement (UPDATE + SELECT) fallback 으로 plan 단계 보강.
- spec-9 의 classify stage = Solar chat 통합 결정 시 `_classify` 가 chat 호출. fail-fast 정합 — 별도 분기 없음.
- sweeper 주기 60s 가 너무 길다고 판단 시 30s 로 단축. 환경변수 toggle 도입 시 `OPT_IN_SWEEPER_INTERVAL_SEC=60`.
- SSE catch-up event 가 *중간 stage history* 없이 *현재 stage* 1개만 전달 — 클라가 stage 순서를 spec-3 enum 으로 알고 진행률 추정. 별도 history 보관 필요 시 후속 spec.
- DoneEvent 의 payload 에 live_report 포함하는 vs report_id 만 — 본 spec §7.1 은 *live_report 포함* 채택. SSE event payload ~100KB. GET /result 의 fallback path 가 별도. spec-10 가 wire-level 표현 결정.
- TaskManager 메모리 leak 안전판 — done callback 의 `_on_done` 이 호출되지 않는 극단 시나리오 (asyncio internals 의 task GC) 발견 시 별도 `asyncio.shield` 또는 explicit cleanup 추가.
- opt-in 모달 dismiss 4 hook (close / overlay / beforeunload sendBeacon / button) 의 동시 발사 race — 본 spec §7.3 핸들러의 first-write-wins (jobs UPDATE WHERE opt_in IS NULL) + store.pop() atomic 으로 idempotent. spec-13 가 클라 측 wiring 닫음.
- 재진입(resume) 도입 trigger = 운영 단계 (장기 운영 + Upstage 비용 누수 ↑) 진입. 도입 시 고려 항목: jobs 의 stage checkpoint 컬럼, Upstage idempotency key (현 spec-7 미적용), pipeline 의 stage 별 resume point + intermediate result 영속 저장소. 별도 spec.
- prebake script 의 별도 process — spec-7 §9 의 미주 "module-level semaphore cap 우회 가능성" 정합. 시연 중 prebake 미실행 운영 룰로 quota 경쟁 회피.
- `_detect_source_kind` 의 확장자 기반 채택 잔여 위험 = (a) 거짓 확장자 → Doc Parse fail-fast 로 사용자 안내, (b) 다중 확장자 (`.tar.gz`) → 본 wedge 의 contract 파일 형식과 무관. magic bytes 보강 trigger = 운영 단계 (예상 외 파일 빈도 ↑) 또는 보안 표면 확장 시.
- `OptInStore` 의 사용자 인증 — 현 spec 은 jobs.id (UUID v4, 122-bit entropy) 단독 식별 (spec-5 §15 정합). 운영 단계 진입 시 consent_token / sha256 proof layer 추가 검토.

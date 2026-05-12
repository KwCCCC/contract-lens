# Layer 2 — Pipeline & Comparison Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development`. 본 layer 의 trans-task race condition · trans-stage state machine 은 sequential 검증이 critical. worktree 동시 3 이지만 batch 경계에서 stop-the-world.

**Goal:** Layer 1 의 stateless 모듈을 조립하여 (1) `run_pipeline` (9 stage 순차 async) + (2) SSE pub/sub + (3) cancel/opt-in lifecycle + (4) Hybrid Retrieval (BM25+Dense+RRF) + (5) Solar per-card 비교 + (6) ReportResponse 8 Pydantic 조립 + (7) prebake (sample PDF 3건 실분석 → reports row 영속, iterative ≤3) 까지 완성. Layer 3 의 endpoint 가 직접 호출할 수 있는 표면을 제공한다.

**Architecture:** `run_pipeline(job_id)` = lifespan TaskManager 에서 `asyncio.create_task` 로 띄우는 단일 코루틴. 9 stage 순차 await + 각 stage 진입 시 `_enter_stage` 가 jobs UPDATE + StageEvent publish. 분석 코어 = `analyze_to_clean_report(file_path) -> AnalysisResult` (순수 함수) + `_analyze_with_stage_events(file_path, job_id)` (event 래퍼) — prebake CLI 와 코드 공유. SSE = in-memory `dict[job_id, asyncio.Queue]` pub/sub + DB-first commit → publish + seq dedup + EOF sentinel + subscribe-before-read.

**Tech Stack:** asyncio (TaskManager + Queue + Event + Semaphore), SQLModel (UPDATE WHERE + RETURNING + INSERT OR IGNORE), rank_bm25 + chromadb (Hybrid Retrieval), openai SDK (Solar chat), Pydantic v2 (ReportResponse 8 클래스 discriminated union).

## 포함 Spec

| Spec | 적용 범위 |
|---|---|
| spec-8 (pipeline-orchestration) | 전체 — run_pipeline + StageEvent pub/sub + TaskManager + OptInStore + cancel + restore_for_live walker + 9 stage state machine |
| spec-9 (comparison-engine) | 전체 — classify (조항 ↔ dimension 매핑) + Hybrid Retrieval + RRF + Solar per-card chat + ReportResponse 8 Pydantic + RiskSummary + AnalysisResult + NoClausesError |
| spec-15 (domain-knowledge) | 단계 (2) — sample PDF 3건 → 실제 analyze_to_clean_report → reports 영속 → §10.2 narrative table 대조 → 불일치 시 sample HTML 미세조정 → 재 prebake (최대 3 iteration) |

## 산출 디렉토리 트리 (Layer 2 종료 시 신규)

```
backend/src/app/
  pipeline/
    __init__.py
    task_manager.py          # TaskManager (dict[job_id, Task] strong ref + done callback + cancel + SIGTERM 5s grace + size 메서드)
    runner.py                # run_pipeline + _enter_stage + _mark_failed + _mark_cancelled + state machine
    stages.py                # 9 stage 함수 (parse → classify → retrieving → comparing → finalizing 등)
    source.py                # _detect_source_kind (확장자 기반) + _stream_and_hash hook
    cleanup.py               # 4단 cleanup (성공/cancel/실패/SIGTERM)
  sse/
    __init__.py
    pubsub.py                # subscribe / publish / EOF sentinel / catch-up / seq dedup
    events.py                # StageEvent Pydantic (Stage / Progress / Done / Error / Cancelled) discriminated union
    queue_size.py            # QueueFull 시 force-disconnect (EOF sentinel)
  optin/
    __init__.py
    store.py                 # OptInStore (in-memory dict[job_id, PendingOptIn]) + 60s sweeper + first-write-wins
    handler.py               # opt_in=true / false 처리 + persist 트랜잭션 (jobs UPDATE → reports INSERT → cache_entries INSERT OR IGNORE)
    restore.py               # restore_report_for_live(clean_report, parties) — Layer 1 walker 호출 wrapper
  analysis/
    __init__.py
    core.py                  # analyze_to_clean_report(file_path) -> AnalysisResult { report, parties }
    stage_events.py          # _analyze_with_stage_events (core 호출 + per-stage event emit)
    classify.py              # Solar batch chat 1회 — 조항 ↔ dimension 매핑 (classifying stage)
    retrieve.py              # Hybrid Retrieval BM25 + Dense → RRF k=60 + RRF_MIN_SCORE 임계 + _select_priority_dimensions
    compare.py               # per-card 1 chat + 통합 JSON 파싱 (comparable + severity + summary + commentary + comparisons + highlights)
    assemble.py              # ReportResponse 조립 + RiskSummary 가중합 + carded N=0 → NoClausesError
  api/models/
    report.py                # ReportResponse + 8 Pydantic (Mark / Paragraph / ClauseMetadata / 3 ComparisonCell subclass / StandardCell / PrecedentCell / StatCell / Comparisons / ClauseCard / RiskSummary) — 단일 파일
    sse.py                   # StageEvent Pydantic + json-schema dump (Layer 3 의 schema 도구 입력)
  prebake/
    sample_cli.py            # `python -m app.prebake.sample_cli` (sample PDF 3 → analyze_to_clean_report → redact_report (P-1~P-5) → reports INSERT, iterative ≤3, narrative diff report)

backend/tests/
  pipeline/                  # run_pipeline state machine + cancel matrix + cleanup
  sse/                       # pub/sub + catch-up + seq dedup + EOF sentinel
  optin/                     # store + persist transaction + sweeper
  analysis/                  # classify (mock Solar) + retrieve (real Chroma + BM25) + compare (mock Solar) + assemble (NoClausesError, RiskSummary)
```

## Task 목록

각 task 의 코드 + acceptance test 는 `tasks/layer-2/T2-*.todo.md` (Plan 2-step).

| Task | 1줄 설명 | spec_refs | depends_on |
|---|---|---|---|
| T2-01-report-response-models | `api/models/report.py` 8 Pydantic 클래스 단일 파일 + json schema dump 호환 + Mark/Paragraph/ClauseMetadata/StandardCell/PrecedentCell/StatCell/Comparisons/ClauseCard/RiskSummary | spec-10 §7.1, spec-9 D-5 | T1-16 (DIMENSION_META) |
| T2-02-sse-events-models | `sse/events.py` 5종 Annotated Discriminated Union (Stage/Progress/Done/Error/Cancelled) + SSE event name 1:1 | spec-10 §7.2, spec-8 §3.2 | T2-01 |
| T2-03-task-manager | `pipeline/task_manager.py` dict[job_id, Task] strong ref + done callback + cancel = task.cancel() + SIGTERM 5s grace + `.size()` read-only | spec-8 D-3, spec-14 D-3 | T0-09 (lifespan) |
| T2-04-sse-pubsub | `sse/pubsub.py` in-memory `dict[job_id, asyncio.Queue]` + publish + subscribe-before-read + seq dedup + QueueFull → EOF sentinel force-disconnect | spec-8 D-2 | T2-02 |
| T2-05-stage-machine | `pipeline/runner.py` `_enter_stage` (UPDATE WHERE status='running' + current_stage_started_at = CURRENT_TIMESTAMP + RETURNING) + `_transition_running` (rowcount=0 → RuntimeError) + `_mark_failed` + `_mark_cancelled` (WHERE status IN ('queued','running')) | spec-8 §3.3, §4.3 | T2-03 |
| T2-06-source-detect | `pipeline/source.py` `_detect_source_kind` (확장자 기반: pdf / docx / hwp / hwpx) + UNKNOWN 시 사전 422 + `_stream_and_hash` 안전판 (내부 except 로 tmp file cleanup) | spec-8 §5.2 | T1-14 (sha256_stream) |
| T2-07-cleanup-4-stage | `pipeline/cleanup.py` 4단 cleanup (성공 / cancel / 실패 / SIGTERM) — 디스크 tmp 파일 삭제 + 메모리 해제 + OptInStore TTL 적용 | spec-8 D-4 | T2-06 |
| T2-08-analyze-core | `analysis/core.py` `analyze_to_clean_report(file_path) -> AnalysisResult { report, parties }` — parse → extract → classify (Layer 1 Upstage 호출 4종) → classify_dim (T2-09) → retrieve (T2-10) → compare (T2-11) → assemble (T2-12) → carded N=0 → NoClausesError | spec-9 D-5, spec-8 D-1 | T2-01, T1-06~T1-10 (Upstage 4모듈+embed) |
| T2-09-classify-dimensions | `analysis/classify.py` Solar batch chat 1회 — 조항 ↔ dimension 매핑 (classifying stage 의미 재정의) + prompt 안전 룰 7 (risk-critical bias) + `dimension_keys_raw: list[str]` + `normalized()` silent drop + WARN log + temperature=0 + JSON mode | spec-9 D-1, §7.4 | T1-09 (chat), T1-16 (DIMENSION_META) |
| T2-10-hybrid-retrieve | `analysis/retrieve.py` BM25 (Layer 1 Bm25Indexes) + Dense (Chroma) → RRF k=60 + RRF_MIN_SCORE 임계 + `_select_priority_dimensions` (risk-critical 우선) + `_expand_standards_bm25` (base_id → chroma_id N 확장) | spec-9 D-2, §4.5 | T1-10 (embed), T1-19 (retrieval post), T1-20 (bm25) |
| T2-11-solar-compare | `analysis/compare.py` per-card 1 chat + JSON mode + temperature=0 + 통합 출력 (comparable + severity + summary + commentary + comparisons + highlights) + prompt contract 10 안전 룰 | spec-9 D-3, §7.5 | T1-09 |
| T2-12-assemble-report | `analysis/assemble.py` ReportResponse 조립 + RiskSummary 가중합 (red×3 + amber×1 → low/medium/high) + carded N=0 → NoClausesError raise | spec-9 D-4 | T2-01, T2-09, T2-10, T2-11 |
| T2-13-stage-events-wrapper | `analysis/stage_events.py` `_analyze_with_stage_events` — core 호출 + 각 stage 진입 시 `_enter_stage` + retrieving stage 의 per-item running + done 양쪽 emit (ItemDrilldown 의 "검색 완료" source) | spec-8 §2.5, spec-13 Q9 | T2-08, T2-05 |
| T2-14-run-pipeline | `pipeline/runner.py` `run_pipeline(job_id)` 메인 루프 — `_stream_and_hash` → cache lookup → classify (contract type) → `_analyze_with_stage_events` → NoClausesError catch (failed + RFC 7807 ProblemDetails 영속) → finalizing → done | spec-8 §2.1 | T2-08, T2-13, T1-15 (cache repo), T2-07 |
| T2-15-optin-store | `optin/store.py` OptInStore (in-memory dict[job_id, PendingOptIn]) + 60s sweeper + first-write-wins idempotency + PendingOptIn.parties 별개 필드 (ReportResponse 안에 두지 않음) | spec-8 D-5, spec-10 Q1 | T2-03 |
| T2-16-optin-persist | `optin/handler.py` opt_in=true 트랜잭션 (jobs UPDATE 먼저 → reports INSERT → cache_entries INSERT OR IGNORE) + 3-statement 단일 트랜잭션 | spec-8 §7.3, spec-4 D-3 | T2-15, T1-15 |
| T2-17-restore-walker-bind | `optin/restore.py` `restore_report_for_live(clean_report, parties)` — Layer 1 walker 호출 wrapper + jobs.status / completed_at 기반 410 분기 source | spec-8 §7.1, spec-10 §6.1 | T1-03, T2-15 |
| T2-18-pipeline-complete-optin | `_complete_pipeline_pending_optin` — pipeline done 시 OptInStore 등록 + opt_in 결정 timeout 30분 + 미결정 결과 source-of-truth = OptInStore (영속 0) | spec-8 §7.1, spec-5 D-2 | T2-14, T2-15 |
| T2-19-cancel-matrix | cancel 404/409 매트릭스 (unknown / done / failed / queued / running 별 응답) — Layer 3 endpoint 가 직접 호출하는 helper 함수 | spec-8 §4.3, spec-10 Q3 | T2-05 |
| T2-20-prebake-sample-iterative | `prebake/sample_cli.py` — sample PDF 3 → analyze_to_clean_report → redact_report (P-1~P-5) → reports INSERT (id = samples.prebaked_report_id) + narrative diff (§10.2 매트릭스 비교) + 불일치 시 종료 + 운영자가 HTML 조정 후 재실행 | spec-15 §3.6 단계 (2), spec-5 P-1~P-5 | T2-14, T1-25 (sample HTML 초안) |
| T2-21-sample-html-tuning | sample HTML 3건 narrative 미세조정 (T2-20 iteration ≤3) — 사람 단계 task, blocked.md 자동 발동 | spec-15 §10.2 iterative | T2-20 |

총 21 task. batch:

- batch A (도식 + base 모델): T2-01, T2-02, T2-03 (3 동시)
- batch B (state machine + sse 인프라): T2-04, T2-05, T2-06 (cap 3)
- batch C (cleanup + sse 안전판): T2-07, T2-15
- batch D (분석 코어 컴포넌트, 병렬): T2-09, T2-10, T2-11 (3 동시, 의존 분리 가능)
- batch E (조립): T2-08, T2-12, T2-13
- batch F (pipeline 메인): T2-14, T2-16, T2-17
- batch G (옵트인 결합): T2-18, T2-19
- batch H (prebake + sample tuning): T2-20 → T2-21 (sequential, iteration)

## Layer 2 DoD

- [ ] **G-1 acceptance**: 모든 T2-* acceptance test 통과 — 특히
  - cancel matrix: queued cancel → 200 + cancelled, running cancel → 200 + cancelled, done cancel → 409, failed cancel → 409, unknown cancel → 404
  - opt_in=true → reports row 영속 + cache_entries 등재 + OptInStore 제거
  - opt_in=false → OptInStore 제거 + reports 영속 없음
  - SSE catch-up race: subscribe 시점에 queued 인 event 가 catch-up 으로 들어옴 + 이후 publish 와 dedup
  - QueueFull (slow consumer): EOF sentinel force-disconnect 발동 + DB 측 jobs 는 영향 없음
  - NoClausesError: RFC 7807 ProblemDetails 영속 + Layer 3 가 410 으로 노출 가능
- [ ] **G-2 unit**:
  - `uv run pytest tests/pipeline tests/sse tests/optin tests/analysis -v` 통과
  - Solar chat / Upstage 호출은 `httpx.MockTransport` + 사전 녹화된 fixture JSON 사용
  - Chroma 는 실파일 + 테스트 시드 (T1-22~T1-24) 사용
- [ ] **G-3 lint/type**: 추가된 모듈 (`pipeline`, `sse`, `optin`, `analysis`, `prebake/sample_cli.py`) mypy strict + ruff clean
- [ ] **G-4 spec-checklist**:
  - spec-8 §3.2 의 9 stage 순서 (queued → parsing → classifying → extracting → retrieving → comparing → finalizing → done; cancel/failed terminal) 와 runner.py 의 stage 함수 호출 순서 1:1
  - spec-9 §7.1 ReportResponse JSON schema dump 가 spec-10 §7.x 의 Pydantic 표와 1:1 (자동 비교 스크립트)
  - spec-9 D-4 가중합: red 1 amber 0 → medium, red 0 amber 4 → medium, red 2 amber 0 → high (단위 테스트 4 case)
  - spec-8 D-2 의 SSE QueueFull → EOF sentinel → 404 force-disconnect 가 *서버 측 jobs.status 변경 없이* 작동
  - spec-15 §10.2 narrative diff: sample 1/2/3 의 carded N + summary 라인 + risk_summary.total_clauses 가 §10.5 매트릭스와 일치 (T2-20 출력 검증)
- [ ] **prebake 통합 검증**:
  - `python -m app.prebake.sample_cli --workers=1` 실행 → reports 테이블에 3 row 적재 (id = sample.prebaked_report_id) + narrative diff PASS
  - `python -m app.prebake.sample_cli --rerun-only` → 변경 없음 (idempotent)
- [ ] **race 테스트**:
  - subscribe-before-read: 1000회 반복 (asyncio.gather) 에서 sequence loss 0
  - opt_in race: 동일 job_id 에 opt_in=true / false 동시 호출 → first-write-wins, late write 무영향

## Layer 3 진입 조건

- Layer 2 DoD 모두 [x]
- `tasks/layer-2/` 의 모든 `T2-*.done.md` 존재
- `reports` 테이블에 sample 3 row 영속
- prebake 가 idempotent (rerun 시 row 추가 없음)
- `scripts/advance-layer.sh 3` exit 0

## 주요 의존 spec 인용

- spec-8 §7.1: `restore_report_for_live(clean_report, entry.parties)` — parties 는 `PendingOptIn` 의 *별개 필드*, ReportResponse 안에 두지 않음. PII leak 방어.
- spec-9 §4.5: `_select_priority_dimensions` — 다중 dimension 카드의 risk silent miss 방어. risk_critical 우선.
- spec-9 §7.4: classify Solar 호출 시 prompt 안전 룰 7 — 위약/해고/경업 키워드 우선 매핑. silent miss 시 WARN log.
- spec-15 §10.5.1 sample HTML 측 PII: 가공 인적 정보 (이름 등) 가 spec-5 P-1~P-5 prebake PII 룰과 정합. `redact_report` 가 prebake 측 마스킹 발동.
- spec-15 §3.6 단계 (2): 최대 3 iteration — narrative diff 가 매트릭스와 불일치 시 sample HTML 조정 → 재 prebake. 3 iteration 후 미달이면 운영자 호출.
- spec-13 Q9: retrieving stage 의 per-item running + done 양쪽 emit — ItemDrilldown 의 "검색 완료" 표시 source. 본 layer T2-13 가 emit 책임.

## 산출물 검증 명령

```bash
cd backend
uv run pytest tests/pipeline tests/sse tests/optin tests/analysis -v
uv run mypy --strict src/app/pipeline src/app/sse src/app/optin src/app/analysis
uv run ruff check src/app/pipeline src/app/sse src/app/optin src/app/analysis

# prebake sample (실 Upstage API 호출, .env 필요)
uv run python -m app.prebake.sample_cli
sqlite3 ../data/contract.db "SELECT id, sha256, status, char_length(clean_report) FROM reports WHERE id IN (SELECT prebaked_report_id FROM samples);"
# narrative diff report 출력 확인

# spec checklist + drift
../scripts/verify-task.sh layer-2
../scripts/advance-layer.sh 3
```

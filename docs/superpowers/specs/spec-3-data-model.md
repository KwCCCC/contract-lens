# Spec 3 — Data Model

계약돋보기 backend 의 영속 데이터 모델 (SQLite + JSON1). spec-1 §13 이 spec-3 로 위임한 항목 (`jobs` / `cache_entries` / `reports` / `samples` 테이블 컬럼 정의, 인덱스, retention 쿼리) 의 단일 진실 공급원.

본 spec 가 닫는 범위:
- 6 테이블 (jobs / cache_entries / reports / samples / aggregated_stats / cost_events) 의 컬럼·타입·제약
- PK / FK (ON DELETE 정책 포함) / 인덱스
- jobs state machine + stage 추적 (Tier 1 / Tier 2 두 진입 경로 포함)
- reports 의 JSON 컬럼 정책
- cache 와 report 의 lifecycle 분리 (prebake vs user)
- retention 쿼리
- timestamp 표준
- SQLite 런타임 PRAGMA (foreign_keys / journal_mode / synchronous)
- race-safe write 패턴 (atomic increment, INSERT OR IGNORE)
- SQLModel 클래스 스케치
- Alembic migration 전략

위임 (본 spec 가 닫지 않는 범위):
- PII 마스킹 룰 → spec-5
- 표준조항 / 판례 / 통계의 reference 스키마 → spec-6 (별도 테이블·파일 fixture)
- RAG 인덱스 (Chroma collection / BM25) 의 데이터 구조 → spec-9
- Tier 1 / Tier 2 분기 세부 흐름 → spec-4
- (ip_hash 컬럼·DAILY_SALT 는 spec-4 D-6 + spec-5 D-4 로 폐지)

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | 테이블 구성 | 6개 — jobs / cache_entries / reports / samples / aggregated_stats / cost_events. aggregated_stats = spec-5 §8 의 가명 통계 영구 보존, cost_events = spec-14 §4 의 Upstage 비용·통계 추적 (독립 테이블, FK 없음). `daily_usage` 미도입 (per-IP cap 미도입 — spec-4 D-6). `report_clauses` / `report_events` 등 정규화 강화도 미도입 |
| D-2 | PK 전략 | UUID v4 (`uuid.uuid4().hex`) — std lib only, SQLModel `Field(default_factory=...)` 한 줄. samples 는 사람 읽기 slug string PK. cache_entries 는 sha256 hex PK |
| D-3 | jobs state machine + stage | 5-state (queued / running / done / failed / cancelled) + `current_stage` enum + `last_event_seq` + `error_code` / `error_message`. jobs row 가 SSE 의 source-of-truth |
| D-4 | reports 정규화 깊이 | 통째 JSON (`id` / `created_at` / `report_json`). 카드 리스트 화면이 없으므로 메타 정규화 컬럼 미도입. JSON1 generated column 으로 후행 인덱스 추가 가능성만 열어둠 |
| D-5 | cache_entries ↔ reports 관계 | FK (`cache_entries.report_id` → `reports.id`). 중복 저장 없음, prebake 식별은 `reports.id IN (SELECT prebaked_report_id FROM samples)` 로 |
| D-6 | jobs.cache_key dangling 방어 | `ON DELETE SET NULL` + SQLite PRAGMA `foreign_keys=ON` 매 connection 강제. cache_entries 가 retention 으로 사라져도 jobs row 는 살아남고 cache_key 만 NULL |
| D-7 | Tier 1 cache hit 시 jobs row | jobs row 를 status=done / current_stage=done / started_at=completed_at=NOW 로 직접 insert. jobs 가 source-of-truth 인 invariant 보존. per-IP cap 카운트는 미적용 (Upstage 호출 0) |
| D-8 | 런타임 PRAGMA | `foreign_keys=ON` + `journal_mode=WAL` + `synchronous=NORMAL` 강제. write race / read-write 동시성 / FK enforcement 한 번에 해결 |
| D-9 | race-safe write 패턴 | 카운터 류 (`last_event_seq`, `hit_count`) 는 `SET col = col + 1` atomic UPDATE 강제. read-modify-write 금지. cache_entries / reports 동시 race 는 `INSERT OR IGNORE` |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 2. ER 다이어그램

```
┌──────────────────────────────────────────┐         ┌────────────────────────────────────┐
│ jobs                                     │         │ cache_entries                      │
│ ────────────────────────────────────────│         │ ──────────────────────────────────│
│ id                       TEXT PK (uuid4)│         │ cache_key       TEXT PK (sha256)  │
│ status                   TEXT NOT NULL  │         │ report_id       TEXT FK NOT NULL  ├──┐
│ current_stage            TEXT NOT NULL  │         │ created_at      DATETIME NOT NULL │  │
│ current_stage_started_at DATETIME NULL  │         │ hit_count       INTEGER NOT NULL  │  │
│ last_event_seq           INTEGER NOT NULL│        │ last_hit_at     DATETIME NULL     │  │
│ cache_key                TEXT NULL FK ─┐│         │                                    │  │
│ report_id                TEXT NULL FK ─│┼─────────┘                                    │  │
│ error_code               TEXT NULL     ││                                              │  │
│ error_message            TEXT NULL     ││         ┌────────────────────────────────┐   │  │
│ opt_in                   BOOLEAN NULL  ││         │ reports                        │<──┘  │
│ consent_ack_at           DATETIME NOT NULL│      │ ──────────────────────────────│      │
│ created_at               DATETIME NOT NULL│      │ id            TEXT PK (uuid4) │<─────┘
│ started_at               DATETIME NULL    │      │ report_json   TEXT NOT NULL   │
│ completed_at             DATETIME NULL    │      │ created_at    DATETIME NOT NULL│
└────────────────────────────────────────┘  │      └────────────────────────────────┘
                                             │
                                             │                       ▲
                                             │                       │
                                             │         ┌─────────────┴────────────────────┐
                                             │         │ samples                          │
                                             │         │ ────────────────────────────────│
                                             │         │ id                 TEXT PK       │ (slug)
                                             │         │ title              TEXT NOT NULL │
                                             │         │ industry           TEXT NOT NULL │
                                             │         │ contract_type      TEXT NOT NULL │
                                             │         │ description        TEXT NOT NULL │ (카드 한 줄 요약, spec-10)
                                             │         │ risk_summary       TEXT NOT NULL │ (카드 위험 라벨, spec-13)
                                             │         │ prebaked_report_id TEXT FK NOT NULL│
                                             │         │ display_order      INTEGER NOT NULL│
                                             │         │ created_at         DATETIME NOT NULL│
                                             │         └──────────────────────────────────┘
                                             │
                                             └─── jobs.cache_key FK → cache_entries.cache_key (nullable)

┌──────────────────────────────────────┐
│ cost_events  (독립, FK 없음)         │
│ ────────────────────────────────────│
│ id           INTEGER PK AUTOINCREMENT│
│ created_at   DATETIME NOT NULL       │
│ api          TEXT NOT NULL           │
│ model        TEXT NOT NULL           │
│ stage        TEXT NOT NULL           │
│ mode         TEXT NOT NULL           │
│ latency_ms   INTEGER NOT NULL        │
│ tokens_in    INTEGER NULL            │
│ tokens_out   INTEGER NULL            │
│ cost_usd     REAL NOT NULL           │
│ success      BOOLEAN NOT NULL        │
│ job_id       TEXT NULL  (no FK)      │
└──────────────────────────────────────┘
```

관계 요약:
- `jobs.report_id` → `reports.id` (NULL until pipeline 완료)
- `jobs.cache_key` → `cache_entries.cache_key` (NULL until cache 결정. Tier 1 hit 시 즉시 set, Tier 2 완료 시 새 cache_entries 와 함께 set)
- `cache_entries.report_id` → `reports.id` (NOT NULL — cache 가 있으면 report 도 있어야 함)
- `samples.prebaked_report_id` → `reports.id` (NOT NULL)

---

## 3. 테이블 정의

### 3.1 jobs

분석 작업 단위. row 는 한 번 만들어진 후 status / current_stage / last_event_seq / completed 컬럼만 갱신.

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| id | TEXT | PK | UUID v4 hex (32자). URL 노출 |
| status | TEXT | NOT NULL | enum: queued / running / done / failed / cancelled |
| current_stage | TEXT | NOT NULL | enum: queued / format_conversion / parsing / extracting / classifying / retrieving / comparing / assembling / done / error |
| current_stage_started_at | DATETIME | NULL | 현 stage 진입 시각. queued 상태에서는 NULL, 첫 stage 진입 시 `_enter_stage` (spec-8 §3.3) 가 `CURRENT_TIMESTAMP` 로 SET. `StageEvent.started_at` (spec-10 §5.1) source |
| last_event_seq | INTEGER | NOT NULL DEFAULT 0 | 마지막 발송한 SSE event 의 monotonic counter. Last-Event-ID 재연결 catch-up base |
| cache_key | TEXT | NULL, FK → cache_entries.cache_key ON DELETE SET NULL | Tier 1 hit 또는 Tier 2 완료 후 set. cache_entries 가 retention 으로 삭제되면 자동 NULL |
| report_id | TEXT | NULL, FK → reports.id | pipeline 완료 후 set |
| error_code | TEXT | NULL | failed 시 set. RFC 7807 type 의 fragment (예: `upstage_5xx`) |
| error_message | TEXT | NULL | 사용자 표시 메시지. PII 미포함 |
| opt_in | BOOLEAN | NULL | spec-5 §6 의 사용자 동의 결정. NULL=미결정 / true=동의 (영속) / false=거부 (즉시 폐기). startup cleanup (§5 룰 (1)) 이 NULL 인 done jobs 를 false 로 일괄 마킹 |
| consent_acknowledged_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | spec-5 §9.5 의 위탁 고지 동의 audit trail. jobs row insert 시점에 자동 기록. NULL 은 invariant 위반 |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | row insert 시각 |
| started_at | DATETIME | NULL | queued → running 전이 시각 |
| completed_at | DATETIME | NULL | terminal state (done / failed / cancelled) 도달 시각 |

**state machine**:
```
[Tier 2 path]
queued ──> running ──> done       (terminal)
   │           │
   │           ├──> failed        (terminal)
   │           └──> cancelled     (terminal)
   └──> cancelled                 (terminal, pipeline 시작 전 abort)

[Tier 1 cache hit path]
(initial insert) ──> done         (terminal, status=done / current_stage=done 으로 직접 insert)
```

- Tier 2 의 initial state = `queued`. 일반적 흐름.
- Tier 1 cache hit (D-7) 은 jobs row 를 **`status=done`, `current_stage=done`, `started_at=completed_at=NOW`, `report_id=캐시 hit report_id`, `cache_key=hit 키`** 로 직접 insert. queued/running 단계를 거치지 않음. spec-4 가 트랜잭션 경계 정의.
- terminal 전이 시 `completed_at = NOW`
- `queued → running` 시 `started_at = NOW`
- 모든 전이는 `app.repositories.jobs.transition(job_id, from_status, to_status)` 단일 함수를 통해 (낙관적 락 `UPDATE ... WHERE status = from_status` 패턴 — `to_status` 가 새 값이라 비교는 from_status 로)

**race-safe write 패턴 (D-9)**:
카운터 컬럼 (`last_event_seq`, `cache_entries.hit_count`) 는 read-modify-write 금지. atomic UPDATE 로만:
```sql
UPDATE jobs SET last_event_seq = last_event_seq + 1 WHERE id = ?;
UPDATE cache_entries SET hit_count = hit_count + 1, last_hit_at = CURRENT_TIMESTAMP WHERE cache_key = ?;
```
SQLite 의 row lock + WAL 의 writer 직렬화로 lost update 차단. 본 spec 가 invariant 만 선언하고 강제 구현은 spec-8 (pipeline orchestration).

**current_stage 와 status 의 관계**:
- `status=queued` 일 때 `current_stage='queued'`
- `status=running` 일 때 `current_stage ∈ {format_conversion, parsing, extracting, classifying, retrieving, comparing, assembling}`
- `status=done` 일 때 `current_stage='done'`
- `status=failed` 일 때 `current_stage='error'` (직전 stage 는 error_code 의 prefix 로 추정 가능. 정확 추적 필요 시 후속 spec 에서 별도 컬럼)
- `status=cancelled` 일 때 `current_stage` 는 cancel 직전 stage 값 그대로 (디버깅용)

### 3.2 cache_entries

`sha256(upload_bytes)` → `report_id` 매핑. spec-1 §4 Tier 1 의 진입점.

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| cache_key | TEXT | PK | sha256 hex (64자). upload bytes 의 SHA-256 |
| report_id | TEXT | NOT NULL, FK → reports.id | 같은 cache_key 에 대한 분석 리포트 |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | cache insert 시각. retention 기준 |
| hit_count | INTEGER | NOT NULL DEFAULT 0 | Tier 1 hit 시 +1. UPDATE 시 무락으로 race 가능하나 정확성보다 분석 용도 |
| last_hit_at | DATETIME | NULL | 마지막 Tier 1 hit 시각 |

**Tier 1 hit 흐름** (spec-1 §4):
```sql
SELECT report_id FROM cache_entries WHERE cache_key = ?;
-- hit 시 (atomic increment — D-9)
UPDATE cache_entries SET hit_count = hit_count + 1, last_hit_at = CURRENT_TIMESTAMP WHERE cache_key = ?;
SELECT report_json FROM reports WHERE id = ?;
```

**Tier 2 동시 race 처리 (D-9)**: 같은 cache_key 에 대해 두 사용자가 거의 동시에 Tier 2 완료 시 양쪽 다 `cache_entries` INSERT 시도. SQLite UNIQUE 제약으로 후승자가 실패하면 사용자에게 에러가 보이는 게 부적절. 따라서:
```sql
INSERT OR IGNORE INTO cache_entries (cache_key, report_id, created_at, hit_count)
VALUES (?, ?, CURRENT_TIMESTAMP, 0);
```
후승자의 INSERT 는 silently skip. 후승자의 reports row 는 어디서도 참조되지 않는 orphan 이 되어 §5 retention (4) 가 7일 후 정리. 후승자의 jobs.report_id 는 자기가 새로 만든 report_id 를 그대로 유지 (사용자에게 일관된 응답). 같은 콘텐츠라 사용자 영향 없음.

### 3.3 reports

분석 결과 JSON 본체. immutable, 한 번 insert 후 read-only.

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| id | TEXT | PK | UUID v4 hex |
| report_json | TEXT | NOT NULL | JSON. spec-9 / spec-10 의 `ReportResponse` Pydantic 모델 `.model_dump_json()` 결과 |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | row insert 시각. retention 기준 |

**schema source-of-truth**: spec-10 의 Pydantic `ReportResponse`. DB 는 schema-less, write 시 dump / read 시 `.model_validate_json()`.

**JSON1 generated column 안전판**: 필요 시 후행 ALTER 로 추가 가능 (예: `risk_level GENERATED ALWAYS AS (json_extract(report_json, '$.summary.risk_level')) STORED`). 본 spec 에선 추가 안 함.

### 3.4 samples

Mode A (샘플 직접 조회) 진입점. seed 단계 (spec-1 §9) 에서 prebake 와 함께 적재. 사람이 손으로 관리하는 fixture row.

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| id | TEXT | PK | slug string. URL 직접 노출 (예: `sample_part_time_cafe`) |
| title | TEXT | NOT NULL | 카드 표시명 (예: "카페 아르바이트 근로계약서") |
| industry | TEXT | NOT NULL | 업종 코드 (예: `food`, `retail`). spec-6 의 코드 표 참조 |
| contract_type | TEXT | NOT NULL | 계약 종류 (예: `part_time_employment`). spec-6 |
| description | TEXT | NOT NULL | 한 줄 요약 (카드 미리보기). `SamplesListResponse.items[].description` (spec-10 §7.2) source |
| risk_summary | TEXT | NOT NULL | 위험 라벨 ("판례상 위험 3건" 식). SampleCard 시각 (spec-13 §11.3) source |
| prebaked_report_id | TEXT | NOT NULL, FK → reports.id | prebake 단계에서 생성한 report |
| display_order | INTEGER | NOT NULL DEFAULT 0 | 카드 노출 순서 |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | seed 시각 |

prebake 시 `samples.id` 는 `samples.yaml` (spec-1 §9) 에 손으로 적힌 slug 를 사용.

### 3.5 aggregated_stats

spec-5 §8 의 가명 통계 영구 보존 테이블. 사용자 opt-in=true 분석 결과를 가드레일 8 룰 통과한 row 로 추출 후 영구 보존. FK 없음 (독립 테이블).

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| id | TEXT | PK | UUID v4 hex |
| industry | TEXT | NOT NULL | spec-6 enum |
| contract_type | TEXT | NOT NULL | spec-6 enum |
| dimension_key | TEXT | NOT NULL | spec-15 §4 의 10 dimension enum: `wage_weekly_rest` / `annual_leave` / `probation` / `penalty_predetermined` / `dismissal` / `contract_period` / `non_compete` / `overtime_premium` / `social_insurance` / `severance_pay`. 식별자 dimension (`business_id`, `*_name`) 금지 — spec-5 §8.1 룰 2 |
| bucket | TEXT | NOT NULL | 예: `15-20h`, `9620-10000`, `2` |
| count | INTEGER | NOT NULL | k-anonymity ≥ 5 강제 (spec-5 §8.1 룰 1) |
| snapshot_id | TEXT | NOT NULL | publish 단위 (예: `2026-Q2`). spec-5 §8.1 룰 8 (차분 공격 완화) |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | publish 시각 |

UNIQUE (industry, contract_type, dimension_key, bucket, snapshot_id).

**retention**: 영구 보존. spec-3 §5 의 retention 쿼리에서 제외 (cache_entries / reports / jobs 만 정리).

**spec-5 가 닫은 가드레일 8 룰** (어길 수 없음, spec-6 가 추출 룰 정해도 이 룰 안에서만):
1. k-anonymity ≥ 5
2. 차원 화이트리스트 + 식별자 dimension 금지
3. bucket 단위 강제 (continuous → bin)
4. outlier 자동 제거 (상·하위 5% trimmed mean)
5. 텍스트 quote 0
6. 시간 축 generalize (분기 단위)
7. 사이드 채널 차단 (cache_key·report_id·운영 메타 publish 안 함)
8. 차분 공격 완화 (snapshot batch publish + prev 차분 < k 시 보류)

### 3.6 cost_events

spec-14 §4 의 Upstage 비용·통계 영속. 매 Upstage 호출 후 client wrapper 가 fire-and-forget INSERT. FK 없음 (jobs 삭제돼도 통계 유지). 30일 retention.

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| id | INTEGER | PK AUTOINCREMENT | 순차 ID. 분량이 작아 BIGINT 불필요 |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | 호출 시각 |
| api | TEXT | NOT NULL | `document-parse` / `information-extract` / `document-classification` / `solar-pro-3` / `embedding-passage` / `embedding-query` / `rerank` |
| model | TEXT | NOT NULL | `solar-pro-3` / `embedding-passage` / `embedding-query` / `rerank-1` / Parse·Extract·Classify 는 api 명과 동일 |
| stage | TEXT | NOT NULL | spec-14 §3.3 의 stage 라벨 (`parse` / `extract` / `classify` / `match` / `synth` / `prebake` / `pipeline` / `sweeper`) |
| mode | TEXT | NOT NULL | `A` (샘플 직접 조회) / `B` (사용자 업로드) |
| latency_ms | INTEGER | NOT NULL | 호출 latency |
| tokens_in | INTEGER | NULL | `usage.prompt_tokens`. Parse / Extract / Classify 는 NULL |
| tokens_out | INTEGER | NULL | `usage.completion_tokens`. Solar Chat 만 NOT NULL |
| cost_usd | REAL | NOT NULL | spec-7 의 `_price(api, resp)` 결과 |
| success | BOOLEAN | NOT NULL | 호출 성공 여부 |
| job_id | TEXT | NULL | jobs.id 참조 (FK 없음 — jobs 삭제돼도 통계 유지). prebake 시 NULL |

INSERT 패턴 (spec-14 §3.4):

```python
asyncio.create_task(_insert_cost_event(api, stage, mode, job_id,
                                       latency_ms, tokens_in, tokens_out,
                                       cost_usd, success))
```

INSERT 실패 시 본 흐름 무영향 (`log.warning("cost_events.insert.failed", ...)` 만).

### 3.7 SQLite 런타임 PRAGMA (D-8)

본 spec 의 schema 와 race 처리가 작동하려면 매 connection 에 다음 PRAGMA 가 적용돼야 함. SQLite 의 기본값은 본 spec 의 가정과 다름.

| PRAGMA | 값 | 이유 |
|---|---|---|
| `foreign_keys` | `ON` | SQLite 기본 OFF. `ON DELETE SET NULL` (D-6) 이 작동하려면 ON 필수. OFF 면 FK 제약이 silently 무시 → dangling 발생 |
| `journal_mode` | `WAL` | reader-writer 비차단 동시성. SSE GET catch-up read 와 pipeline UPDATE write 의 동시 진행 보장. SQLITE_BUSY 위험 제거 |
| `synchronous` | `NORMAL` | WAL 과 짝. write 속도 ↑, 전원 손실 시 마지막 commit 손실 가능성 (해커톤 환경에서 무시 가능) |

**적용 위치**: SQLAlchemy async engine 의 `connect` 이벤트 hook 으로 매 connection 마다 강제.

```python
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(settings.DATABASE_URL, ...)

@event.listens_for(engine.sync_engine, "connect")
def _set_sqlite_pragma(dbapi_conn, _):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.execute("PRAGMA synchronous = NORMAL")
    cursor.close()
```

`journal_mode=WAL` 은 DB 파일에 영구 기록되므로 사실 1회만 set 하면 충분하나, idempotent 라 매 connection 반복해도 비용 0. `foreign_keys` 는 connection-scoped 라 매번 set 필수.

**connection 모델**: spec-1 §1 의 단일 워커 + asyncio 환경에선 단일 글로벌 async engine + `NullPool` 또는 `pool_size=1` 패턴이 자연. writer-writer 직렬화가 자연스럽게 보장돼 SQLITE_BUSY 회피. 정확한 pool 설정은 spec-8 (pipeline-orchestration) 가 닫음.

**WAL 의 snapshot isolation 영향**: 한 read tx 안에선 자기 시작 시점 commit 까지만 보임. 본 spec 의 read 패턴 (단발 GET, < 1ms tx) 에선 실용적 stale 없음. 자세한 분석은 grill 라운드 3 의 결과 참고.

---

## 4. 인덱스

SQLite 의 PK 는 자동 인덱스. 추가로:

| 인덱스 | 테이블 | 컬럼 | 용도 |
|---|---|---|---|
| `idx_jobs_status_created` | jobs | (status, created_at DESC) | retention 쿼리 + 진행 작업 catch-up |
| `idx_jobs_status_optin` | jobs | (status, opt_in) | spec-5 §6.3 의 startup cleanup `WHERE status='done' AND opt_in IS NULL` 가속 |
| `idx_cache_entries_created` | cache_entries | (created_at) | retention 쿼리 |
| `idx_reports_created` | reports | (created_at) | retention 쿼리 |
| `idx_samples_order` | samples | (display_order) | Mode A 카드 정렬 |
| `idx_agg_stats_filter` | aggregated_stats | (industry, contract_type, dimension_key, snapshot_id) | 4단 비교 패널의 "통계 분포" query 가속 |
| `idx_cost_events_created_api` | cost_events | (created_at, api) | spec-14 §4.4 admin 집계 query (api 별 합·평균) |
| `idx_cost_events_created_stage` | cost_events | (created_at, stage) | spec-14 §4.4 stage 별 집계 |

`samples.prebaked_report_id` 는 FK 자동 인덱스 미생성 (SQLite). retention 쿼리의 `NOT IN` 절에 들어가므로 별도 인덱스 권장:

| 인덱스 | 테이블 | 컬럼 | 용도 |
|---|---|---|---|
| `idx_samples_prebaked_report` | samples | (prebaked_report_id) | retention `NOT IN` subquery 가속 |

데이터 규모 (해커톤 ~100 jobs / day) 가 작아 인덱스 효과 미미하지만 SQL 표현력 명확화 차원에서 명시.

---

## 5. Retention 쿼리

spec-1 §11 의 `JOB_RETENTION_DAYS=7`. lifespan startup 또는 일 1회 cron 으로 실행. prebake 항목은 영구 보존.

```sql
-- 1a. 종결되지 않은 stale jobs 표시 (전회 deploy 의 in-flight)
UPDATE jobs
SET status = 'cancelled', current_stage = 'error',
    error_code = 'app_restart',
    error_message = '서버 재시작으로 분석이 중단되었습니다. 다시 업로드해주세요.',
    completed_at = CURRENT_TIMESTAMP
WHERE status IN ('queued', 'running');

-- 1b. spec-5 §6.3 startup cleanup — opt-in 미결정 done jobs 를 effective opt-out 으로 일괄 종결
--     (메모리 clean report 가 process restart 로 소실됐으므로 결정 불가 = opt-out)
UPDATE jobs
SET opt_in = false
WHERE status = 'done' AND opt_in IS NULL;

-- 2. 7일 지난 jobs 삭제
DELETE FROM jobs
WHERE completed_at IS NOT NULL
  AND completed_at < datetime('now', '-7 days');

-- 3. 7일 지난 user cache_entries 삭제 (prebake 제외)
DELETE FROM cache_entries
WHERE created_at < datetime('now', '-7 days')
  AND report_id NOT IN (SELECT prebaked_report_id FROM samples);

-- 4. 어디서도 참조되지 않는 reports 삭제 (orphan cleanup)
DELETE FROM reports
WHERE created_at < datetime('now', '-7 days')
  AND id NOT IN (SELECT prebaked_report_id FROM samples)
  AND id NOT IN (SELECT report_id FROM cache_entries)
  AND id NOT IN (SELECT report_id FROM jobs WHERE report_id IS NOT NULL);

-- 5. cost_events 30일 retention (spec-14 §4.3 — jobs / cache_entries / reports 보다 긴 윈도우)
DELETE FROM cost_events
WHERE created_at < datetime('now', '-30 days');
```

**실행 시점**:
- lifespan startup 시 (1)·(2)·(3)·(4) 순서대로 실행. 단일 트랜잭션 (`BEGIN; ... COMMIT;`)
- 또는 별도 `scripts/cleanup.py` 가 같은 SQL 실행

**(1) stale jobs cancel**: Railway SIGTERM 이 30s grace 안에 끝나지 않거나 OOM kill 로 in-flight task 가 잘렸을 때, 다음 부팅 시 `queued` / `running` 으로 남아있는 row 가 모두 cancel 마킹. UI 가 "분석 실패, 다시 업로드" 표시.

**(2)~(4) 순서 중요**: jobs 먼저 삭제 → cache_entries → reports. reports orphan cleanup 은 가장 마지막 (`NOT IN` 3종 모두 통과해야 삭제).

---

## 6. SQLModel 클래스 스케치

`backend/src/app/db/models.py`. 본 spec 의 컬럼 정의를 코드로 표현. spec-1 §13 의 SQLModel + Alembic 결정과 일치.

```python
# 의존: SQLModel, Pydantic v2

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4
from sqlalchemy import ForeignKey
from sqlmodel import SQLModel, Field


def _uuid4_hex() -> str:
    return uuid4().hex


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobStage(str, Enum):
    QUEUED = "queued"
    FORMAT_CONVERSION = "format_conversion"
    PARSING = "parsing"
    EXTRACTING = "extracting"
    CLASSIFYING = "classifying"
    RETRIEVING = "retrieving"
    COMPARING = "comparing"
    ASSEMBLING = "assembling"
    DONE = "done"
    ERROR = "error"


class Report(SQLModel, table=True):
    __tablename__ = "reports"
    id: str = Field(default_factory=_uuid4_hex, primary_key=True)
    report_json: str  # JSON text. spec-10 의 ReportResponse 를 dump
    created_at: datetime = Field(default_factory=_utcnow, index=True)


class CacheEntry(SQLModel, table=True):
    __tablename__ = "cache_entries"
    cache_key: str = Field(primary_key=True)  # sha256 hex
    report_id: str = Field(foreign_key="reports.id")
    created_at: datetime = Field(default_factory=_utcnow, index=True)
    hit_count: int = Field(default=0)
    last_hit_at: Optional[datetime] = None


class Job(SQLModel, table=True):
    __tablename__ = "jobs"
    id: str = Field(default_factory=_uuid4_hex, primary_key=True)
    status: JobStatus = Field(default=JobStatus.QUEUED, index=True)
    current_stage: JobStage = Field(default=JobStage.QUEUED)
    last_event_seq: int = Field(default=0)
    # ON DELETE SET NULL — cache_entries 가 retention 으로 삭제되면 자동 NULL (D-6)
    cache_key: Optional[str] = Field(
        default=None,
        sa_column_kwargs={"nullable": True},
        foreign_key="cache_entries.cache_key",
        ondelete="SET NULL",
    )
    report_id: Optional[str] = Field(default=None, foreign_key="reports.id")
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    # spec-5 §6 의 opt-in 동의. NULL=미결정 / true=동의 / false=거부 (또는 startup cleanup·timeout)
    opt_in: Optional[bool] = None
    # spec-5 §9.5 의 위탁 고지 동의 audit trail. jobs row insert 시점에 자동 기록
    consent_acknowledged_at: datetime = Field(default_factory=_utcnow)
    created_at: datetime = Field(default_factory=_utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class Sample(SQLModel, table=True):
    __tablename__ = "samples"
    id: str = Field(primary_key=True)  # slug
    title: str
    industry: str
    contract_type: str
    prebaked_report_id: str = Field(foreign_key="reports.id", index=True)
    display_order: int = Field(default=0, index=True)
    created_at: datetime = Field(default_factory=_utcnow)


class AggregatedStat(SQLModel, table=True):
    """spec-5 §8 의 가명 통계 영구 보존. 8 가드레일 룰 통과 row 만 insert."""
    __tablename__ = "aggregated_stats"
    id: str = Field(default_factory=_uuid4_hex, primary_key=True)
    industry: str
    contract_type: str
    dimension_key: str
    bucket: str
    count: int
    snapshot_id: str
    created_at: datetime = Field(default_factory=_utcnow)


class CostEvent(SQLModel, table=True):
    """spec-14 §4.2 — Upstage 비용·통계 영속. fire-and-forget INSERT."""
    __tablename__ = "cost_events"
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=_utcnow)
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

`Field(..., ondelete="SET NULL")` 의 정확한 SQLModel 시그니처는 버전에 따라 미세 차이. 안 되면 SQLAlchemy `Column(..., ForeignKey("cache_entries.cache_key", ondelete="SET NULL"))` 의 raw 형태로 fallback. 실측은 §10 체크리스트로 위임.

복합 인덱스 (`idx_jobs_status_created`, `idx_jobs_status_optin`, `idx_agg_stats_filter`) 는 `__table_args__` 로 명시:

```python
from sqlalchemy import Index

class Job(SQLModel, table=True):
    ...
    __table_args__ = (
        Index("idx_jobs_status_created", "status", "created_at"),
        Index("idx_jobs_status_optin", "status", "opt_in"),
    )


class AggregatedStat(SQLModel, table=True):
    ...
    __table_args__ = (
        Index("idx_agg_stats_filter", "industry", "contract_type", "dimension_key", "snapshot_id"),
    )


class CostEvent(SQLModel, table=True):
    ...
    __table_args__ = (
        Index("idx_cost_events_created_api", "created_at", "api"),
        Index("idx_cost_events_created_stage", "created_at", "stage"),
    )
```

---

## 7. Alembic migration 전략

| 항목 | 결정 | 근거 |
|---|---|---|
| 초기 migration | squash 단일 파일 (`0001_initial.py`) | spec 격동기엔 점진 migration 보다 squash 가 깔끔. 시연 후 production 가정도 없음 |
| 후속 변경 | 새 migration 추가, squash 안 함 | 기존 deploy 의 DB 손상 회피 |
| `alembic.ini` 위치 | `backend/alembic.ini` | spec-1 §7.bis 의 dev 흐름과 일치 |
| auto-generate | `alembic revision --autogenerate` 허용하되 사람이 review | SQLite 의 ALTER 제약 (column drop / type 변경 시 table 재생성) 을 알아야 함 |
| migration 실행 | lifespan startup 시 `alembic upgrade head` 자동 | spec-1 §7.bis "uv run alembic upgrade head" |
| 시드 데이터 | migration 에 안 넣음 | seed 는 `scripts/seed_reference.py` (spec-1 §9). migration 은 schema only |

**SQLite 의 ALTER 제약 주의사항** (Alembic batch_alter_table 사용):
- column drop / NOT NULL → NULL 같은 변경은 `batch_alter_table` (Alembic 의 SQLite 호환 모드) 필요
- migration 파일에 `with op.batch_alter_table("jobs") as batch_op: ...` 패턴

---

## 8. timestamp 표준

| 항목 | 정책 |
|---|---|
| 저장 형식 | SQLite `DATETIME` (ISO 8601 string). SQLModel 의 `datetime` 매핑 |
| 시간대 | **UTC 만 저장** (spec-1 §10) |
| 기본값 | `default_factory=datetime.utcnow` (SQLModel 모델 level). DB 의 `CURRENT_TIMESTAMP` 와 미세 차이 가능하나 무시 |
| 표시 시 변환 | frontend 가 사용자 로컬 timezone 으로 (spec-13) |

이상으로 spec-1 §10 의 "서버 UTC, DB UTC, 클라 사용자 로컬" 일관.

---

## 9. 의존 / 위임

### 본 spec 의 확정 사항 (후속 spec 의 전제)

- 6 테이블 (jobs / cache_entries / reports / samples / aggregated_stats / cost_events) 외 추가 테이블은 후속 spec 에서 명시적 추가가 필요
- jobs row 가 SSE source-of-truth (catch-up GET 응답의 정확성 보장)
- reports.report_json 의 schema source-of-truth = spec-10 의 Pydantic `ReportResponse`
- prebake 식별 = `reports.id IN (SELECT prebaked_report_id FROM samples)` (별도 컬럼 없음)
- retention = lifespan startup 시 일괄 실행 (별도 cron 안 둠)

### 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-4 (cache-strategy) | Tier 1 hit / miss 정확 분기 흐름, Tier 1 hit 시 jobs row 직접 insert 의 트랜잭션 경계 (D-7), cache_entries.hit_count race 의 무시 가능성 검증, Tier 1 동시 race 처리 (`INSERT OR IGNORE` — D-9) |
| spec-5 (pii-masking) | *닫힘* — spec-5 가 redact 룰·opt-in·가명 집계·위탁 고지 모두 정의. ip_hash 는 spec-4 D-6 + spec-5 D-4 로 폐지 |
| spec-6 (domain-schema) | `samples.industry` / `samples.contract_type` 의 enum 값 집합, 표준조항 / 판례 / 통계 별도 테이블 (or 파일 fixture) 정의 |
| spec-7 (upstage-integration) | 실패 시 jobs.error_code 의 정확한 값 집합 (`upstage_5xx`, `upstage_timeout`, `libreoffice_failed`, ...) |
| spec-8 (pipeline-orchestration) | jobs state machine 의 전이 함수 (`transition`) 구현, last_event_seq 증가 시점, 카운터 류 컬럼의 atomic UPDATE 패턴 강제 (`SET col = col + 1`) — D-9, async engine 의 pool 설정 (NullPool 또는 pool_size=1) |
| spec-9 (comparison-engine) | reports.report_json 의 내부 schema (조항 / 비교 / 위험 태그 / 출처) |
| spec-10 (api-contract) | `ReportResponse` Pydantic 모델 정의, `/api/v1/jobs/{id}` catch-up 응답 형식 |
| spec-14 (observability) | (1) `cost_events` 영속 — 본 spec §3.6 에 닫힘. (2) application log retention 기간 / Sentry 도입 여부 / archive 정책 (필요 시) |

---

## 10. 실측 체크리스트 (plan 단계 검증)

```
[ ] alembic upgrade head 가 Railway Volume 의 빈 /data/cm.db 에서 정상 동작
[ ] SQLite JSON1 가 Railway 의 python:3.12-slim 이미지에서 활성화돼 있는지 (sqlite3 version 확인)
[ ] PRAGMA foreign_keys=ON / journal_mode=WAL / synchronous=NORMAL 가 매 connection 마다 적용되는지
    (engine connect 이벤트 hook 의 실행 + 한 connection 에서 `PRAGMA foreign_keys` 조회 시 1 반환)
[ ] WAL 모드 활성 후 reader (GET /jobs/{id}) 가 writer (pipeline UPDATE) 와 비차단 동시성 확인
    → 둘 다 동시 호출, 양쪽 latency 모두 < 50ms 유지, SQLITE_BUSY 0건
[ ] ON DELETE SET NULL 이 SQLite 에서 실제 동작 — cache_entries 삭제 후 jobs.cache_key 가 자동 NULL
[ ] retention 쿼리 (1)~(4) 가 100 jobs / 50 cache_entries / 50 reports / 5 samples 환경에서 <500ms
[ ] cache_key 동시 race 시 INSERT OR IGNORE 가 race 후승자에게 dangling reports row 만 남김 (jobs 에는 영향 없음)
[ ] atomic increment (`SET last_event_seq = last_event_seq + 1`) 가 동시 N 회 호출 시 정확히 +N 이 되는지 (lost update 0건)
[ ] alembic batch_alter_table 패턴으로 column 추가 / drop 이 SQLite 에서 무손실 동작
[ ] _utcnow() vs CURRENT_TIMESTAMP 의 차이가 ms 단위 이내 (한 트랜잭션 안에선 무시 가능)
[ ] SQLModel 의 ondelete="SET NULL" 시그니처가 현재 SQLModel 버전에서 통과 (안 되면 raw SQLAlchemy Column 으로 fallback)
```

---

## 11. 미주 (plan / 후속 spec 에서 채울 빈칸)

본 문서가 닫지 않은 결정 중 후속 spec / 실측이 결정해야 할 항목:

- reports.report_json 의 최대 크기 가정 — 현재 ~50KB / 리포트 가정. 100p 계약서 + 조항 50개 + 4단 비교 시 ~100KB 가능성. 1MB 이상이면 별도 storage 고려 (해커톤 범위 외)
- alembic env.py 의 SQLModel metadata 등록 방식 — `target_metadata = SQLModel.metadata` 패턴

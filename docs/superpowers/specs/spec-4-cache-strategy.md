# Spec 4 — Cache Strategy

계약돋보기 backend 의 캐시 동작 (`cache_entries` 테이블 + `sha256(upload_bytes)` 키 + Tier 1 hit 흐름) 의 단일 진실 공급원. spec-1 §4 의 "Tier 1 (cache hit) + Tier 2 (라이브 분석)" 결정과 spec-3 의 `cache_entries` / `jobs` / `reports` 컬럼 정의를 코드 흐름으로 닫는다.

본 spec 가 닫는 범위:
- `cache_key` 의 정의·계산 시점·입력 범위·계산 패턴 (stream-to-disk)
- Tier 1 hit / miss 분기 흐름 (POST /jobs 핸들러 안)
- Tier 1 hit 시 `jobs` row 상태 흐름과 spec-3 state machine 의 정합
- POST /jobs 응답 형태 (spec-10 으로 위임할 항목 명시)
- SSE 흐름의 hit/miss 분기 (spec-10 으로 위임할 항목 명시)
- prebake report 의 `cache_entries` 등재 정책 (Mode A / Mode B 통합)
- 동시성 race (Tier 2 동시 완료, hit_count UPDATE, Tier 2 완료 트랜잭션) 정책
- abuse / cap 정책 (IP cap 미도입, Upstage quota 의존)
- 캐시와 retention 의 정합 (spec-3 §5 의 쿼리 재확인)

위임 (본 spec 가 닫지 않는 범위):
- `cache_entries` 컬럼·타입·제약 → spec-3
- retention 쿼리 SQL → spec-3
- `POST /api/v1/jobs` / `GET /api/v1/jobs/{id}` / SSE 의 정확 schema → spec-10
- `GET /api/v1/reports/{id}` schema → spec-10
- pipeline 실행 내부 (Upstage 호출, stage 분할, cancel UX) → spec-7, spec-8
- PII 마스킹 → spec-5

선행 spec 갱신 필요 (본 spec 의 결정이 영향):
- spec-1 §13: "per-IP 10 cap" 제거 → "익명 + 100p, abuse 방지는 Upstage quota 의존" 으로 갱신
- spec-3: `jobs.ip_hash` 컬럼 제거, `idx_jobs_ip_created` 인덱스 제거
- spec-5: IP 관련 범위 (ip_hash 알고리즘, DAILY_SALT, per-IP 카운터) 제거 → PII 마스킹만 남음

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | 분석 처리 모델 | 동기 lookup-then-branch — 단일 `POST /api/v1/jobs` 핸들러 안에서 sha256 즉시 계산 → `cache_entries` 조회 → hit/miss 분기. hit/miss 모두 `jobs` row 생성. 클라는 응답의 status 로 분기 후 필요 시 SSE 연결 |
| D-2 | cache_key 정의 | `sha256(raw upload bytes)` 의 hex (64자). stream-to-disk 패턴으로 chunk 단위 hashing + 임시 파일 동시 저장. libreoffice / Upstage 호출 전 1회 계산. format-conversion 후 / parsed text 등 변형은 미채택 |
| D-3 | Tier 1 hit 시 jobs/SSE 흐름 | 서버는 `jobs` row 를 처음부터 status=done 으로 insert. POST 응답에 `status` + `report_id` 포함 → 클라가 status==='done' 으로 hit 감지. 데모 임팩트는 frontend (spec-13) 의 클라 사이드 fake stage 애니메이션. 서버는 fake SSE event 발송하지 않음 |
| D-4 | prebake cache_entries 등재 | 등재 — seed (`scripts/seed_reference.py`) 의 prebake 마지막 단계에 `cache_entries(cache_key=sha256(sample raw bytes), report_id=prebaked_report_id)` insert. Mode A 카드 조회와 Mode B 파일 업로드가 같은 `reports` 행 공유. Mode B 의 sample 파일 업로드 hit 은 사용자 다운로드 후 byte-perfect 유지 시에만 보장 (변형 시 자동 Tier 2 fallback). 시연 hit 보장 경로는 Mode A |
| D-5 | 동시성 race 정책 | (a) Tier 2 완료 race 는 `INSERT OR IGNORE` (후승자 reports 는 dangling, 7일 retention 정리). (b) hit_count UPDATE 는 무락 (lost update ±1 무시). (c) Tier 1 hit 시 jobs row 는 직접 status=done 으로 insert (state machine 의 queued/running 생략). (d) 같은 cache_key 동시 miss 의 single-flight 미도입 — 둘 다 본인 pipeline 병렬 실행. (e) Tier 2 완료의 3-statement (reports INSERT + cache_entries INSERT OR IGNORE + jobs UPDATE) 는 단일 트랜잭션 |
| D-6 | abuse / cap 정책 | per-IP cap 미도입. global concurrency cap 미도입. 자원·비용 보호는 (i) Upstage API quota 의 자연 throttle, (ii) stream-to-disk 로 메모리 풋프린트 O(1), (iii) spec-3 의 7일 retention, (iv) 해커톤 종료 후 service shutdown 에 의존. jobs.ip_hash 컬럼 제거 (spec-3 갱신 항목) |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 2. cache_key 정의와 계산 시점

### 2.1 정의

```
cache_key = sha256(raw_upload_bytes).hexdigest()
```

- `raw_upload_bytes`: multipart upload 의 본문 그대로. format 변환 (libreoffice) / parsing (Upstage) 전.
- 길이: 64자 hex string. `cache_entries.cache_key` 의 PK 타입과 일치 (spec-3 3.2).
- 계산 cost: O(file size). 30MB 파일 ~ 수십 ms (CPython hashlib).

### 2.2 계산 시점과 stream-to-disk 패턴

`POST /api/v1/jobs` 핸들러 진입 직후, libreoffice / Upstage 호출 전. **메모리 풋프린트 보호를 위해 chunk 단위 stream-to-disk + sha256 동시 계산**.

```python
# backend/src/app/api/jobs.py (의사 코드. 실제 schema 는 spec-10)
@router.post("/jobs")
async def create_job(file: UploadFile, session: AsyncSession = Depends(...)):
    # 1. stream-to-disk + sha256 동시 계산
    tmp_path = settings.upload_tmp_dir / f"{uuid4().hex}.bin"
    hasher = hashlib.sha256()
    async with aiofiles.open(tmp_path, "wb") as out:
        while chunk := await file.read(64 * 1024):
            hasher.update(chunk)
            await out.write(chunk)
    cache_key = hasher.hexdigest()
    
    # 2. cache lookup
    entry = await session.get(CacheEntry, cache_key)
    if entry is not None:
        os.unlink(tmp_path)                                # hit: 임시 파일 즉시 삭제
        return await _create_job_tier1_hit(session, cache_key, entry.report_id)
    else:
        # miss: tmp_path 를 pipeline task 에 전달. pipeline 의 finally 에서 삭제
        return await _create_job_tier2_miss(session, cache_key, tmp_path)
```

메모리 풋프린트: chunk size (~64KB) + sha256 buffer (~수십 KB) = O(1). 동시 사용자 수에 무관.

디스크 풋프린트: 동시 Tier 2 진행 중인 작업 수 × 30MB. retention / pipeline 완료 시 즉시 삭제 (`finally` 블록).

### 2.3 입력 변형 미채택 이유

| 후보 | 기각 사유 |
|---|---|
| `sha256(libreoffice-converted PDF)` | lookup 비용이 libreoffice 호출과 동급 (수 초 ~). fast-path 의미 상실 |
| `sha256(Upstage parsed text)` | lookup 비용이 Upstage 호출에 종속. 캐시 의미 거의 무 |
| `sha256(normalized parse output)` | parse 비용 + 정규화 룰 복잡도. prebake 결정성 / 재현성 손해 |

해커톤 시연 hit rate 는 prebake 한 sample 의 raw bytes 와 일치하는 사용자 업로드에 한정. 시연 진행자가 통제 가능 (Mode A 카드 = 보장. Mode B 의 sample 파일 업로드 = 사용자가 다운로드 후 byte-perfect 유지 시).

---

## 3. Tier 1 hit / miss 분기 흐름

POST /api/v1/jobs 의 처리는 cache lookup 결과에 따라 둘 중 하나의 경로로 갈라진다.

### 3.1 Tier 1 hit 경로

```
1. stream-to-disk + sha256 동시 계산 → cache_key
2. cache_entries 조회 → hit
3. tmp_path unlink (즉시)
4. 단일 트랜잭션:
   BEGIN;
     INSERT jobs (
       id=uuid4(),
       status=JobStatus.DONE,
       current_stage=JobStage.DONE,
       last_event_seq=1,
       cache_key=<hit key>,
       report_id=<entry.report_id>,
       created_at=NOW,
       started_at=NOW,
       completed_at=NOW
     )
     UPDATE cache_entries SET hit_count = hit_count + 1, last_hit_at = NOW
       WHERE cache_key = <hit key>
   COMMIT;
5. 응답: 201 {
     job_id: <id>,
     status: "done",
     report_id: <entry.report_id>
   }
```

- libreoffice / Upstage / pipeline 호출 0회.
- hit_count UPDATE 는 race 시 lost update 허용 (D-5(b)). 단일 statement 안에서는 SQLite write lock 으로 atomic.
- jobs INSERT + cache_entries UPDATE 단일 트랜잭션 — 트랜잭션 실패 시 둘 다 rollback (정합).
- jobs.ip_hash 컬럼 사용 안 함 (D-6, spec-3 갱신 후 컬럼 자체 제거).

### 3.2 Tier 2 miss 경로

```
1~2. (위와 동일, 단 2번이 miss)
3. INSERT jobs (
     id=uuid4(),
     status=JobStatus.QUEUED,
     current_stage=JobStage.QUEUED,
     last_event_seq=0,
     cache_key=NULL,            -- pipeline 완료 후 set
     report_id=NULL,            -- pipeline 완료 후 set
     created_at=NOW
   )
4. asyncio.create_task(run_pipeline(job_id=<id>, tmp_path=<path>, cache_key=<key>))
   (TaskManager 등록은 spec-8 위임)
5. 응답: 201 {
     job_id: <id>,
     status: "queued",
     report_id: null
   }
6. (background) pipeline 진행
   - jobs.status: queued → running, current_stage 갱신, SSE event 발송
   - 완료 시 (spec-8 §7.1 — pipeline 완료 직후, 영속 X):
     BEGIN;
       UPDATE jobs SET status='done', current_stage='done', completed_at=NOW
         WHERE id=<id> AND status='running'
     COMMIT;
     # 그 다음 메모리 store put (DB 트랜잭션 밖)
     OptInStore.put(PendingOptIn(job_id, cache_key, clean_report, parties, expires_at=now+30min))
   - 영속 시점은 *opt_in=true 결정 핸들러* (spec-8 §7.4 redact-then-insert 트랜잭션):
     BEGIN;
       UPDATE jobs SET opt_in=true, report_id=<new_uuid>, cache_key=<key>
         WHERE id=<id> AND opt_in IS NULL    -- rowcount=0 시 short-circuit (race 안전)
       INSERT INTO reports (id=<new_uuid>, report_json=<masked dump>, created_at=NOW)
       INSERT OR IGNORE INTO cache_entries (cache_key=<key>, report_id=<new_uuid>, created_at=NOW)
     COMMIT;
   - 트랜잭션 commit 전 cancel / 예외 발생 시 전체 rollback. dangling 0 보장 (spec-8 §7.4 의 first-write-wins).
   - opt_in=false / 30분 timeout / process restart 시 reports / cache_entries 미영속 (안전 폐기, spec-5 D-2 F2-opt-in 안전형).
   - finally 블록에서 tmp_path unlink.
```

- 3번에서 `cache_key`·`report_id` 는 NULL. Tier 2 완료 시점에 set 됨.
- 6번의 `INSERT OR IGNORE` 가 race 시 무시되더라도 jobs.cache_key 는 매번 set (응답 일관성 보장).
- pipeline 실패 시 jobs.status='failed', error_code / error_message set. cache_entries 에는 아무것도 안 들어감.
- cancel 의 사용자 경로 (cancel endpoint, asyncio.Task.cancel() 처리) 는 spec-8 위임.

### 3.3 분기 점에서의 의사결정 표

| 조건 | jobs.status 초기값 | jobs.cache_key 초기값 | jobs.report_id 초기값 | pipeline 실행 | POST 응답 status |
|---|---|---|---|---|---|
| cache hit | `done` | hit key | hit report_id | X | `done` |
| cache miss | `queued` | `NULL` | `NULL` | O | `queued` |

---

## 4. POST /api/v1/jobs 응답 형태

본 spec 가 닫는 응답 필드 (spec-10 의 ResponseModel 정의는 별도):

```json
{
  "job_id": "<uuid4 hex>",
  "status": "done | queued",
  "report_id": "<uuid4 hex> | null"
}
```

- `status`: 클라가 hit/miss 분기 위해 필요. spec-3 의 JobStatus enum 중 `done` 또는 `queued` 만 응답 (`running` / `failed` / `cancelled` 는 POST 응답엔 안 등장).
- `report_id`: hit 시 set, miss 시 null. 클라는 hit 일 때 `GET /api/v1/reports/{report_id}` 호출 가능.

spec-10 위임 항목:
- 정확한 Pydantic 모델 명 (`CreateJobResponse` 등)
- HTTP status code (201 vs 200 vs 202)
- 에러 응답 schema (Upstage quota 초과, 파일 형식 거부 등)
- `report_id` 가 null 일 때 nullable 표현 (Optional vs missing)
- `GET /api/v1/reports/{id}` 엔드포인트 정의

---

## 5. SSE 흐름 (hit / miss 분기)

`GET /api/v1/jobs/{id}/events` 의 동작이 hit 인지 miss 인지에 따라 다름.

### 5.1 Tier 1 hit 일 때

- 클라는 POST 응답의 `status === 'done'` 만 보고 SSE 안 붙여도 됨. 바로 `GET /api/v1/reports/{report_id}` 가능.
- 만약 클라가 SSE 를 붙이면: 서버는 catch-up 으로 즉시 `done` 이벤트 1개 발송 후 close. 이때 `seq=1` (jobs.last_event_seq 와 일치).
- 서버가 fake stage 이벤트 (parsing / extracting / ...) 를 발송하지 **않는다**. 데모 임팩트는 frontend (spec-13) 가 클라 사이드 애니메이션으로 처리.

### 5.2 Tier 2 miss 일 때

- 클라는 POST 응답의 `status === 'queued'` 를 보고 SSE 연결.
- 서버는 pipeline 진행에 맞춰 `progress` 이벤트들 발송. spec-3 의 JobStage enum 을 stage 값으로 사용.
- 완료 시 `done` 이벤트 + close. 실패 시 `error` 이벤트 + close.

### 5.3 catch-up (재연결)

- 클라가 `Last-Event-ID: <seq>` 헤더로 재연결 가능. spec-3 의 `jobs.last_event_seq` 가 source-of-truth.
- 서버는 `seq > Last-Event-ID` 인 이벤트만 발송 (이미 본 것 skip). hit 일 때는 seq=1 의 done 이벤트만 존재하므로 Last-Event-ID=0 이면 발송, ≥1 이면 즉시 close.

spec-10 위임 항목:
- SSE event name 의 정확 표기 (`progress` / `done` / `error` 등)
- event data 의 정확 JSON schema
- Last-Event-ID 미지원 환경 의 fallback 정책

---

## 6. prebake 와 user cache 의 통합

### 6.1 등재 정책

`scripts/seed_reference.py` 의 prebake 마지막 단계에서, sample 마다 다음을 수행:

```python
# 의사 코드. 실제 스크립트는 spec-15 의 도메인 자료 도착 후 작성
for sample_yaml_entry in load_samples_yaml():
    raw_bytes = read_bytes(sample_yaml_entry.path)
    cache_key = hashlib.sha256(raw_bytes).hexdigest()
    
    # 1. pipeline 실행해 report 생성
    report = await run_pipeline_inline(raw_bytes)
    report_id = uuid4().hex
    
    # 2. 단일 트랜잭션으로 3 row insert
    async with session.begin():
        session.add(Report(id=report_id, report_json=report.model_dump_json()))
        session.add(CacheEntry(cache_key=cache_key, report_id=report_id, created_at=NOW, hit_count=0))
        session.add(Sample(
            id=sample_yaml_entry.slug,
            title=sample_yaml_entry.title,
            industry=sample_yaml_entry.industry,
            contract_type=sample_yaml_entry.contract_type,
            prebaked_report_id=report_id,
            display_order=sample_yaml_entry.display_order,
        ))
```

### 6.2 Mode A / Mode B 일관성

| 진입 경로 | 흐름 | reports row |
|---|---|---|
| Mode A: 사용자가 sample 카드 클릭 | `GET /api/v1/samples/{slug}` → `samples.prebaked_report_id` → `reports` | prebaked_report_id |
| Mode B: 사용자가 sample 파일 다운로드 후 업로드 | `POST /api/v1/jobs` → sha256 매칭 → cache_entries hit → `reports` | 같은 prebaked_report_id (byte-perfect 일치 시) |

→ 같은 sample 의 두 경로가 **동일한 reports 행** 가리킴. LLM nondeterminism 으로 인한 결과 차이 없음 (prebake 시 1회 실행한 결과 그대로 재사용).

**Mode B 의 sample 파일 업로드 hit 한계**: 사용자가 다운로드한 bytes 와 prebake 시 사용한 bytes 가 byte-perfect 일치할 때만 보장. 일치하지 않으면 (뷰어가 metadata 갱신 / 사용자 변형 / 본인 유사 계약서) Tier 2 라이브 분석으로 자동 fallback. 데모 시연자는 Mode A 카드 경로를 hit 보장 경로로 사용한다.

### 6.3 retention 안전성

spec-3 §5 의 retention 쿼리가 이미 prebake 보호를 가정:

```sql
-- (3) cache_entries 삭제 시 prebake 보호
DELETE FROM cache_entries
WHERE created_at < datetime('now', '-7 days')
  AND report_id NOT IN (SELECT prebaked_report_id FROM samples);

-- (4) reports 삭제 시 prebake 보호
DELETE FROM reports
WHERE created_at < datetime('now', '-7 days')
  AND id NOT IN (SELECT prebaked_report_id FROM samples)
  AND id NOT IN (SELECT report_id FROM cache_entries)
  AND id NOT IN (SELECT report_id FROM jobs WHERE report_id IS NOT NULL);
```

prebake 된 cache_entries / reports 는 `samples.prebaked_report_id` 가 가리키므로 영구 보존.

---

## 7. 동시성 race 처리

### 7.1 Tier 2 동시 완료 race + 단일 트랜잭션

두 사용자가 거의 동시에 같은 cache_key 로 miss → 각자 pipeline → 둘 다 완료 → cache_entries 에 동시 INSERT 시도.

```sql
BEGIN;
  INSERT INTO reports (id, report_json, created_at) VALUES (?, ?, CURRENT_TIMESTAMP);
  INSERT OR IGNORE INTO cache_entries (cache_key, report_id, created_at, hit_count)
    VALUES (?, ?, CURRENT_TIMESTAMP, 0);
  UPDATE jobs SET status='done', current_stage='done',
    cache_key=?, report_id=?, completed_at=CURRENT_TIMESTAMP
    WHERE id=? AND status='running';
COMMIT;
```

- 단일 트랜잭션 (D-5(e)) — 셋 중 하나 실패 / cancel 시 전체 rollback.
- SQLite UNIQUE 제약 + `INSERT OR IGNORE` 로 선승자만 등재.
- 후승자의 reports row 는 `cache_entries.report_id` 가 가리키지 않음 = dangling.
- 후승자의 jobs.report_id 는 본인 reports 가리킴 → 본인 응답 정상.
- dangling reports 는 spec-3 §5 의 retention (4) 가 7일 후 정리.

빈도: 해커톤 규모 + 같은 sha256 동시 업로드 = 거의 0. 실제 발생해도 데이터 일관성 무손.

### 7.2 hit_count UPDATE race

```sql
UPDATE cache_entries SET hit_count = hit_count + 1, last_hit_at = CURRENT_TIMESTAMP
WHERE cache_key = ?;
```

- SQLite 의 statement-level write lock 안에서는 atomic. 즉, 1개 statement 의 read-modify-write 는 안전.
- 여러 statement 가 거의 동시 (서로 다른 connection) 면 두 read 가 같은 값을 봐 lost update 가능.
- 정책: lost update 허용. hit_count 는 분석용 (캐시 효과 측정), ±1 차이 무의미.

### 7.3 같은 cache_key 동시 miss 의 single-flight 미도입

두 사용자가 거의 동시에 같은 cache_key 로 miss → 둘 다 본인 pipeline 을 **병렬 실행**.

- Upstage 호출이 2회 중복 발생 가능. 해커톤 규모에서 빈도 ≈ 0.
- single-flight 도입 시 in-flight registry / SSE mirror / 실패 전파 로직이 들고, ROI 없음.

### 7.4 Tier 1 hit 시 jobs row insert race

같은 사용자가 빠르게 두 번 업로드 (또는 두 사용자 동시 hit) → cache_entries 는 같지만 jobs row 는 각자 만들어짐. 충돌 없음 (jobs.id 는 UUID v4).

---

## 8. Tier 1 hit 시 jobs state machine 정합

### 8.1 spec-3 state machine 확장

spec-3 D-3 의 5-state 머신은 `queued → running → done` 을 정상 흐름으로 가정. Tier 1 hit 일 때는 두 중간 상태를 **거치지 않고** 직접 done 으로 insert.

```
[Tier 2 miss 경로]
  INSERT jobs (status=queued) → transition(queued, running) → ... → transition(running, done)

[Tier 1 hit 경로]
  INSERT jobs (status=done)   -- queued / running 거치지 않음
```

state machine 정의에 다음 1줄을 명시 (spec-3 의 §3.1 도식에 보충하거나 본 spec 으로 닫음):

> Tier 1 hit 시 jobs row 는 직접 status=done 으로 insert 한다. `transition(queued, running)` / `transition(running, done)` 호출 없음. 초기 상태 = 종료 상태.

### 8.2 `transition()` 함수 영향

spec-3 §3.1 의 낙관적 락 패턴 `UPDATE ... WHERE status = ?` 함수는 Tier 1 hit 일 때 호출하지 않음 (insert-only). spec-8 의 pipeline orchestration 흐름과 무관.

### 8.3 last_event_seq 의 초기값

- Tier 1 hit: insert 시 `last_event_seq=1` (done 이벤트 1개 발송 가정. SSE 가 catch-up 으로만 발송하더라도 seq 는 1 로 기록).
- Tier 2 miss: insert 시 `last_event_seq=0`. pipeline 이 진행하며 ++.

---

## 9. abuse / cap 정책

### 9.1 본 spec 의 입장 (D-6)

- **per-IP cap 미도입**. spec-5 의 ip_hash / DAILY_SALT / per-IP 카운터 알고리즘 미작성.
- **global concurrency cap 미도입**. asyncio.Semaphore 등 도입하지 않음.
- **jobs.ip_hash 컬럼 제거** (spec-3 갱신 항목).

### 9.2 자원·비용 보호 의존 항목

| 보호 대상 | 메커니즘 |
|---|---|
| Upstage API 비용 | Upstage quota 의 자연 throttle. quota 초과 시 Upstage 429 응답을 user-facing 에러로 변환 (spec-7 위임) |
| 메모리 (raw_bytes) | stream-to-disk (§2.2). O(1) 풋프린트 |
| 디스크 (임시 파일) | OS-level 가용 디스크 + 즉시 unlink. Railway 디스크 ≤ 1GB 가정 |
| DB row 누적 | spec-3 §5 의 7일 retention |
| service 자체 abuse | 해커톤 종료 후 Railway 인스턴스 정지 (수동) |

### 9.3 가정

- 데모 URL 노출 범위: 심사위원 + 팀 내부. SNS / 공개 채널 미게시.
- 해커톤 종료 시점에 service shutdown.
- Upstage API key 의 quota 한도가 데모 진행 기간 안에 잠식 우려 없을 만큼 충분 (사용자 사전 확인).

위 가정이 깨질 경우 (예: SNS 바이럴, 장기 운영) global concurrency cap 또는 일 총량 cap 의 별도 spec 으로 닫는다.

---

## 10. 의존 / 위임

### 10.1 본 spec 의 확정 사항 (후속 spec 의 전제)

- `cache_key = sha256(raw_upload_bytes)` 의 hex (64자), POST /jobs 진입 시 stream-to-disk 패턴으로 1회 계산.
- POST /jobs 응답은 `{job_id, status, report_id}` 3필드 포함 (정확 schema 는 spec-10).
- Tier 1 hit 시 jobs row 는 처음부터 status=done 으로 insert. transition() 호출 없음.
- prebake 는 `cache_entries` 에 등재 (Mode A / Mode B 가 같은 reports 공유). hit 보장 경로는 Mode A.
- Tier 2 동시 완료 race 는 `INSERT OR IGNORE` + dangling reports 의 7일 retention.
- Tier 2 완료의 3-statement (reports + cache_entries + jobs) 는 단일 트랜잭션.
- hit_count race 는 lost update 허용.
- 같은 cache_key 동시 miss 의 single-flight 미도입.
- per-IP cap / global concurrency cap 미도입.

### 10.2 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-3 (data-model) | `cache_entries` / `jobs` / `reports` 컬럼·타입·제약, retention SQL — 이미 닫힘. **갱신 필요**: jobs.ip_hash 컬럼 제거, idx_jobs_ip_created 제거 |
| spec-5 (pii-masking) | PII 마스킹 룰만. **갱신 필요**: IP 관련 범위 (ip_hash, DAILY_SALT, per-IP 카운터) 전부 제거 |
| spec-7 (upstage-integration) | pipeline 내부의 Upstage 호출, 실패 시 error_code 매핑, Upstage 429 (quota) 응답을 user-facing 에러로 변환 |
| spec-8 (pipeline-orchestration) | `run_pipeline` 함수 구현, asyncio.create_task / TaskManager 등록, stage 전이별 SSE event 발송, transition() 함수, cancel endpoint / asyncio.Task.cancel() 처리, jobs.status='cancelled' 전이, **reports / cache_entries 의 영속 시점 = opt_in=true 핸들러 (spec-8 §7.4)** — pipeline 완료 시점에는 jobs done + `OptInStore.put` 만 |
| spec-10 (api-contract) | `CreateJobResponse` Pydantic 모델, `GET /api/v1/reports/{id}` schema, SSE event name·data schema, ReportResponse schema (prebake 의 report_json 의 source-of-truth) |
| spec-12 (frontend-architecture) | hit 시 클라 fake 진행의 위치/흐름 — LandingPage 의 `setQueryData` + router state → AnalyzePage 의 `tier1_fake` reducer status → `useTierOneFakeStream` hook → `tier1_redirect` → navigate. 서버는 fake event 발송 X (본 spec §5.1) |
| spec-13 (ui-interactions) | hit 시 클라 fake 진행의 timing curve / stage 별 weight / item reveal 속도 / 총 시간 (spec-12 가 운반 경로·hook signature 까지 박음) |
| spec-14 (observability) | hit_count 기반 캐시 효과 측정 query, hit rate 대시보드 |
| spec-15 (domain-knowledge) | `samples.yaml` 의 실제 sample PDF 와 메타데이터 |

### 10.3 선행 spec 갱신 필요

| spec | 변경 항목 |
|---|---|
| spec-1 §13 | "per-IP 10 cap" 제거 → "익명 + 100p, abuse 방지는 Upstage quota 의존" 으로 갱신 |
| spec-3 §3.1 | `jobs.ip_hash` 컬럼 제거. SQLModel `Job` 클래스에서도 제거 |
| spec-3 §4 | `idx_jobs_ip_created` 인덱스 제거 |
| spec-5 | 범위 축소 — PII 마스킹만. IP 관련 (ip_hash, DAILY_SALT, per-IP 카운터) 항목 전부 제거 |

---

## 11. 실측 체크리스트 (plan 단계 검증)

```
[ ] 30MB PDF 의 stream-to-disk + sha256 동시 계산이 <2s on Railway free tier
[ ] Tier 1 hit 흐름의 전체 응답 시간 (POST → JSON 반환) <500ms
[ ] cache_entries 조회 query (`SELECT report_id FROM cache_entries WHERE cache_key = ?`) 가 100건 환경에서 <5ms
[ ] Tier 1 hit 시 임시 파일이 응답 직전에 unlink (orphan 파일 검색)
[ ] Tier 1 hit 시 jobs INSERT + cache_entries UPDATE 가 단일 트랜잭션 안에서 처리 (트랜잭션 rollback 시 둘 다 rollback 확인)
[ ] Tier 2 완료의 3-statement 단일 트랜잭션이 정상 commit
[ ] Tier 2 트랜잭션 도중 raise 시 reports / cache_entries / jobs 모두 rollback (DB SELECT 로 검증)
[ ] Tier 2 cancel / 실패 시 임시 파일이 모두 정리 (orphan 파일 검색)
[ ] 같은 cache_key 로 동시 Tier 2 완료 시 INSERT OR IGNORE 가 후승자에게 dangling reports 만 남기고 jobs / cache_entries 의 정합 보존
[ ] hit_count UPDATE 가 단일 statement 안에서 lost update 없음 (다른 connection 으로 동시 실행 시 ±1 허용 확인)
[ ] prebake 가 sample 마다 reports + cache_entries + samples 3 row 를 단일 트랜잭션 안에서 insert
[ ] Mode A 와 Mode B (sample 파일 byte-perfect 업로드) 가 같은 sample 에 대해 동일 report_id 응답
[ ] retention 후 prebake 의 cache_entries / reports / samples 가 모두 보존 (spec-3 §5 의 NOT IN samples 절 동작)
[ ] Tier 1 hit 시 클라가 SSE 연결 안 해도 GET /reports/{report_id} 로 즉시 본문 조회 가능
[ ] Tier 1 hit 시 클라가 SSE 연결하면 done 이벤트 1개 + close 가 정상 동작
[ ] Railway 임시 디스크 용량 확인 (동시 분석 N 가정 × 30MB 의 여유 확보)
[ ] Upstage API quota 한도 확인 (데모 진행 기간 안의 호출 횟수 예상치 < 한도)
```

---

## 12. 미주 (plan / 후속 spec 에서 채울 빈칸)

- 임시 파일 경로 (`settings.upload_tmp_dir`): Railway 의 영구 Volume 이 아닌 컨테이너 임시 디렉토리 (`/tmp`) 사용. SIGTERM / OOM kill 시 잔재가 컨테이너 재시작과 함께 사라짐. 별도 cleanup cron 불필요.
- `INSERT OR IGNORE` 의 SQLite minimum version: 모든 SQLite 버전 지원. 추가 의존 없음.
- Mode A 의 `GET /api/v1/samples/{slug}` 와 Mode B 의 cache hit 응답이 같은 report 본문을 반환하더라도 응답 wrapper (예: status field 유무) 는 다를 수 있음 — spec-10 에서 통일 여부 결정.
- prebake 시 `run_pipeline_inline` 은 production 의 asyncio.create_task 경로와 다른 (동기·in-process) 흐름. seed 스크립트는 1회성, retry / 재진입 가정 없음 → 별도 path 가능. spec-8 에서 구체화.
- prebake report 의 schema drift: ReportResponse schema 변경 시 prebake 재실행 필요 (`scripts/seed_reference.py --force`). 자동 schema_version 검증 미도입. 해커톤 단기 운영 가정.
- Upstage quota 잠식 시 응답: spec-7 이 Upstage 429 를 user-facing 에러 (예: `error_code='upstage_quota_exceeded'`) 로 변환. 사용자에겐 "분석 한도 초과, 잠시 후 재시도" 표시.

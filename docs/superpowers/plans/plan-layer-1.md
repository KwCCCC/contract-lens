# Layer 1 — Core Libraries (Stateless) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development`. 본 layer 는 stateless 모듈 묶음이라 worktree 동시 3 fully 활용. Layer 0 의 모든 task 가 done.md 진입한 뒤에만 시작.

**Goal:** 파이프라인 조립 직전 단계까지 — Upstage 4 API client (parse/extract/classify/chat) + embed + PII 마스킹 walker + 캐시 lookup + 도메인 schema seed loader (Chroma + SQLModel) + BM25 lifespan index + 실데이터 seed (≥18 standard row + case + stat + sample HTML 3건 초안) 를 stateless 모듈로 완성한다.

**Architecture:** Stateless 함수 표면만 추가. 파이프라인 호출 (run_pipeline) 은 Layer 2. 본 Layer 의 모든 모듈은 Layer 0 의 `Settings` / `SessionLocal` / Chroma client 를 의존성으로 받지만 *외부 상태 변경 없음* (cost_events INSERT 와 cache_entries INSERT 는 호출자 책임). 단 — `bm25_indexes` 와 `seed loader` 는 lifespan startup 에 부착되어 *프로세스 단위 invariant* 를 충족시킨다.

**Tech Stack:** httpx (async + 30s default timeout), tenacity (retry 1회 5s±2 backoff per-module override), `asyncio.Semaphore` (Tier 0 cap), openai SDK (Solar OpenAI 호환), chromadb (PersistentClient), rank_bm25 (Python in-memory), pyhwp 또는 textract (HwpSource 휴리스틱 fallback), asyncio.create_subprocess_exec (libreoffice).

## 포함 Spec

| Spec | 적용 범위 |
|---|---|
| spec-5 (pii-masking) | §3 10 regex pre-mask + §4 호출 site 표 + §5.3 `pre_mask_for_external` (mapping 반환) + §5.4 restore walker 6 필드 |
| spec-7 (upstage-integration) | §2 4 모듈 + Embedding 모듈 (`backend/src/app/upstage/`) + tenacity + Semaphore + §2.6 `_upstage_call` + `_extract_usage` + `_price` cost log helper + §5.1 NoClausesError + error_code StrEnum + §3.4 libreoffice subprocess |
| spec-6 (domain-schema) | §3 자료별 SQLModel 3종 + §4 Chroma collection 3개 + §5 자료별 후처리 룰 + §5.5 base_id dedup + §5.6 stats year DESC + §5.7 precedents top-1 + §5.8 embedding 일관성 + §7 prebake CLI 골격 (Chroma indexing 만, sample reports 적재는 Layer 2 prebake) |
| spec-4 (cache-strategy) | §3 cache_entries lookup-then-branch + §3.3 stream-to-disk 패턴 + §3.4 sha256 |
| spec-15 (domain-knowledge) | 단계 (1) — seed JSON 실데이터 ≥18 row, case ≥10 row, stat ≥5 row, sample HTML 3건 narrative 매트릭스 (단계 (2) iteration 은 Layer 2) |

## 산출 디렉토리 트리 (Layer 1 종료 시 신규)

```
backend/src/app/
  upstage/
    __init__.py
    client.py                # httpx AsyncClient + tenacity + Semaphore 표 + _upstage_call wrapper
    parse.py                 # parse(file_path: Path) -> ParsedDocument
    extract.py               # extract(file_path: Path, schema: ExtractSchema) -> ExtractedFields
    classify.py              # classify(file_path: Path) -> ContractType  (단일 호출, batch 미도입)
    chat.py                  # chat(messages, response_format, seed) -> ChatResponse
    embed.py                 # embed_batch(texts: list[str]) -> list[Vector]  (batch=100)
    libreoffice.py           # convert_doc(file_path) -> Path (PDF)
    hwp.py                   # convert_hwp(file_path) -> Path (PDF, 휴리스틱 5MB/10MB)
    pricing.py               # _price(api, usage) -> Decimal (USD)
    errors.py                # NoClausesError, UpstageSchemaMismatch, UpstageQuotaError 등
  pii/
    __init__.py
    patterns.py              # 10 regex + ACCOUNT ≥10자리 + 사업자번호
    masker.py                # pre_mask_for_external(text) -> (masked, mapping)
    walker.py                # restore_for_live(clean_report, parties) -> live_report  (6 필드 walker)
    audit.py                 # consent_acknowledged_at helper
  cache/
    __init__.py
    repository.py            # lookup_cache(sha) + insert_cache_entry + hit_count UPDATE
    sha256_stream.py         # _stream_and_hash(upload) -> (Path, sha256)
  domain/
    __init__.py
    constants.py             # DIMENSION_META (10 dimension + risk_critical flag), STAGE_LABELS
    seed_loader.py           # load_standards / load_cases / load_stats (Pydantic 검증 + id 중복 abort)
    indexer.py               # index_standards_to_chroma (row 복제, 1 vector × N dim metadata)
    retrieval.py             # 후처리 룰 (_post_standards / _post_precedents / _post_stats) — 점수 계산은 Layer 2
    bm25.py                  # Bm25Indexes dataclass + build_indexes() lifespan helper
  prebake/
    __init__.py
    seed_cli.py              # `python -m app.prebake.seed_cli` (Chroma 자료 3종 indexing, sample reports 미적재)

backend/tests/
  upstage/                   # 각 모듈 unit test
  pii/
  cache/
  domain/

data/seeds/
  standard.json              # ≥18 row 실데이터 (정규직/기간제/단시간 × 10 dimension 매트릭스)
  case.json                  # ≥10 판례 (위약 예정 / 부당해고 / 경업 risk-critical 우선)
  stat.json                  # ≥5 통계 (연도 DESC, industry 일관)
  samples/
    sample-1-normal.html     # 정상 narrative (위반 0 / 부합 N, summary 라인)
    sample-2-warn.html       # amber 우세 (1-3건)
    sample-3-violation.html  # red 우세 (1건 이상 위약 예정)
```

## Task 목록

각 task 의 코드 + acceptance test 는 `tasks/layer-1/T1-*.todo.md` (Plan 2-step).

| Task | 1줄 설명 | spec_refs | depends_on |
|---|---|---|---|
| T1-01-pii-patterns | `pii/patterns.py` 10 regex (이름/전화/이메일/주민/카드/계좌 ≥10자리/주소/도로명/사업자번호 + ACCOUNT 강건) + unit test 14건 (false positive 4건: 계약일자, 우편번호, 직원번호, 금액) | spec-5 §3 | — |
| T1-02-pii-mask | `pii/masker.py` `pre_mask_for_external(text) -> (str, mapping)` + tuple 반환 시그니처 + placeholder 결정 룰 | spec-5 §5.3 | T1-01 |
| T1-03-pii-walker | `pii/walker.py` `restore_for_live(clean_report, parties) -> live_report` 6 필드 walker (paragraphs.text / marks.text / comparison cells display_text / commentary / summary / 추가 1) | spec-5 §5.4.3, spec-9 D-5 | T1-02 |
| T1-04-upstage-client | `upstage/client.py` httpx AsyncClient (default timeout=30s) + tenacity (retry 1회 5s±2) + `_upstage_call` wrapper + per-module RetryConfig dataclass | spec-7 §2.1 | T0-04 (Layer 0 Settings) |
| T1-05-upstage-errors | `upstage/errors.py` (NoClausesError / UpstageSchemaMismatch / UpstageQuotaError + RFC 7807 매핑 + error_code StrEnum 단일 위치) | spec-7 §5.1, spec-10 §9.4 | T1-04 |
| T1-06-upstage-parse | `upstage/parse.py` parse(file_path: Path) + Semaphore=1 + retry 1회 + has_table/has_stamp/has_handwriting 신호 추출 | spec-7 §2.2, spec-15 D-1 | T1-04 |
| T1-07-upstage-extract | `upstage/extract.py` extract(file_path: Path, schema) + Semaphore=2 + IE 스키마 빌더 (계약 종류별) | spec-7 §2.3 | T1-04 |
| T1-08-upstage-classify | `upstage/classify.py` classify(file_path: Path) -> ContractType + Semaphore=2 | spec-7 §2.4 | T1-04 |
| T1-09-upstage-chat | `upstage/chat.py` chat(messages, response_format, seed) + JSON mode helper + Semaphore=5 + COMPARE_SEED/SOLAR_SEED_SUPPORTED 분기 | spec-7 §2.5 | T1-04 |
| T1-10-upstage-embed | `upstage/embed.py` embed_batch(list[str]) batch=100 1회 호출 + vector dict lookup + Semaphore=1 | spec-7 §2.6, spec-6 §5.8 | T1-04 |
| T1-11-upstage-libreoffice | `upstage/libreoffice.py` asyncio.create_subprocess_exec + timeout 60s + SIGTERM 5s grace + warmup helper | spec-7 §3.4 | T1-04 |
| T1-12-upstage-hwp | `upstage/hwp.py` HwpSource 휴리스틱 5MB/10MB + two-phase validate | spec-7 §3.4 추가, spec-1 §3.4 | T1-11 |
| T1-13-upstage-cost | `upstage/pricing.py` `_price(api, usage)` + `_extract_usage` + `_upstage_call` 에 cost_events INSERT fire-and-forget hook | spec-7 §2.6, spec-14 §3 | T0-06 (cost_events SQLModel) |
| T1-14-cache-sha | `cache/sha256_stream.py` `_stream_and_hash` (UploadFile chunk → tmp file + hashlib.sha256 incremental) | spec-4 §3.4 | T0-06 |
| T1-15-cache-repo | `cache/repository.py` lookup_cache + insert_cache_entry + hit_count UPDATE (lost update 허용) | spec-4 §3.1, §3.2 | T0-06, T1-14 |
| T1-16-domain-constants | `domain/constants.py` DIMENSION_META 10 dimension (risk_critical 3종 표시: penalty_predetermined / dismissal / non_compete) + STAGE_LABELS 한국어 9종 | spec-15 D-2, spec-10 §6 | — |
| T1-17-domain-seed-loader | `domain/seed_loader.py` Pydantic v2 Literal 패턴 + cross-row id 중복 abort + dimension_keys list 검증 + .go.kr/.or.kr suffix 검증 | spec-6 §3, §7.1, spec-15 D-4 | T1-16 |
| T1-18-domain-indexer | `domain/indexer.py` standard row 복제 (1 vector × N dim metadata, base_id metadata 운반) + Chroma collection 3종 적재 | spec-6 §4, §5.2 | T1-17, T1-10 |
| T1-19-domain-retrieval-post | `domain/retrieval.py` `_post_standards` (base_id dedup) + `_post_precedents` (vector top-1 + court/decided_at) + `_post_stats` (year DESC + industry display). retrieval 점수 계산은 Layer 2 | spec-6 §5.5-§5.7 | T1-18 |
| T1-20-bm25-lifespan | `domain/bm25.py` Bm25Indexes dataclass + `build_indexes()` lifespan startup, FastAPI lifespan 에 부착, fail-fast on 부재 | spec-9 D-2 | T1-18, T0-09 |
| T1-21-prebake-cli-stub | `prebake/seed_cli.py` (Chroma indexing 만 실행: load_standards → index_standards_to_chroma → load_cases → index_precedents → load_stats → index_stats). Sample reports 적재는 Layer 2 prebake | spec-6 §7, spec-15 §3.6 단계 (1) | T1-18 |
| T1-22-seed-standard-data | `data/seeds/standard.json` ≥18 row 실데이터 (정규직/기간제/단시간 × 10 dimension, .go.kr 출처 메타 필수) | spec-15 §10.1, §10.5 | T1-17 (검증) |
| T1-23-seed-case-data | `data/seeds/case.json` ≥10 판례 (위약 예정 / 부당해고 / 경업 risk-critical 우선 + 추가 amber 사례 + 출처 .go.kr / .or.kr suffix) | spec-15 §10.3 | T1-17 |
| T1-24-seed-stat-data | `data/seeds/stat.json` ≥5 통계 (수습 평균 / 연차 등, year DESC, industry 일관 라벨) | spec-15 §10.4 | T1-17 |
| T1-25-sample-html-draft | `data/seeds/samples/*.html` 3건 초안 (narrative 매트릭스 1차) — Layer 2 prebake 결과와 대조 후 iterative 조정 | spec-15 §10.2, §10.5 | T1-16 |

총 25 task. 동시 실행 가능 그룹 (최대 worktree 3):

- batch A (no Layer-1 deps): T1-01, T1-04, T1-16 (3 동시)
- batch B: T1-02, T1-05, T1-06~T1-12 (cap 3), T1-14, T1-17
- batch C: T1-03, T1-13, T1-15, T1-18, T1-22, T1-23, T1-24, T1-25
- batch D: T1-19, T1-20, T1-21

## Layer 1 DoD (멀티 게이트)

- [ ] **G-1 acceptance**: T1-01 ~ T1-25 각 task acceptance test (단위 모듈 호출 + 입력/출력 매트릭스) 통과
- [ ] **G-2 unit**:
  - `cd backend && uv run pytest tests/upstage tests/pii tests/cache tests/domain -v` 통과 — Upstage 호출은 `httpx.MockTransport` stub fixture 사용 (실 API 미호출), seed 4종은 실파일 로딩
- [ ] **G-3 lint/type**:
  - `uv run mypy --strict src/app/upstage src/app/pii src/app/cache src/app/domain src/app/prebake` 통과
  - `uv run ruff check src/app/{upstage,pii,cache,domain,prebake}` clean
- [ ] **G-4 spec-checklist**:
  - spec-5 §3 의 10 regex 가 `patterns.py` 에 *정확히* 10개 존재 (`grep -c "^[A-Z_]*_PATTERN\s*="`)
  - spec-7 §5.2 호출 site 표의 6 함수 시그니처가 모듈에 존재 (file_path: Path 시그니처 검증)
  - spec-6 §3 자료별 필드 표 ↔ SQLModel + Pydantic 1:1 (필드 누락 0)
  - spec-15 §10.5 narrative 매트릭스 (sample 1/2/3 의 carded count, summary 문구 톤) 가 HTML 의 placeholder 텍스트와 일치 (정규식 검증, 실 Solar 출력 대조는 Layer 2)
  - spec-15 §10.1 standard row count ≥18 (`jq '. | length' data/seeds/standard.json`)
  - spec-15 §10.3 case row count ≥10
  - spec-15 §10.4 stat row count ≥5
- [ ] **prebake 부분 실행 검증**:
  - `python -m app.prebake.seed_cli --chroma-only` 실행 → Chroma 3 collection 에 row 적재 (standard ≥18 × N dim 매트릭스 복제 / case ≥10 / stat ≥5) + cross-row id 중복 0
  - lifespan startup 시 `Bm25Indexes` 빌드 성공 (standard ≥18 row 인덱스 + base_id metadata 운반 확인)
  - `python -m app.prebake.seed_cli --chroma-only --dry-run` 가 .go.kr/.or.kr suffix 검증 abort 발동 확인 (negative test)
- [ ] **PII walker round-trip**: `pytest tests/pii/test_walker.py` — 6 필드에 placeholder 주입 → restore → 원본 동일성 확인
- [ ] **Upstage stub coverage**: 4 API 모듈이 mock 응답으로 happy + 4xx + 5xx + timeout + quota exceeded 5 시나리오 모두 통과 (각 시나리오마다 tenacity 동작 검증 포함)

## Layer 2 진입 조건

- Layer 1 DoD 모두 [x]
- `tasks/layer-1/` 의 모든 `T1-*.done.md` 존재
- `data/seeds/` 의 4 파일 (standard/case/stat + sample HTML 3) 모두 실데이터 적재
- Chroma 3 collection 영속 + Bm25Indexes lifespan startup 가 fail-fast 없이 통과
- `scripts/advance-layer.sh 2` exit 0

## 주요 의존 spec 인용

- spec-5 §5.3: `pre_mask_for_external` 시그니처는 `(text: str) -> tuple[str, dict[str, str]]` — *tuple 반환* 강제 (이전 단일 반환과 호환 끊김, spec-9 D-4 trigger)
- spec-7 §2.6: cost_events stage enum = `compare` / `classify` 단일 (match/synth 폐기). client wrapper 에서 `stage` / `mode` / `job_id` 를 인자로 받음
- spec-6 §5.5: standards 후처리 = 카드 dimension filter 후 base_id 단위 dedup, base_id = chroma metadata `base_id` 키
- spec-6 §5.8: embedding 모델 일관성 — index 측 (T1-18) 과 query 측 (Layer 2 T2-09) 가 동일 endpoint/모델 사용 강제
- spec-15 §10.2 sample 1: narrative = "총 N 조항 검토 · 위반 0 · 부합 N" summary 라인 + RiskList 빈 영역 안내 — sample HTML 초안 (T1-25) 의 placeholder text 와 일치
- spec-15 §3.6 단계 (1): seed 4종 + Chroma indexing 까지 (sample reports 적재 = 단계 (2) Layer 2)

## 산출물 검증 명령

```bash
cd backend
uv run pytest tests/upstage tests/pii tests/cache tests/domain -v
uv run mypy --strict src/
uv run ruff check src/

# seed 적재 검증
uv run python -m app.prebake.seed_cli --chroma-only
sqlite3 ../data/contract.db "SELECT COUNT(*) FROM standard_clauses;"   # ≥18
uv run python -c "
import chromadb
c = chromadb.PersistentClient('../data/chroma')
for name in ['standards', 'precedents', 'stats']:
    col = c.get_collection(name)
    print(name, col.count())
"  # standards >= 18 × dim 복제 수, precedents >= 10, stats >= 5

# spec checklist lint
../scripts/verify-task.sh layer-1
../scripts/advance-layer.sh 2
```

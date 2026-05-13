# 계약돋보기 — Spec Index

연고전 AI 해커톤 Business Track 출품작. 제출 마감 2026-05-15.

## 워크플로우

- **분할 깊이**: 옵션 C — 컴포넌트 단위 14 spec (도메인 별도)
- **결정 방식**: spec 하나당 별도 세션, 세션 안에서 아래 *Skill 선택 가이드* 에 따라 brainstorming 메인 + 필요 시 grill 보조
- **세션 시작 시 우선 로드**: 이 파일 + `docs/contract-magnifier-proposal.pdf` + `docs/superpowers/meeting-prep/2026-05-11-brainstorming-notes.md` + `demo/index.html`. 그리고 진행 중 spec 의 의존 spec (이미 완성된 것).

## Skill 선택 가이드

사용자 결정: **모든 14 spec 에 brainstorming + grill-me 2-stage 일관 적용**. 시간 제약 무시, 품질 우선.

| Stage | Skill | 역할 | 시점 |
|---|---|---|---|
| 1차 | `superpowers:brainstorming` | 옵션 비교 + trade-off + 권장 + 결정 (greenfield) | 모든 spec 진입 시 |
| 2차 | `superpowers:grill-me` | 1차 draft 의 실패 모드·엣지·hole stress-test (적대적) | brainstorming 으로 1차 draft 완성 후 |
| 검증 | `oh-my-claudecode:architect` | spec 묶음 단위 architectural 리뷰 | 1·2 묶음 / 3~6 묶음 / 7~10 묶음 / 11~13 묶음 후 |
| 미사용 | `ouroboros:interview` | (해커톤 timeframe + 컴포넌트 boundary 로 요구 이미 명확. 본 프로젝트 비채택) | - |

**Sequence per spec**: brainstorming 1결정씩 옵션 비교 → 1차 draft 작성 → grill-me 로 hole 발굴 → draft 수정 → 확정.

**grill-me 가 특히 critical (해당 spec 의 hole 이 외부 손해로 직결)**: 5 (pii-masking: 개인정보 leak), 7 (upstage-integration: API 실패), 8 (pipeline-orchestration: 부분 실패·비용 누수), 9 (comparison-engine: false +/- legal liability). 나머지 10개 spec 도 grill 진행하되 *발견 기대치 낮음* — 빠르게 한 라운드만 돌리고 다음으로.

## 사용자 작업 영역

- Solo dev: UI/UX + DB + Backend 전부 담당
- 강점: Python / FastAPI / Pydantic
- 약점: Frontend
- 다른 팀원: 도메인 리서치 (`spec-15-domain-knowledge.md`, 별도 진행)

## 이미 정해진 사항 (모든 spec 의 전제)

- **Wedge**: 근로계약서 (사회초년생 narrative)
- **데모 요구**: 실제 작동 (단순 mock 아님), 다른 팀이 URL 접속해서 본인 PDF 업로드 가능
- **Tier 1 (cache hit) + Tier 2 (라이브 분석) 모두 작동** — fallback 시각이 아니라 `cache_key = sha256(upload_bytes)` 기반 캐시 architecture
- **수익 모델**: B2C 직접결제 (1년차) + B2B SaaS (2년차+), 변호사 연결 = 외부 무료 송출 (수수료 0원, §34 회피)
- **차별화 핵심 인터랙션**: 위험 태그 카드 클릭 → 4단 비교 펼침 (내 계약 / 표준 / 통계 분포 / 판례 + 출처 링크)
- **디자인 스타일**: Trust & Authority (Navy #0F172A + Blue CTA #0369A1 + slate-50 배경, Noto Sans KR, SVG 아이콘 only, AI 보라/핑크 그라데이션 배제)
- **UI/UX quality baseline**: `demo/index.html` — 사용자 채택 *최소 기준*. spec-11 (design-system) · spec-12 (frontend-architecture) · spec-13 (ui-interactions) 진입 시 이 파일을 reference 로 받고, 최종 산출 데모는 이 수준 *이상* 이어야 함 (단축 placeholder 카드 3건 풀구현, Tier 2 라이브 분석 흐름 추가 등 확장)

## Stack 결정 (spec-1 에 확정)

자동 결정 사항 폐기. spec-1 brainstorming 에서 옵션 비교로 모두 재결정. 결정 결과는 `spec-1-system-architecture.md` 의 §2 decision log (S-0 ~ S-12) 참고. 후속 spec 은 spec-1 의 결정을 전제로 깔되, 새 stack 결정이 필요한 경우 해당 spec 안에서 brainstorming.

## Spec 진행 상태

| # | Spec | 의존 | 스킬 | 상태 | 파일 |
|---|---|---|---|---|---|
| 1 | system-architecture | - | brainstorming → grill-me | **완료** (grill 6 라운드, 2026-05-12) | `spec-1-system-architecture.md` |
| 2 | deployment-infra | 1 | brainstorming → grill-me | spec-1 에 흡수 (Railway + Vercel, §7) — 별도 spec 미생성 | - |
| 3 | data-model | 1 | brainstorming → grill-me | **완료** (grill 3 라운드, 2026-05-12, spec-4 D-6 + spec-5 §12 의 13 패치 반영) | `spec-3-data-model.md` |
| 4 | cache-strategy | 3 | brainstorming → grill-me | **완료** (grill 4 라운드, 2026-05-12) | `spec-4-cache-strategy.md` |
| 5 | pii-masking | 3 | brainstorming → grill-me *(critical)* | **완료** (grill 9 라운드, 2026-05-12) | `spec-5-pii-masking.md` |
| 6 | domain-schema | 3 | brainstorming → grill-me | **완료** (grill 8 라운드, 2026-05-13) | `spec-6-domain-schema.md` |
| 7 | upstage-integration | 1, 2 | brainstorming → grill-me *(critical)* | **완료** (grill 5 라운드, 2026-05-12) | `spec-7-upstage-integration.md` |
| 8 | pipeline-orchestration | 3, 4, 5, 7 | brainstorming → grill-me *(critical)* | **완료** (grill 6 라운드, 2026-05-13) | `spec-8-pipeline-orchestration.md` |
| 9 | comparison-engine | 3, 6, 8, 15 | brainstorming → grill-me *(critical)* | **완료** (grill 7 라운드, 2026-05-13) | `spec-9-comparison-engine.md` |
| 10 | api-contract | 8, 9 | brainstorming → grill-me | **완료** (grill 5 라운드, 2026-05-13) | `spec-10-api-contract.md` |
| 11 | design-system | - | brainstorming → grill-me | **완료** (grill 1 라운드, 2026-05-13) | `spec-11-design-system.md` |
| 12 | frontend-architecture | 10, 11 | brainstorming → grill-me | **완료** (grill 12 라운드, 2026-05-13) | `spec-12-frontend-architecture.md` |
| 13 | ui-interactions | 11, 12 | brainstorming → grill-me | **완료** (grill 9 라운드, 2026-05-13) | `spec-13-ui-interactions.md` |
| 14 | observability | 1, 7, 8 | brainstorming → grill-me | **완료** (grill 6 라운드, 2026-05-13) | `spec-14-observability.md` |
| 15 | domain-knowledge | - | brainstorming → grill-me | **완료** (grill 10 라운드, 2026-05-13) | `spec-15-domain-knowledge.md` |
| 16 | dev-and-test-strategy | 1 | brainstorming → grill-me | **완료** (grill 7 라운드, 2026-05-12) | `spec-16-dev-and-test-strategy.md` |
| 17 | administrative-actions | 5, 7, 9, 10, 11, 12, 13, 14, 15 | brainstorming | **brainstorming 완료** (2026-05-14, grill 미진행) | `spec-17-administrative-actions.md` |

## Spec 동기화 (P3) 진행 상태

INDEX 의 trigger 들을 target spec 별 사이클로 묶어 적용. 사이클 순서는 incoming trigger 수 + 의존 그래프 기준.

| 사이클 | Target | Status | Applied |
|---|---|---|---|
| 1 | spec-1 | done | 2026-05-13 — 15 trigger (spec-4/8/10/11/14/15 발신) + C1 미주 (detect_source vs _detect_source_kind 별개 명시) + §4.1 cap 가정 표현 정리 |
| 2 | spec-3 | done | 2026-05-13 — 11 trigger + dead text 1건 정리 (line 588 "4 테이블"). cost_events 신설 (§3.6) + PRAGMA §3.6 → §3.7 rename. ER 다이어그램 + SQLModel + retention (5) 추가 |
| 3 | spec-5 | done | 2026-05-13 — 2 trigger (§6.6 P-1 spec-15 §10.5.1 정합 + §7.4 spec-14 admin cross-ref). IP 관련 재검증 OK (D-4 미도입 명시, 잔존 0) |
| 4 | spec-8 | done | 2026-05-13 — 7 trigger (cancel 404/409 매트릭스, GET /result 410 통일, PendingOptIn.parties field, opt_in 핸들러 사전 404, `_enter_stage` StageEvent + current_stage_started_at, retrieving item emit 2 helper, TaskManager.size). C2 보류 해제 (Railway 30s vs spec-8 5s 충돌 아님 — 다른 layer) |
| 5 | spec-4 | done | 2026-05-13 — 2 trigger (§3.2 Tier 2 완료 트랜잭션 표현을 pipeline 완료 jobs done + OptInStore.put / 영속 시점은 opt_in=true 핸들러로 분리, §10.2 spec-8 행 갱신). spec-12 fake 위치·흐름 분할 재검증 OK |
| 6 | spec-7 | done | 2026-05-13 — 2 trigger (§2.6 cost log + usage 추출 신설: `_upstage_call` / `_extract_usage` / `_price` + cost log 위치 표, §7.2 spec-14 위임 행 갱신) + C1 cross-ref (§7.2 spec-8 retrieving item emit 책임 명시). spec-13 trigger 는 spec-8 §2.5 helper 로 닫힘 — spec-7 측 변경 불필요 |
| 7 | spec-11 | done | 2026-05-13 — §2.5 사용 가이드 표에 admin 활용 행 1줄 추가 (risk-bg-amber / risk-bg-red + risk-red + spec-14 §5.2 cross-ref) |
| 8 | spec-13 | done | 2026-05-13 — 사이클 14 와 묶어 일괄 처리 (아래 사이클 14 참고) |
| 9 | spec-1 | done | 2026-05-13 — §4 stage 6 retrieving (Reranker 미도입) + §4.1 Layer 3 (Reranker 행 삭제 + concurrency 10→5) + §5 / §8 환경변수 (UPSTAGE_RERANKER 삭제, RRF_K/RRF_MIN_SCORE/COMPARE_SEED/SOLAR_SEED_SUPPORTED 4건 추가) + §6 실패 모드 (Reranker 행 삭제) + §11 향후 확장 (Reranker 행 갱신 + 형태소 분석기 1행 추가) |
| 10 | spec-5 | done | 2026-05-13 — §4.2 호출 site 표 (live restore 6 필드 walker 1행 추가) + §5.3 pre_mask_for_external 시그니처 ((str, mapping) tuple 반환) + §5.4.3 restore_for_live walker 패턴 |
| 11 | spec-7 | done | 2026-05-13 — §2.6 cost log stage enum (match/synth 폐기, compare/classify 단일) + §3 호출 site 표 갱신 (rerank 행 삭제) + §5.1 NoClausesError 추가 + error_code 표 analysis_no_clauses 1행 추가 + §5.2 retrieving 행 Reranker 미도입 명시 |
| 12 | spec-8 | done | 2026-05-13 — §2.1 run_pipeline NoClausesError catch 분기 + §2.2 AnalysisResult dataclass + analyze_to_clean_report / _analyze_with_stage_events 반환 type + classifying = dimension 매핑 + §2.3 prebake 갱신 + §2.5 walker 시그니처 + §7.1 _complete_pipeline_pending_optin analysis source + §7.2 restore_report_for_live 6 필드 |
| 13 | spec-10 | done | 2026-05-13 — §7.1 ReportResponse 8 Pydantic 클래스 표 (Mark/Paragraph/ClauseMetadata/StandardCell/PrecedentCell/StatCell/Comparisons/ClauseCard/RiskSummary/ReportResponse) + §9.4 error_code 표 analysis_no_clauses 1행 + rerank_failed 미주 |
| 14 | spec-13 | done | 2026-05-13 (사이클 8 묶음) — §3 interface 전면 교체 (spec-9 §7.1 cross-ref) + §7 ComparisonGrid clause prop + 미가용 셀 relevant=false 분기 + §7.1 ComparisonRow cell prop + §8 DistributionBar/PrecedentBox 폐기·통합 + §6 RiskCard clause prop / red·amber 만 / BADGE_LABEL + §6.2 RiskList clauses prop / sortClauseCards + 빈 리스트 안내 + §13.5 InlineReportError analysis_no_clauses 분기 + §15 HeroSummary report prop + RiskSummaryLine 컴포넌트 + SummaryCard 폐기 + §15.2 LawyerCTAPanel risk_summary prop. D-2 4종, 도식 갱신, retrieving stage clauses 표기. DistributionBar 폐기 결정 (사용자 confirm) |
| 15 | spec-15 | done | 2026-05-13 — §4 카드 단위 룰 dimension 매핑된 조항만 (사실 기술 조항 미포함) + NoClausesError 경로 명시 + §10.2 sample 1 narrative 옵션 Q frame ("위반 0 / 부합 N" summary 라인 + RiskList 빈 영역 안내, iterative 회로에서 amber 1건 확보 권장 미주) |
| 16 | spec-9 / spec-10 / spec-12 / spec-13 / spec-15 / spec-7 / spec-14 | pending | spec-17 trigger — 변호사 추천 UI 전면 폐기 (RiskSummary.lawyer_cta 룰·필드·LawyerCTAPanel·LawyerLinkCta·송출 정책 절 삭제) + AdminCTAPanel / ChatbotPanel / PackagePage 신규 + cost_events stage='chatbot' 추가. 본문 수정은 plan 단계에서 일괄 처리 |

각 사이클 절차: (a) target spec + incoming source spec 읽기 → (b) 변경 항목 표 + cross-ref lint 추출 → (c) 사용자 confirm → (d) Edit 일괄 적용 → (e) grep 검증 → (f) 본 표 status 갱신.

---

## Spec-1 완료 요약 (2026-05-12)

`spec-1-system-architecture.md` 확정. 자세한 내용은 해당 파일 참고. 후속 spec 진입 시 본 spec 의 §2 decision log + §13 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 13개**: Vite SPA + FastAPI 분리 / React + TS / Python 3.12 / shadcn + Tailwind v3 / SQLite + Chroma / openai SDK + httpx (langchain 미도입) / Hybrid Retrieval RAG (Agentic 미도입) / SQLModel + Alembic / asyncio.create_task + lifespan TaskManager / sse-starlette SSE / OpenAPI git 커밋 + openapi-fetch / uv + pnpm / Railway + Vercel / 익명 + per-IP 10 cap + 100p / pydantic-settings + GET /api/v1/config

**Mode A (샘플 직접 조회)** + **Mode B (업로드 분석)** 두 시연 흐름. Mode A 는 sha256 매칭 불필요로 wifi / Upstage 호출과 무관.

**grill 6 라운드 보정**: libreoffice asyncio.subprocess + semaphore / HwpSource two-phase validate / prebake 대체 흐름 (Mode A) / sse-starlette proxy 호환 + 실측 체크리스트 / OpenAPI schema git 커밋 + drift 검증 / 시연 D-3 부터 auto-deploy off.

## Spec-4 완료 요약 (2026-05-12)

`spec-4-cache-strategy.md` 확정. 후속 spec 진입 시 본 spec 의 §1 decision log + §10.1 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 6개**: 동기 lookup-then-branch 단일 endpoint / `sha256(raw upload bytes)` + stream-to-disk / Tier 1 hit 시 서버 즉시 done insert + 클라 fake 애니 + POST 응답에 status+report_id / prebake cache_entries 등재 (Mode A·B reports 공유) / Tier 2 race 는 INSERT OR IGNORE + 3-statement 단일 트랜잭션 + hit_count lost update 허용 + single-flight 미도입 / **per-IP cap·global concurrency cap 미도입** (Upstage quota + stream-to-disk + retention + service shutdown 의존)

**grill 4 라운드 보정**: Mode B sample 파일 hit 의 byte-perfect 의존 명시 / stream-to-disk 패턴으로 메모리 O(1) / Tier 2 완료의 3-statement 단일 트랜잭션 + cancel UX 는 spec-8 위임 / IP cap 자체 제거 (사용자 결정).

**선행 spec 갱신 필요** (D-6 의 IP cap 제거 결정 영향):
- spec-1 §13: "per-IP 10 cap" 제거 → "익명 + 100p, abuse 방지는 Upstage quota 의존"
- spec-3 §3.1, §4: `jobs.ip_hash` 컬럼 + `idx_jobs_ip_created` 인덱스 제거
- spec-5 범위 축소: IP 관련 (ip_hash, DAILY_SALT, per-IP 카운터) 제거 → PII 마스킹만 남음

**다음 우선순위 spec**: spec-5 (pii-masking, *critical*) — 범위 축소 후 PII 마스킹만 결정. 또는 spec-7 (upstage-integration, *critical*) — Upstage 호출 / 실패 매핑 / quota 처리가 spec-4 / spec-8 의 전제.

## Spec-7 완료 요약 (2026-05-12)

`spec-7-upstage-integration.md` 확정. 후속 spec 진입 시 본 spec 의 §1 decision log + §7.1 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 5개**: API 별 모듈 + 함수 표면 (`backend/src/app/upstage/`, file_path 시그니처) / tenacity + per-module RetryConfig (client default 30s, per-call override, retry 1회 5s±2 backoff) / module-level Semaphore + Tier 0 cap 표 (Parse=1 / Extract=2 / Classify=2 / Chat=5 / Embed=1 / Rerank=5) + Embedding batch=100 1회 호출 + vector dict lookup / **모든 stage fail-fast** (partial 결과·threshold 미도입, Reranker 도 spec-9 가 채택 시 fail-fast) / libreoffice asyncio.create_subprocess_exec + timeout 60s + SIGTERM 5s grace + warmup=true + HwpSource 휴리스틱 5MB/10MB 확정.

**grill 5 라운드 보정**: (1) parse / extract / classify 의 시그니처를 `file_path: Path` 로 변경 (spec-4 stream-to-disk 와 정합, retry 안전). (2~3) partial threshold 폐기 결정 — fail-fast 채택, Solar chat JSON 안정성 의존, 시연 안전성은 Mode A cache hit + 운영자 재업로드 안내. (4) httpx client default timeout=30s, per-call override 강제, per-module RetryConfig dataclass. (5) prebake separate process 의 cap 우회는 운영 룰 미강제 (시연 중 prebake 실행 시나리오 없음 가정).

**선행 spec 갱신 완료** (spec-1):
- §3.4 HwpSource 휴리스틱 수치 확정 + 환경변수 추가
- §4.1 Layer 3 표 — embed batch + vector dict lookup 으로 정정 (사전 embed row 추가)
- §5 한도 표 — Upstage cap 5개 추가
- §6 실패 모드 표 — fail-fast 로 정정
- §8 환경변수 표 — Upstage cap 5 + libreoffice 3개 + `LIBREOFFICE_WARMUP` 기본값 true 변경
- §11 향후 확장 경로 — Async Doc Parse swap 1행 추가

**다음 우선순위 spec**: spec-5 완료 후 자연스럽게 spec-8 (pipeline-orchestration, *critical*) — spec-3/4/5/7 의 의존이 모두 닫힘.

## Spec-5 완료 요약 (2026-05-12)

`spec-5-pii-masking.md` 확정. 후속 spec 진입 시 본 spec 의 §1 decision log + §13 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 5개**: (D-1) Hybrid PII 탐지 — IE 스키마 path + regex backstop, NER/LLM 호출 미도입 / (D-2) B 집합 (강·금융·연락·인적·주소 식별자 + 사업자번호) + F2-opt-in 안전형 (디폴트 폐기 + opt-in 시 7일 masked + 영구 가명 집계 + 가드레일 8 룰) + opt-in 모달 대등 표시 / (D-3) Single source + egress mask, opt-in timeout 30분 (분석 완료 기준) / (D-4) ip_hash 컬럼·인덱스·SALT 알고리즘 모두 미도입 (spec-4 D-6 와 정합), application log raw IP 보존 / (D-5) Document Parse raw 송신 (불가피) + IE/Solar 송신 전 10 패턴 pre-mask + 위탁 고지 inline 영구 + 매 업로드 체크박스 (α) + audit trail (consent_acknowledged_at).

**grill 9 라운드 보정**: (1) 사업자번호 mask 추가 — B 집합 + 10 패턴 + dimension 금지, 근로 wedge 의 고용주 평판 leak 회피. (2) opt-in 사용자 인증은 해커톤 timeframe 무처리 (운영 단계 trigger 미주). (3) _ACCOUNT 패턴 ≥10 자리 강제로 계약일자·우편번호 false positive 차단. (4) prebake (Mode A) PII 처리 5 룰 P-1~P-5 신설 + redact_report 강제. (5) Solar 환각 PII 방어 placeholder 흐름 §5.4 + H-1~H-4 prompt 룰. (6) opt-in 모달 dismiss = opt_in=false 명시 발송 4 hook + beforeunload sendBeacon + first-write-wins idempotency. (7) consent_acknowledged 서버 측 검증 + audit trail 컬럼. (8) process restart 시 B (startup cleanup) + C (메모리 검증 410). (9) Mode A / Tier 1 cache hit / Tier 2 의 동의 흐름 매트릭스 + "Upstage 송신 없음" 라벨.

**선행 spec 갱신 완료** (spec-3 에 13 패치 반영):
- spec-3 D-1 "4 테이블" → "5 테이블"
- spec-3 `jobs.opt_in` BOOLEAN NULL + `jobs.consent_acknowledged_at` DATETIME NOT NULL 컬럼 추가 (§3.1 + ER 다이어그램)
- spec-3 `aggregated_stats` 테이블 (§3.5) + AggregatedStat SQLModel + `idx_agg_stats_filter` 인덱스 추가
- spec-3 §5 retention 룰 (1b) 추가 — `UPDATE jobs SET opt_in=false WHERE status='done' AND opt_in IS NULL`
- spec-3 §4 `idx_jobs_status_optin` 인덱스 추가
- spec-3 §3.1 / §2 ER / §4 / §6 SQLModel / §9 위임 / §11 미주 의 `ip_hash` / `idx_jobs_ip_created` / DAILY_SALT 잔여 모두 삭제

**산출물**: `spec-5-pii-masking.md` + 위탁 고지 UI 후보 mockup `_mockup-spec-5-consent.html`.

**다음 우선순위 spec**: spec-8 (pipeline-orchestration, *critical*) — spec-3/4/5/7 모두 닫혀 의존 충족. 단 *spec-3 보정* 을 먼저 적용해야 spec-8 의 jobs state machine·트랜잭션 경계 정의 시 정합성 유지.

## Spec-8 완료 요약 (2026-05-13)

`spec-8-pipeline-orchestration.md` 확정. 후속 spec 진입 시 본 spec 의 §1 decision log + §8.1 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 6개**: (D-1) 단일 `run_pipeline` + 순차 await + helper, 분석 stage 는 `analyze_to_clean_report` (순수) + `_analyze_with_stage_events` (event 래퍼) 로 분리 — prebake script 공유 / (D-2) in-memory pub/sub + DB-first commit→publish + subscribe-before-read + seq dedup, QueueFull 시 EOF sentinel force-disconnect, uvicorn `--workers 1` 강제 / (D-3) `dict[job_id, Task]` strong ref + done callback, cancel = task.cancel(), SIGTERM 5s grace, `_mark_cancelled` WHERE `status IN ('queued','running')`, **재진입 없음** / (D-4) parse 까지 디스크 + 이후 메모리, cleanup 4단, `_detect_source_kind` 확장자 기반, UNKNOWN 사전 422 / (D-5) `OptInStore` 메모리 store + pipeline 완료 시 영속 0 + opt_in=true 트랜잭션 (jobs UPDATE 먼저 → reports INSERT → cache_entries INSERT OR IGNORE) + sweeper 60s + `OptInStore` 가 미결정 결과 source-of-truth + GET /result 매트릭스 + `restore_report_for_live` walker / (D-6) **pool_size=1 + max_overflow=0**.

**grill 6 라운드 보정**: (1) SSE catch-up race — subscribe → read → catch-up 순서 + queue seq dedup. (2) cancel-before-running 잔존 hole — `_mark_cancelled` WHERE 확장 + `_transition_running` rowcount=0 RuntimeError. (3) pool 명세 + POST 핸들러 try/finally + `_stream_and_hash` 내부 except 안전판. (4) RETURNING 통합 + `OptInStore` invariant + GET /result 매트릭스 + `restore_report_for_live` walker (spec-5 §4.2 보정 trigger). (5) slow consumer 회복 EOF sentinel + prebake `analyze_to_clean_report` 공유 + uvicorn workers=1 강제 (spec-1 §7 보정 trigger). (6) 확장자 기반 source 판별 + 재진입 없음 정책 명시 + `_stream_and_hash` 안전판 명시.

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 spec 또는 plan 단계 진입 시 적용):
- spec-1 §7 Procfile: Railway start command `--workers 1` 명시
- spec-1 §3.3: source 판별 위치 = `_detect_source_kind` 확장자 기반 (본 spec §5.2)
- spec-4 §3.2: "Tier 2 완료 3-statement 트랜잭션" 표현 갱신 — reports/cache_entries INSERT 시점 = opt_in=true 핸들러
- spec-4 §10.2 위임 표: spec-8 행에 "reports/cache_entries 영속 시점" 1행 추가
- spec-5 §4.2 호출 site 표: "live restore — `restore_report_for_live` walker" 1행 추가

**다음 우선순위 spec**: spec-10 (api-contract) — 본 spec 가 위임한 (CreateJobBody / SSE event / cancel / opt-in / GET /result / 410·422·425 응답) 항목을 닫음. spec-9 (comparison-engine, *critical*) 는 spec-15 도메인 자료 도착 후 효율적. spec-11 (design-system) / spec-13 (ui-interactions) 는 백엔드 spec 묶음 (spec-10) 완료 후 진입.

## Spec-10 완료 요약 (2026-05-13)

`spec-10-api-contract.md` 확정. 후속 spec 진입 시 본 spec 의 §1 decision log + §12.1 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 5개**: (D-1) Resource 스타일 `POST /api/v1/jobs` + 동기 단일 endpoint + report 독립 자원 (Tier 1 hit = 200 + report inline / Tier 2 miss = 202 + job_id). job sub-resource = events / cancel / opt-in / result. reports/{id} 독립 자원 (Mode A prebaked + Mode B 영속 공유) / (D-2) 별개 Pydantic 모델 5종 (Stage/Progress/Done/Error/Cancelled) + Annotated Discriminated Union + SSE event name 1:1 + `json-schema-to-typescript` 자동 동기화 (`backend/sse_schema.json` git 커밋) + catch-up 은 5종 중 적절한 것 재사용 / (D-3) RFC 7807 strict + 확장 필드 `code` + 전역 exception handler + spec-8 §4.3 닫음 (cancel 404/409) + spec-8 §7.5 닫음 (failed/cancelled GET /result → 410 gone 통일) + STAGE_LABELS 한국어 9종 / (D-4) samples 메타만 (id/title/industry/description/prebaked_report_id) + reports 단일 자원 (Mode A/B 공유) / (D-5) `/api/v1/` prefix + GET /config 4 필드 + 엄격 CORS (allow_credentials=False, methods 3종, headers 3종) + POST 3종 verify_origin dependency + snake_case `<resource>_<action>` operationId + `/healthz` minimal.

**grill 5 라운드 보정**: (Q1) `ReportResponse.parties` 필드 PII leak 위험 → ReportResponse 안에 두지 않음, `PendingOptIn` 별개 메모리 필드. (Q2) STAGE_LABELS 한국어 9종 명시 (Trust & Authority 톤) + `jobs.current_stage_started_at` 컬럼 추가 (spec-3 / spec-8 §3.3 trigger). (Q3) POST /opt-in 매트릭스 보강 + unknown job 사전 검증 → 404 (spec-8 §7.3 trigger). (Q4) SSE handler 404 의 이중 layer (사전 검증 + spec-8 §3.2 의 stream-안 race 안전판). (Q5) verify_origin prefix 매칭 의도 미주 + 425 misuse 미주 + error_code single source StrEnum 위치 명시 + sendBeacon Content-Type 회피 미주.

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 spec 또는 plan 단계 진입 시 적용):
- spec-1 §4: `POST /api/v1/analyze` 표기 → `POST /api/v1/jobs` 로 변경
- spec-1 §7.bis: SSE schema 도구 = `json-schema-to-typescript` 채택 명시 (`pnpm gen:sse`)
- spec-1 §10: "Origin/Referer 검증" 구현 위치 = 본 spec §10.2 `verify_origin` dependency
- spec-3: `samples.description: TEXT NOT NULL` + `jobs.current_stage_started_at: DATETIME NULL` 컬럼 추가
- spec-8 §3.3 `_enter_stage`: UPDATE 에 `current_stage_started_at = CURRENT_TIMESTAMP` + RETURNING 추가
- spec-8 §4.3: cancel 404/409 닫힘 (본 spec §6.2)
- spec-8 §7.1 / §7.2: `restore_report_for_live(clean_report, entry.parties)` 시그니처 (parties 는 `PendingOptIn` 의 별개 필드, ReportResponse 안에 두지 않음)
- spec-8 §7.3 `opt_in` 핸들러: unknown job 사전 검증 + opt_in=false + unknown 도 404 + 410 detail 에 jobs.status/completed_at 노출
- spec-8 §7.5: failed/cancelled GET /result → 410 gone 통일 (본 spec §6.1)

**다음 우선순위 spec**: spec-14 (observability) — spec-1/7/8 의 의존 모두 닫힘, 단독 진입 가능. spec-9 (comparison-engine, *critical*) 는 spec-15 도메인 자료 도착 후 효율적. spec-12 (frontend-architecture) / spec-13 (ui-interactions) 는 spec-10 (현 완료) + spec-11 (완료) 의존 모두 닫혀 진입 가능.

## Spec-11 완료 요약 (2026-05-13)

`spec-11-design-system.md` 확정. 후속 spec (12 frontend-architecture, 13 ui-interactions) 진입 시 본 spec 의 §1 decision log + §11 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 8개**: (D-1) 단일 소스 via CSS variables — `globals.css` 의 `:root` 가 도메인 token (`--paper`, `--ink-*`, `--cta-*`, `--risk-*`) raw 색 보유, shadcn semantic (`--background`, `--primary`, `--destructive`, `--border`, `--ring`) 은 변수의 변수로 참조, Tailwind config 도 `hsl(var(...))` 함수 참조만 → drift 불가 / (D-2) Pretendard 단일 패밀리 + self-host woff2 subset (5 weight 400/500/600/700/800 × Korean+Latin Extended, `frontend/public/fonts/`, `@font-face` + `font-display: swap`) — 명조 페어링 / CDN 모두 폐기 / (D-3) Type scale 9 토큰 (display 800/-0.02em · h1 700/-0.015em · stat 700/tnum/-0.02em · h2 600 · h3 600 · label 600/wider/UPPER · body 400 · body-emph 600 · small 400 · caption 600/0.18em/UPPER) / (D-4) shadcn cli init + needed-only add, 컴포넌트는 `src/components/ui/*.tsx` 에 소스 ownership / (D-5) Primitive 12개 — Button/Badge/Card/Accordion/Input/Tabs/Dialog/Toast/Tooltip/Progress/Skeleton/ScrollArea / (D-6) cva variant API / (D-7) dark mode 미도입 / (D-8) Storybook 미도입.

**grill 1 라운드 보정**: (Q1) Pretendard CDN 의존 → self-host woff2 subset 으로 변경, §3.5 subset 생성 스크립트 신설, §10 향후 확장에서 제거. (Q2) §2 토큰 시스템 hex/HSL drift 위험 → 단일 소스 (CSS variables) 로 통합, Tailwind config 는 `hsl(var(...))` 만. §7.1 WCAG 실측 정정 — ink.500 = #475569 (slate-600) 로 한 단계 어둡게 (이전 #64748B 는 body 미달), risk-amber/green 14px body 단독 금지 정책.

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 plan 단계 진입 시 적용):
- spec-1 §3 S-3: 폰트 "Noto Sans KR" → "Pretendard 단일 (Noto Sans KR fallback 만 유지)" 명시 갱신

**산출물**: `spec-11-design-system.md` + 토큰 시안 mockup `.superpowers/brainstorm/.../tokens-preview-v2.html` (gitignore, 재현용).

**다음 우선순위 spec**: spec-10 (api-contract) — 백엔드 묶음 마감. 또는 spec-9 (comparison-engine, *critical*, spec-15 도메인 자료 도착 후). spec-12 (frontend-architecture) 는 spec-10 완료 후 진입.

## Spec-14 완료 요약 (2026-05-13)

`spec-14-observability.md` 확정. 후속 spec 진입 시 본 spec 의 §1 decision log + §13 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 3개**: (D-1) structlog 단일 + 필수 필드 7개 (timestamp/level/logger/event/job_id/stage/mode + 호출 site bind) / (D-2) `cost_events` 테이블 (spec-3 6번째 테이블 추가, 본 spec 가 트리거) + Upstage client wrapper fire-and-forget INSERT + 30일 retention + 목적은 *제품 추적* (시연/개발 며칠간 단위경제 누적) — 운영 임계 알람 미도입 / (D-3) React `/admin` SPA 라우트 + `X-Admin-Token` + `sessionStorage` + 5초 polling + 카드 3개 (running_jobs / total_cost_usd / cost_per_analysis_usd) + Upstage 비용 분포 donut chart + per_api_stats 표 (행별 inline CSS bar) + 시각 강조 룰 2개 (running_jobs ≥ 3 / recent_errors ≤ 5분).

**grill 6 라운드 보정**: (Q1) recent_errors 의 PII 노출 — helper `_record_job_error` 로 raw exception DB 미영속, `error_type` 만 영속, raw 는 `log.exception()` stdout 만. (Q2) 임계 WARN 의 race + 매호출 SUM 부담 → WARN 자체 폐기, admin 카드 가시화 single source. (Q3) `sse_force_disconnect_24h` misleading 라벨 → since_start 로 시작 후 카드 자체 폐기 (운영 알람, 추적 목적 아님). (Q4) `cache_hit_ratio_24h` source 부재 (jobs.cache_tier 컬럼 없음) → 카드 폐기 (spec-3 보정 trigger 회피). (Q5) per_api_stats avg latency 임계 amber 룰 magic number → 룰 폐기 (제품 추적 목적, 상대 비교만). (Q6) 24h 라벨이 추적 목적과 부정합 → 라벨 누적 통일 + 임계 룰 (a) 폐기 + SSE 카드 폐기 + 단위경제 KPI 카드 (cost_per_analysis_usd) 추가.

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 plan 단계 진입 시 적용):
- spec-1 §8 환경변수 표: `ADMIN_TOKEN` 1건 추가
- spec-3 §3: `cost_events` 6번째 테이블 + SQLModel + `idx_cost_events_created_api` / `idx_cost_events_created_stage` 인덱스 추가. ER 다이어그램에 cost_events 노드 추가 (FK 없음, 독립)
- spec-3 §5 retention 룰: `cost_events` 30일 cleanup 1건 추가
- spec-7 §3 cost log 위치 표: 호출 site 에 `stage` / `mode` / `job_id` 주입 시그니처로 갱신. `_extract_usage` / `_price` 함수 정의 위치 = spec-7
- spec-8 §X: TaskManager.size read-only 메서드 노출 추가. SSE force-disconnect 는 stdout log 만, admin endpoint 노출용 카운터 미도입
- spec-11 §사용처 표 (선택): risk-* / risk-bg-* 토큰의 admin 활용 1줄 추가

**산출물**: `spec-14-observability.md` + 운영자 대시보드 mockup `_mockup-spec-14-admin-dashboard.html` (donut chart SVG 직접 구현 + 행별 inline CSS bar, 시각 baseline).

**다음 우선순위 spec**: 본 spec 까지 spec-1/3/4/5/7/8/10/11/14/16 모두 완료. 남은 spec 9 (comparison-engine, *critical*) / 12 (frontend-architecture) / 13 (ui-interactions) 는 spec-15 (domain-knowledge, 다른 팀원) 도착 후 spec-9 → spec-12 → spec-13 순서. spec-15 미도착 상태에서는 plan 단계 진입 또는 spec-2/6 의 빈 자리 점검.

## Spec-12 완료 요약 (2026-05-13)

`spec-12-frontend-architecture.md` 확정. 후속 spec (13 ui-interactions) 진입 시 본 spec 의 §1 decision log + §10 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 5개**: (D-1) 분석 lifecycle = `useReducer` + `useSseSubscription` 커스텀 hook + `AnalyzeState` discriminated union 12 status. Tier 1 hit 은 AnalyzePage 의 `tier1_fake` 로 9-12초 fake 진행 (spec-4 D-3 의 fake 애니 구체화, timing/내용은 spec-13). reducer 순수 함수. SSE event 5종 → AnalyzeEvent 12종 매핑. `item_id` 없는 ProgressEvent 는 progress 배열 무시 + stage 진행률만 갱신. `isCatchUpPending` flag + 5초 timeout. `isMountedRef` guard + `useBlocker` 확장. XState · useMutation 미도입 / (D-2) server GET 3종만 TanStack Query (samples/reports/config), `staleTime: Infinity`. POST 3종은 reducer 내부 직접 fetch. Tier 1 hit 의 inline report 는 `queryClient.setQueryData` (fake stream reveal 소스 + ReportPage cache hit). 업로드 fileName 은 sessionStorage. `useConfig` 는 placeholderData + retry 2 + hardcoded fallback (30MB/100p/5 ext). 전역 store 미도입 / (D-3) React Router v6 + 페이지 4종. URL 전환은 컴포넌트 useEffect. Mode A (SampleCard, 헤더 로고) = push, Mode B (Upload→Analyze→Report) + 종결 화면 CTA = replace / (D-4) SSE = EventSource native + `receivedTerminal`/`manuallyClosed` 플래그로 정상 close 와 진짜 network error 구분. 타입 생성 = `openapi-typescript` + `json-schema-to-typescript` + `json-schema-to-zod` 의 `pnpm gen` + predev/prebuild 자동. gen 산출물 git 커밋 + CI drift. ProblemDetails = openapi-fetch middleware 단일 throw. 에러 메시지 = server `title` 우선 + client FALLBACK 9종 / (D-5) Feature folder + 공유 layer. Vite plugin = `@vitejs/plugin-react` 만. `@` alias = `src/`. dev proxy 미설정. env = `VITE_API_BASE` 1개. UploadModal 의 double-submit 방어 (isSubmitting + AbortController + cleanup). opt_in_declined 의 beforeunload + useBlocker + OptInModal 사전 경고. test/lint = spec-16 위임.

**grill 12 라운드 보정**: (Q1) Tier 1 inline report 처리 = (a) 채택했다가 spec-4 fake 애니 narrative 와 충돌 발견 → (Q2/Q3) B-spec-4 채택 = AnalyzePage 의 9-12초 fake + report.clauses 기반 reveal. setQueryData 가 round-trip 절약이 아니라 *fake stream reveal 소스* 로 재등장 / (Q4) double-submit 방어 = isSubmitting + AbortController + unmount cleanup 3중 / (Q5) SSE onerror = receivedTerminal + manuallyClosed 플래그로 server 정상 close 와 진짜 network error 구분 / (Q6) opt_in_declined 새로고침 = modal 사전 경고 + beforeunload + useBlocker 3중 / (Q7) unmount race = isMountedRef guard + useBlocker 확장 (opt_in_pending + isOptInSubmitting) / (Q8) opt-in modal 컨텍스트 = 파일명 + 분석 시각, sessionStorage 운반 / (Q9) catch-up 전 잘못된 stage = isCatchUpPending flag + 5초 timeout fallback / (Q10) useConfig 실패 = non-blocking + hardcoded fallback / (Q11) navigate 정책 명확화 = Mode A push / Mode B replace / 종결 CTA replace / (Q12) deps 추출 (`jobIdForSse` derived variable) + item_id null 처리 + restore_for_live 의존 §8 매트릭스 명시.

**선행 spec 보정 완료** (본 spec 가 trigger):
- spec-4 §10.2 위임 표: spec-13 행 분할 → spec-12 행 신설 (Tier 1 fake 의 *위치·흐름*) + spec-13 행 갱신 (*timing·reveal 내용* 만)

**다음 우선순위 spec**: spec-13 (ui-interactions) — spec-11 + spec-12 의존 모두 닫혀 진입 가능. 또는 spec-9 (comparison-engine, *critical*) — spec-15 도메인 자료 도착 후. spec-6 (domain-schema) 도 spec-15 도착 후 효율적.

## Spec-13 완료 요약 (2026-05-13)

`spec-13-ui-interactions.md` 확정. 후속 plan 단계 진입 시 본 spec 의 §1 decision log + §18 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 5개**: (D-1) 좌측 viewer = 텍스트 재구성 (`<p data-clause>` + `<mark severity>` 인라인). PDF.js 미도입. 표/도장 손실은 `ClauseMetadataBadges` 라벨로 보완. 페이지 네비 = clauses 의 unique page 만 jump (sparse 빈 페이지 통과 회피) / (D-2) 도메인 컴포넌트 5종 fine-grained 분리 — RiskCard / ComparisonGrid / DistributionBar / PrecedentBox / AnchoredClause. ReportLayout 추출 (3개 페이지 공유) / (D-3) 4단 비교 펼침 = Radix Accordion `type=single collapsible` + uni-directional sync (hover → 좌측 anchor data-active, open → 페이지 점프 + ClauseViewer `useLayoutEffect` container scroll). 정렬 = severity / clause_order, 토글 시 open + hover 모두 reset / (D-4) StageProgress = Vertical list (`<Task>` 패턴) + 9 stage 세로 + 현재 stage 만 expand + ItemDrilldown 인라인 (retrieving 의 prev done + current running). STAGE_LABEL_FALLBACK 9종 hardcoded. Tier 1 라벨 분기 ("이미 분석된 결과 확인 중") + cancel 비활성 / (D-4-ε) `useTierOneFakeStream` = 15초 사실적 분배 (parsing 22% / retrieving 35% / 등) + source = `clauses` 자연 순서 (page asc, id asc) + 매 tick 직전 idx done + 현재 idx running 두 번 dispatch + totalItems=0 early return / (D-5) LandingPage = Upload-first (hero 직하 큰 업로드 zone + 보조 SamplesSection). SamplesSection Skeleton 3개 (로딩 중).

**grill 9 라운드 보정**: (Q1) `scrollIntoView` → container scope `scrollTo` (sticky header 충돌 회피). (Q2) scroll 책임 ClauseViewer `useLayoutEffect` 로 이전 (race 회피). (Q3) fake stream item source = clauses 자연 순서 + prev done + current running 두 번 dispatch (ItemDrilldown "검색 완료" source) + itemsTotal = clauses.length. (Q4) 정렬 toggle 시 hoverId 도 강제 reset. (Q5) ComparisonGrid 의 severity-aware 분기 (green/default 안내, red/amber 만 변호사 CTA, 빈 panel 패턴). (Q6) shadcn Accordion 의 chev rotation override 제거 + OptInModal radio 제거 (단일 source = footer 버튼 2개) + OptionExplainer 신설. (Q7) ReportPage currentPage useState lazy initializer + PageNavBar 가 unique pages 만 prev/next jump. (Q8) useTierOneFakeStream 의 빈 clauses early return + SamplesSection Skeleton 3개. (Q9) ReportLayout 추출 (3개 페이지 공유) + ReportInlineWithOptIn 신규 정의 + spec-7/8 의 SSE ProgressEvent emission 규약 trigger (running + done 양쪽 emit).

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 plan 단계 진입 시 적용):
- spec-3 §3.2: `samples.risk_summary: TEXT NOT NULL` 컬럼 추가 (SampleCard 라벨)
- spec-3 §3.3 / spec-9 ReportResponse 본체: `clauses[].paragraphs[].marks[].severity: 'red'|'amber'|'green'` 명시 + `clauses[].metadata.has_table/has_stamp/has_handwriting` 추가
- spec-10 §7.x `SamplesListResponse.items[]`: `risk_summary: str` 추가
- spec-7 / spec-8 retrieving stage SSE ProgressEvent: 각 item 의 running 시작 + done 완료 두 단계 emit 명시 (ItemDrilldown "검색 완료" source)
- spec-12 §5.4 ReportPage inline 404/410: 본 spec §13.5 InlineReportError 시각 명시

**다음 우선순위 spec**: spec-13 완료. 남은 spec = spec-9 (comparison-engine, *critical*) + spec-6 (domain-schema) — 둘 다 spec-15 (domain-knowledge) 도착 후 효율적. spec-2 (deployment-infra) 는 spec-1 에 흡수됨. 모든 컴포넌트 spec 완료 — spec-15 도착 후 spec-9 → spec-6 순으로 마무리. 또는 plan 단계 진입.

## Spec-15 완료 요약 (2026-05-13)

`spec-15-domain-knowledge.md` 확정. 후속 spec (6 domain-schema, 9 comparison-engine) 진입 시 본 spec 의 §1 decision log + §14 의 "확정 사항" 을 전제로 깔고 진행. 데드라인은 본 spec 진행 중 5/13 → **5/15** 로 2일 연장됨.

**핵심 결정 5개**: (D-1) 자료별 혼합 4종 sub-pipeline — 표준 = Document Parse+IE 자동 + 사람 검수 / 판례 = OpenAPI 또는 웹사이트 수기 (둘 다 허용) / 통계 = 사람 수작업 / Sample = HTML + Playwright headless Chromium / (D-2) 10 dimension `wage_weekly_rest` / `annual_leave` / `probation` / `penalty_predetermined`★ / `dismissal`★ / `contract_period` / `non_compete`★ / `overtime_premium` / `social_insurance` / `severance_pay` — 4단 비교 카드 단위 = 사용자 조항 단위, dimension = metadata 태그 (다중 매핑) / (D-3) 미가용 셀 = row 부재 + 한국어 라벨 노출 (사실성 우선) / (D-4) 공식 출처만 (.go.kr / .or.kr 도메인 suffix) + 출처 메타 NOT NULL + 4단 패널 클릭 가능 / (D-5) Sample 3건 risk tier 3단 (정상/주의/위법) + 실제 분석 거친 reports row + narrative 보장 책임 = sample HTML 측 iterative (최대 3 iteration).

**grill 10 라운드 보정**: (Q1) prebaked_report 실체 = α 실제 분석 거친 report (β stub 기각). (Q2) narrative 보장 = sample HTML iterative 조정 (A) — algorithm 일반성 보호. (Q3) standard 자료 `dimension_keys` list 화 — Chroma 인덱싱 1 vector + metadata filter (case/stat 은 단수 그대로). (Q4) Sample PII = 현실적 가공 이름 + spec-5 마스킹 발동 그대로. (Q5) 법제처 OpenAPI 인증키 보유, plan B (웹사이트 수기) 도 명시 — host suffix 매칭. API key 는 환경변수 `LAWSEARCH_API_KEY`. (Q6) 표준조항 row 추정치 격하 + DoD row ≥ 18. (Q7) 4단 패널 카드 단위 = 사용자 조항, dimension = metadata 태그 명시 (spec-9 가 수용할 정책). (Q8) §3.6 두 단계 작업 ordering 신설 + §12 DoD 두 단계 분류. (Q9) 도메인 화이트리스트 확장 — `.go.kr` + `.or.kr` suffix (국민연금공단·건강보험공단 자연 포함). (Q10) PDF 변환 = Playwright headless Chromium 단일.

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 plan 단계 진입 시 적용):
- spec-1 line 529: "표준근로계약서 5종" → "3종 (정규직/기간제/단시간)"
- spec-1 §9 prebake 검증 룰 6개 추가 (§11.3) — `.go.kr`/`.or.kr` suffix + `dimension_keys` list 검증
- spec-1 §9 prebake 절차: sample reports 적재 단계 추가 (sample PDF 3건 실제 분석 → reports row 3개 영속)
- spec-1 §8 환경변수: `LAWSEARCH_API_KEY` 1건 추가 (작업 시점 사용, 런타임 무관)
- spec-3 `aggregated_stats.dimension_key` enum: §4 의 10 dimension 확정
- spec-3 reports / samples 테이블: sample reports row 의 id 가 `prebaked_report_id` 와 매칭
- spec-5 sample 마스킹: §10.5.1 가공 인적 정보가 spec-5 §4.2 prebake PII 룰 (P-1~P-5) 와 정합
- spec-6 (미생성): §11 의 필드 표가 Pydantic/SQLModel/Chroma 입력. standard 의 `dimension_keys: list`
- spec-9 (미생성): 빈 셀 처리 룰 (§5.2) + dimension risk weight + 카드 단위 룰 수용 (§4)
- spec-13 (미생성): 미가용 라벨 한국어 문구 톤 + 4단 비교 카드 시각 디자인

**작업 ordering (두 단계 분리, §3.6)**:
- 단계 (1) spec-9 무관: seed JSON 4종 (standard / case / stat / sample PDF 초안) — spec-9 와 병행 시작 가능
- 단계 (2) spec-9 완료 의존: prebake 가 sample PDF 실제 분석 → reports 적재 → §10.2 narrative table 과 대조 → 불일치 시 HTML 미세조정 → 재 prebake. 최대 3 iteration.

**다음 우선순위 spec**: 본 spec 까지 spec-1/3/4/5/7/8/10/11/12/13/14/15/16 완료. 남은 spec = spec-6 (domain-schema) + spec-9 (comparison-engine, *critical*). spec-6 → spec-9 또는 spec-9 → spec-6 순서. spec-15 단계 (1) 의 seed JSON 산출은 plan 단계에서 별도 task 로 진행 가능 (spec-6/9 와 병렬). 모든 spec 완료 시 plan 단계 진입.

## Spec-6 완료 요약 (2026-05-13)

`spec-6-domain-schema.md` 확정. 후속 spec (9 comparison-engine) 진입 시 본 spec 의 §1 decision log + §9 의 "확정 사항" 을 전제로 깔고 진행.

**핵심 결정 10개**: (D-1) 자료별 SQLModel 3종 단일 클래스 (Pydantic 측 = ORM 측 = seed 검증), Chroma 는 별개 dict / (D-2) standard 의 `dimension_keys: list` 영속은 SQLite JSON 컬럼 / (D-3) Chroma collection 자료별 분리 3개 (`standards` / `precedents` / `stats`) + standards 는 row 복제 (1 vector × N dimension metadata) / (D-4) string id 그대로 PK + Python `Literal` + `DIMENSION_META` 상수 / (D-5) 자료 3종 Full rebuild + sample reports skip-if-exists / (D-6) standards 후처리 = 카드 dimension filter + base_id 단위 dedup, base_id 는 metadata read / (D-7) stats = year DESC + industry display, precedents = vector top-1 + court/decided_at display, contract_type / industry / court 모두 filter 미적용 / (D-8) embedding 모델 일관성 룰 본 spec 가 명시 (모델 선택 spec-7 위임) / (D-9) prebake 실행 모델 = backend 가 가동 중이 아닌 환경 전제 (로컬 또는 서버 backend 정지 후 산출물 영속 디스크 복사) / (D-10) cross-row id 중복 검사 = Pydantic 직후 자료별 id set → 중복 시 abort.

**grill 8 라운드 보정**: (Q1) standards row 복제 후 dedup = first-seen 금지 → 카드 dimension filter 후 base_id 단위 dedup (§5.5 신설). (Q2) prebake cross-store 갭 회피 = backend 미가동 환경 전제 + 로컬 산출 → 서버 영속 디스크 복사 (§7.0 신설, spec-1 §7 보정 trigger). (Q3) Pydantic v2 `const=True` 폐기 → `Literal[...]` 패턴 (§3.3/§3.4/§3.5 코드 갱신, 미주 1). (Q4) contract_type 매칭 정책 = (i) 종류 무관 + 헤더 라벨 display, IE/Solar 추정 stage 없음 (§5.5 명시, §9 확정 사항). (Q5) stats year + industry = 최신 year DESC + industry display 라벨 (§5.6 신설). precedents = vector top-1 + court/decided_at display (§5.7 신설). (Q6) cross-row id 중복 = Pydantic 직후 abort (§7.1 + 미주 8). (Q7) embedding 모델 일관성 = 본 spec 가 일관성 룰 박고 모델 선택은 spec-7 (§5.8 신설, spec-7 보정 trigger). (Q8) base_id 운반자 = Chroma metadata 의 base_id 키 (split 룰 폐기, 헬퍼 모듈 불필요, §5.2/§5.5 정리).

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 plan 단계 진입 시 적용):
- spec-1 §7 deployment: prebake 산출물 (SQLite db + Chroma 디렉토리) 의 서버 영속 디스크 mount 경로 명시 (예: `/data/contract.db`, `/data/chroma/`) + 운영자 복사 절차
- spec-1 §7 backend startup: store 부재 시 fail-fast (healthcheck 502 또는 process exit)
- spec-1 §9 prebake 절차: 본 spec §7 의 4 단계 흐름 인용 + WARN/ERROR 시 운영자 확인 룰
- spec-3 §1: "5 테이블" → "9 테이블" (cost_events + 본 spec 3종 반영)
- spec-3 §2 ER 다이어그램: `standard_clauses` / `precedents` / `stats` 3 노드 추가 (FK 없음, 독립)
- spec-3 §3 / §4 / §6: 본 spec §3 / §4 인용 + 인덱스 (`idx_precedents_dim` / `idx_stats_dim` / `idx_stats_dim_year`) 추가, retention 룰 없음 명시
- spec-7 §3.x: Upstage Embedding 모델 선택 (단일 모델 vs query/passage 분리 모델). 본 spec §5.8 의 일관성 룰의 *입력*
- spec-9 (미생성): 본 spec 의 후처리 룰 (§5.5/§5.6/§5.7) 수용 + DIMENSION_META 의 risk_critical 활용 weight 정책 + 본 spec §5.8 의 일관성 룰 수용 (query 측 endpoint)

**다음 우선순위 spec**: 본 spec 까지 spec-1/3/4/5/6/7/8/10/11/12/13/14/15/16 완료. 남은 spec = **spec-9 (comparison-engine, *critical*)** 하나. spec-3/6/8/15 의존 모두 닫혀 진입 가능. spec-9 완료 시 모든 spec 마무리 → plan 단계 진입.

## Spec-9 완료 요약 (2026-05-13)

`spec-9-comparison-engine.md` 확정. 후속 plan 단계 진입 시 본 spec 의 §1 decision log + §11 의 "확정 사항" 을 전제로 깔고 진행. 본 spec 까지 모든 14 spec 마무리 → 다음 단계는 plan.

**핵심 결정 5개**: (D-1) 카드 입도 = *dimension 매핑된 조항만* (사실 기술 조항 미포함, spec-15 §4 미주 정정 trigger) + 매핑 알고리즘 = Solar batch chat 1회 (`classifying` stage 의미 재정의 = 조항별 dimension 매핑) + prompt 안전 룰 7 (risk-critical bias) / (D-2) Hybrid Retrieval = BM25 + Dense → RRF (Reranker 미도입). BM25 = `rank_bm25` Python lib in-memory, lifespan startup 빌드. RRF k=60 + `RRF_MIN_SCORE` 임계 (false hit 차단). spec-6 §5.5/§5.6/§5.7 후처리 룰 + `_select_priority_dimensions` (risk-critical 우선) / (D-3) Solar 비교 = per-card 1 chat + 통합 출력 (`comparable + severity + summary + commentary + comparisons + highlights`). prompt contract 10 안전 룰 + temperature=0 + JSON mode (정확 문구는 plan tuning) / (D-4) risk_level 가중합 (red×3 + amber×1, 0=low/1-3=medium/4+=high) + **위반 카드만 시각 노출 (옵션 Q)** — green 카드는 RiskSummary.green_count 로만 표현 + summary 라인 ("총 N 조항 검토 / 위반 X / 부합 Y"). **carded N=0 → 분석 fail** (`NoClausesError`, RFC 7807 응답) / (D-5) ReportResponse 8 Pydantic 클래스 (Mark / Paragraph / ClauseMetadata / 3 ComparisonCell subclass / Comparisons / ClauseCard / RiskSummary / ReportResponse). `analyze_to_clean_report` 산출 = `AnalysisResult { report, parties }` (parties = placeholder ↔ IE 실제값 매핑, spec-8 PendingOptIn.parties source). placeholder 흐름 = 6 필드 walker (`restore_for_live`). metadata.has_table/has_stamp/has_handwriting = Document Parse 신호 의존 (미지원 시 false default).

**grill 7 라운드 보정**: (Q1) 다중 dimension 카드의 risk silent miss = `_select_priority_dimensions` 후처리 (risk-critical 우선) — §4.5 helper + §7.6 갱신. (Q2) dim_classify miss cascade = prompt 안전 룰 7 추가 (risk-critical bias, 위약/해고/경업 키워드 우선 매핑). (Q3) carded N=0 silent miss = `NoClausesError` raise + RFC 7807 분기 + 위반 카드만 노출 옵션 Q + summary 라인 (spec-13 신규 component) + spec-15 §10.2 sample 1 narrative 갱신 trigger. (Q4) parties dict source hole = `AnalysisResult { report, parties }` 산출 contract + spec-5 `pre_mask_for_external` 시그니처 mapping 반환 trigger + spec-8 §2.2/§6.1/§7.1 호출 site 갱신 trigger. (Q5) `_expand_standards_bm25` ID 공간 mismatch = prebake dict (`Bm25Indexes.standards_base_to_chroma`) 기반 base_id → chroma_id N개 확장. Dense top-K 무관. 점수 인플레이션은 `_post_standards` 의 first-seen base_id dedup 으로 cleanup. (Q6) Solar 환각 dimension key = `ClassifyOutputClause.dimension_keys_raw: list[str]` + `normalized()` 패턴 silent drop + WARN log. spec-7 `UpstageSchemaMismatch` 매핑 미적용. (Q7) Solar commentary 외부 자료 환각 인용 = prompt 안전 룰 의존 (후처리 strip 미도입). 실측 + 미주 (15) 로 risk 인정.

**선행 spec 보정 필요** (본 spec 가 trigger, 후속 plan 단계 진입 시 적용 — INDEX P3 사이클 9-15 로 추가):
- spec-1 §4.1 / §5 / §6 / §11 — Hybrid Retrieval 알고리즘 정정 + 환경변수 + Reranker 제거 + 향후 확장 (P3 사이클 9)
- spec-5 §4.2 / §5.4 — restore_for_live 6 필드 + `pre_mask_for_external` mapping 반환 시그니처 (P3 사이클 10)
- spec-7 §2.6 / §5.1 — cost log stage 라벨 (compare/classify 단일) + error_code 표 (analysis_no_clauses) (P3 사이클 11)
- spec-8 §2.1 / §2.2 / §6.1 / §7.1 / stage enum / NoClausesError catch — analyze_to_clean_report 반환 (AnalysisResult) + PendingOptIn.parties source + classifying 의미 재정의 (P3 사이클 12)
- spec-10 §6 / §7.x — error_code 매핑 + ReportResponse 8 Pydantic 클래스 내용 (P3 사이클 13)
- spec-13 §13.x — clauses[] red/amber 만 + summary 라인 component + InlineReportError 확장 + ComparisonGrid severity-aware (P3 사이클 14)
- spec-15 §4 / §10.2 — 카드 입도 미주 정정 + sample 1 narrative 갱신 (P3 사이클 15)

**산출물**: `spec-9-comparison-engine.md`.

**다음 우선순위 spec**: 본 spec 까지 spec-1/3/4/5/6/7/8/9/10/11/12/13/14/15/16 모두 완료. spec-2 는 spec-1 흡수. **모든 spec 마무리** → 다음 단계 = (1) P3 사이클 7-15 동기화 적용 (선행 spec trigger 닫기) 또는 (2) plan 단계 진입 (`superpowers:writing-plans`).

## 산출물 / 참고 자료

- 기획서 원본: `docs/contract-magnifier-proposal.pdf`
- 회의 노트 (5/11 브레인스토밍 + 5/12 회의 결과): `docs/superpowers/meeting-prep/2026-05-11-brainstorming-notes.md`
- 데모 UI 시안: `demo/index.html` (단일 HTML, Tailwind, Trust & Authority 스타일, 4단 비교 인터랙션 시안)
- spec-1 pre-brainstorm draft (참고만): `docs/superpowers/specs/_pre-brainstorm-draft-system-and-deployment.md`
- architect 1차 리뷰 결과: 본 INDEX 의 "워크플로우" 섹션 + meeting-prep 노트에 반영됨

## 세션 시작 템플릿

새 세션에서 spec N 진행 시:

```
@docs/superpowers/specs/INDEX.md 읽고, spec-N (이름) brainstorming 진행. 
의존 spec 은 이미 완성된 파일 참고. CLAUDE.md 와 INDEX 의 "이미 정해진 사항" 
"자동 결정 사항" 을 전제로 깔고, "의미 있는 결정" 만 한 번에 1개씩 옵션 비교.
```

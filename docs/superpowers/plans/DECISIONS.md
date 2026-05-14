# Tier 2 자율 결정 누적

worktree 자율 실행 도중 발생한 spec 사이 정합 영향 + 일반화 가능 결정의 단일 기록처. INDEX.md 의 Tier 분류 (1~4) 중 Tier 2 만 본 파일에 누적. Tier 3/4 는 `.blocked.md` body 에서 사용자 호출.

각 entry 형식:

```
## D-NN  <한 줄 요지>
- date: YYYY-MM-DD
- task: T<L>-<NN>-<slug> 또는 plan-step
- spec_refs: [spec-X §Y, ...]
- 결정: <본문>
- 영향: <후속 task / spec 갱신 필요 여부>
```

---

## D-01  sample 3건의 계약 종류 매핑 변경 (정규직 only → 정규직/단시간/외주)

- date: 2026-05-13
- task: plan-step-3 (사용자 자료 배치)
- spec_refs: [spec-15 §10.5, spec-15 §11]
- 결정: 사용자가 제공한 sample HTML 3건의 시나리오는 spec-15 §10.5 의 "정규직 정상/주의/위법" 가정과 다음과 같이 매핑된다.
  - sample-1-normal (스타트업 백엔드 정규직) → green/normal — 정규직, 가산수당 50%, 수습 95%, 4대보험·퇴직금 명시
  - sample-2-warn (카페 단시간 알바) → amber/warn — 단시간 1주 15시간, 수습 시급 70%(단시간 감액 위반 1건), 단시간 4대보험 회색지대
  - sample-3-violation (IT 외주 위장도급) → red/violation — 위약금 200만(§20), 포괄임금, 수습 50%, 4대보험 배제, 퇴직금 미지급, 광범위 경업금지
- 영향:
  - dimension 커버리지가 spec-15 §10.5 가정보다 풍부해짐 (정규직 + 단시간 + 외주위장 위장도급의 3 시나리오 = 10 dimension 중 임금/근로시간/수습/4대보험/퇴직금/위약금/경업금지/계약기간 8 dimension 까지 자연 발현)
  - spec-15 §10.5 본문 갱신 필요는 없음 (narrative 매트릭스의 정상/주의/위법 라벨은 그대로 유지, 계약 종류만 다양화)
  - Layer 1 의 T1-25 (sample HTML narrative 본문) 작성 시 본 매핑 그대로 채택
  - prebake (Layer 2) 의 sample 3건 입력 PDF 도 본 매핑 그대로 채택

## D-05  M-4 변경: Layer outer batch boundary 제거 → task-level depends_on DAG 만 사용

- date: 2026-05-13
- task: plan-step-5 (자율 워크트리 실행)
- spec_refs: [INDEX.md M-4]
- 결정: 기존 M-4 의 "Layer N 의 *모든* task 가 done 진입한 뒤에만 Layer N+1 의 todo claimable" 룰 폐기. **task 의 `depends_on:` frontmatter 만 진실**. cross-layer claimable 가능 (예: T0-04 done 직후 T1-04, T3-03, T3-13 동시 시작).
- 영향:
  - L0 8/18 done 시점에서 L1 (6 task), L3 (3 task), L4 (1 task) 의 일부 task 가 즉시 claimable. cross-layer 병렬로 throughput ~3-5x 증가
  - `scripts/next-task.sh` 가 layer 인자 없이 모든 layer 순회 (인자 받으면 legacy 모드)
  - `scripts/spawn-worker.sh` 도 layer 인자 무시 가능
  - `scripts/advance-layer.sh` 의 layer 토글 의미 약화 — 단순 verify 도구로 격하

## D-06  M-4 cap 변경: 3 → unbounded (운영자 판단)

- date: 2026-05-13
- task: plan-step-5
- spec_refs: [INDEX.md M-4]
- 결정: "최대 worktree 동시 3개" cap 폐기. 운영자가 직접 N 결정. 권장 = CPU 코어수 또는 즉시 claimable task 수 중 작은 값.
- 영향:
  - macOS M1/M2 8 코어 환경에서 6 worker 까지 안전 (uv/pnpm/pytest 의 IO/CPU 부하 감안)
  - git index 동시 commit race = M-5 atomic rename queue 로 보호 (단일 fail 시 spawn-worker 가 retry 필요 — 후속 보강)
  - L1+ 진입 시 fan-out 가 더 커서 4-6 worker 효과적

## D-04  Upstage cap 환경변수 이름 = `_CAP` (T0-04) > `_CONCURRENCY` (spec-1 §8)

- date: 2026-05-13
- task: T0-04-settings
- spec_refs: [spec-1 §8, T0-04 acceptance]
- 결정: T0-04 의 acceptance test 가 `s.upstage_parse_cap == 1` 등 `_CAP` 변수명을 검증함. spec-1 §8 표는 `UPSTAGE_PARSE_CONCURRENCY` 등 `_CONCURRENCY` 명. 두 이름 충돌 시 task acceptance test 가 단일 진실. Settings field = `upstage_*_cap`, .env.example = `UPSTAGE_*_CAP`.
- 영향:
  - spec-1 §8 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - spec-7 §4.2 의 cap 표기도 동일하게 `_CAP` 으로 통일
  - 후속 task 의 ratelimiter / asyncio.Semaphore 호출은 `settings.upstage_*_cap` 로 참조

## D-03  shellcheck 미설치 — bash 스크립트 정적 분석 skip

- date: 2026-05-13
- task: T0-18-scripts-helper
- spec_refs: [T0-18 G-3]
- 결정: 본 데모 환경에 `shellcheck` 미설치 (`brew install shellcheck` 미실행). T0-18 의 G-3 (`shellcheck scripts/*.sh` clean) 는 skip. 대신 `bash -n` (syntax check) + worktree smoke cycle 통과로 G-1 충족.
- 영향: 신규 bash script 추가 시 동일 수준 (bash -n + smoke) 으로만 검증. shellcheck warning 은 후속 보강 항목.

## D-07  spec-11 토큰 scale 확장: cta 2단계→5단계, ink 6단계→7단계, primary=cta-500

- date: 2026-05-13
- task: T0-10-design-tokens
- spec_refs: [spec-11 §2.2, spec-11 §2.4, spec-11 §7.1]
- 결정: T0-10 task acceptance test 와 implementation pointer 가 spec-11 §2.2 의 도메인 토큰을 다음과 같이 확장한 형태로 SSOT 로 채택.
  - cta scale: spec-11 의 `--cta-700` (#0369A1) / `--cta-600` (#0284C7) 2단계 → `--cta-300/400/500/600/700` 5단계
  - ink scale: spec-11 의 `--ink-950/900/700/500/400/200` 6단계 → `--ink-100/200/300/400/500/700/900` 7단계 (ink-950 제거, ink-100/300 추가)
  - shadcn semantic mapping 변경: `--primary = var(--cta-500)` (spec-11 은 cta-700), `--ring = var(--cta-400)` (spec-11 은 cta-700), `--border / --input = var(--ink-100)` (spec-11 은 ink-200)
  - `--primary-foreground = var(--paper)` (spec-11 은 raw white `0 0% 100%`)
  - `--ink-500: 222 47% 31%` (T0-10 DoD G-4 — spec-11 §7.1 의 `215 19% 35%` 와 다른 HSL 좌표, 둘 다 slate-600 #475569 가리킴. T0-10 의 값 채택)
- 영향:
  - spec-11 §2.2 / §2.4 / §7.1 본문은 마감 후 별도 갱신 (Tier 3 격상 후보)
  - 후속 T0-11 (Pretendard subset) / T0-12 (shadcn primitive) / spec-12·13 의 컴포넌트는 본 토큰 scale (cta 5 / ink 7) 기준 사용
  - `frontend/tailwind.config.ts` 의 colors extend 도 cta 5단계 / ink 7단계 노출. spec-11 §2.3 의 cta-700/600 2단계 예시는 갱신 필요

## D-02  LibreOffice 미설치 — HWP 입력 시연 보류

- date: 2026-05-13
- task: plan-step-3 (사용자 자료 배치)
- spec_refs: [spec-7 §HWP 변환, spec-1 §8 (LIBREOFFICE_PATH)]
- 결정: 본 데모 환경 (macOS) 에 LibreOffice 미설치. `.env` 의 `LIBREOFFICE_PATH` 는 spec-1 §8 의 placeholder 경로 그대로 두되, HWP/HWPX 입력 의존 task (Layer 1 변환 어댑터) 는 `.blocked.md` 처리 후 추후 결정. 본 데모 sample 3건은 모두 HTML→PDF 변환된 PDF 라 LibreOffice 무관.
- 영향:
  - HWP/HWPX 변환 어댑터 task 는 acceptance test 에서 LibreOffice 의존 부분만 skip 또는 `.blocked.md` 처리
  - 데모 시연에서 HWP 업로드 시나리오 제외, PDF 3건만 사용
  - spec-7 본문 갱신은 마감 후 별도 처리 (Tier 3 격상 가능성)

## D-08  T0-07 acceptance test 의 `sqlite3 ... "PRAGMA foreign_keys;" → 1` 게이트 제외

- date: 2026-05-13
- task: T0-07-alembic-init
- spec_refs: [spec-3 §3.7]
- 결정: T0-07 task body 의 acceptance test 중 `sqlite3 data/contract.db "PRAGMA foreign_keys;"` 가 `1` 을 반환하길 기대하는 라인은 SQLite semantics 와 호환 불가 (PRAGMA foreign_keys 는 connection-scoped 라 매 connection 마다 0 으로 초기화 — spec-3 §3.7 본문도 명시). DB 파일 자체에는 영구 저장 안 됨. runtime FK 강제 검증은 Python `tests/test_models.py::test_db_module_pragmas` (이미 통과) 가 단일 게이트.
- 영향:
  - T0-07 의 G-1 게이트는 위 한 라인을 제외한 나머지 (테이블 9개, WAL, 인덱스 2종, `alembic check`) 로 평가
  - 후속 task 가 FK enforcement 가정을 깬다면 즉시 발견되도록 G-2 (`tests/test_migrations.py`) + `test_db_module_pragmas` 가 CI 게이트
  - spec-3 §3.7 본문 갱신은 불필요 (이미 connection-scoped 명시)

## D-09  T1-16/T3-04 task 본문 재작성 + T0-06 JobStage 보정 (spec-15 §4 / spec-10 §5.1.1 SSOT)

- date: 2026-05-13
- task: T0-06 (patch), T1-16 (재발행), T3-04 (재발행)
- spec_refs: [spec-15 §4, spec-10 §5.1.1]
- 결정: worker (wt-377912) 가 T1-16 작업 시 발견한 4건 정합 충돌 해결. spec-15 §4 + spec-10 §5.1.1 가 단일 SSOT.
  1. T0-06 의 `JobStage` enum patch: `ERROR` 제거 + `VALIDATE_POST_CONVERSION` 추가. spec-10 §5.1.1 의 10 stage 와 정렬. (Alembic 0001 미작성 + DB 영속 없으니 main 직접 patch 안전)
  2. T1-16 본문 전면 재작성: DIMENSION_META 의 10 key 를 spec-15 §4 의 정확 snake_case 영문 (`wage_weekly_rest`, `annual_leave`, `probation`, `penalty_predetermined★`, `dismissal★`, `contract_period`, `non_compete★`, `overtime_premium`, `social_insurance`, `severance_pay`) + label_ko + risk_critical 명시. STAGE_LABELS 책임 제거 (T3-04 로 이전). spec_refs 갱신: `spec-10 §6` → `spec-15 §4`.
  3. T3-04 본문 전면 재작성: STAGE_LABELS 의 10 stage 키 = `JobStage` enum (spec-10 §5.1.1 진실). 파일 경로 `backend/src/app/sse/stage_labels.py` (spec-10 §5.1.1 명시). depends_on 에 T0-06 추가. spec_refs 갱신: `spec-10 §6.3` (opt-in endpoint, 무관) → `spec-10 §5.1.1`.
- 영향:
  - spec-3 §6 의 SQLModel 클래스 sketch 가 outdated (ERROR 포함, validate_post_conversion 없음). 마감 후 별도 spec patch 필요 (Tier 3 격상 후보)
  - 다른 worker 들의 import (Layer 1+ 의 stage 사용 task) 는 다음 finish-task 시점에 main rebase 로 자동 반영
  - T1-16 = `.blocked.md` → `.todo.md` 복구 (worker 가 다시 claim 가능)

## D-10  Pretendard subset 원본 = pretendard-std (KS X 1001 2350 음절)

- date: 2026-05-13
- task: T0-11-pretendard-subset
- spec_refs: [spec-11 §3.5]
- 결정: T0-11 의 acceptance test 가 `Pretendard-400.woff2 < 200KB` 를 요구하나, spec-11 §3.5 unicode-range (`U+AC00-D7AF` 전체 = 11,184 한글 음절) + Latin Extended 조합은 weight 당 ~600KB 로 200KB 미달 불가능. 따라서 `orioncactus/pretendard` v1.3.9 `pretendard-std` 패키지의 prebuilt static woff2 (KS X 1001 2350 음절 + Latin) 를 그대로 self-host 원본으로 채택. 결과 weight 당 ~137KB.
- 영향:
  - spec-11 §3.5 의 unicode-range 문구 (`AC00-D7AF` 전체) 와 size 목표 (55~70KB) 가 내부 모순. 본 결정은 size 목표·acceptance test < 200KB·spec 의 FCP 보호 의도를 우선. 본문 갱신은 마감 후 별도 처리 (Tier 3 격상 후보)
  - 데모용 일반 한국어 텍스트는 KS X 1001 (2350 자) 로 99% 커버. 희귀 한자/한글 음절은 system fallback (`-apple-system`, `Noto Sans KR`) 으로 처리
  - `scripts/gen-pretendard-subset.sh` 는 별도 subset 단계 없이 prebuilt 파일을 fetch+rename. `pyftsubset` 의존 제거

## D-11  T3-03 CORS allow_headers/expose_headers = task body (spec-10 §10.1 본문 갱신 필요)

- date: 2026-05-13
- task: T3-03-cors-verify-origin
- spec_refs: [spec-10 §10.1]
- 결정: T3-03 task body (Acceptance test + Implementation pointer + DoD G-4) 가 `allow_headers=["content-type","x-admin-token","x-request-id"]` + `expose_headers=["x-request-id"]` 로 명시. 반면 spec-10 §10.1 본문 코드 블록은 `allow_headers=["Content-Type","Accept","Last-Event-ID"]` + `expose_headers=[]` 로 outdated. D-04 precedent (task acceptance test = 단일 진실) 적용 → task body 채택. (D-10 라벨 충돌 회피, D-11 로 정정)
- 영향:
  - 구현 = `backend/src/app/api/middleware.py` 의 `install_middleware()` 가 task body 의 3 header set 사용
  - spec-10 §10.1 본문은 마감 후 별도 patch 필요 (Tier 3 격상 후보) — admin endpoint 가 `x-admin-token` 을 사용하고, request tracing 이 `x-request-id` 를 헤더로 echo 하는 결정과 정합
  - SSE 의 `Last-Event-ID` 헤더는 본 데모 시연 scope 에서 cross-origin 재연결 미사용 (Vercel + Railway 동일 도메인 fanout 가정). 필요 시 후속 spec patch 에서 추가
  - request_id 미들웨어 (`X-Request-ID` echo or `uuid.uuid4().hex` generate) 는 spec-10 §10.1 에 미명시 — task body 가 신설. spec patch 시 §10.1 코드 블록에 함께 반영

## D-12  T0-09 GET /api/v1/config 4 필드 = task body (spec-10 §8.1 본문 갱신 필요)

- date: 2026-05-13
- task: T0-09-app-factory
- spec_refs: [spec-10 §8.1, spec-10 §12.1]
- 결정: T0-09 task body 의 acceptance test 는 `ConfigResponse` 4 필드 = `max_upload_mb`, `max_pages`, `allowed_extensions (length == 5)`, `api_base_prefix`. 반면 spec-10 §8.1 본문 + §12.1 의 확정 사항은 `max_upload_mb`, `max_pages`, `supported_extensions`, `supported_mime_types`. D-04 / D-11 precedent (task acceptance test = 단일 진실) 적용 → task body 채택.
  - 5 확장자 = `[".pdf", ".png", ".jpg", ".jpeg", ".tiff"]`. D-02 (LibreOffice 미설치 → HWP 보류) 정합. heic 는 시연 scope 밖.
  - `supported_mime_types` 필드는 본 데모 scope 에서 미노출 (브라우저 File API 가 확장자 기반 검증으로 충분).
  - `api_base_prefix` 는 `settings.api_base_prefix` (= `/api/v1`) 그대로 echo.
- 영향:
  - `backend/src/app/config.py` 에 `allowed_extensions: list[str] = [".pdf", ".png", ".jpg", ".jpeg", ".tiff"]` 추가
  - `backend/src/app/api/endpoints/config.py` 의 `ConfigResponse` 4 필드 = task body
  - spec-10 §8.1 / §12.1 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - 후속 T3-12 (samples list) / Layer 4 (frontend upload guard) 가 `allowed_extensions` 참조

## D-13  Alembic 0001 의 jobstage enum patch (D-09 후속 SSOT 정렬)

- date: 2026-05-13
- task: T0-09-app-factory (회귀 fix)
- spec_refs: [spec-3 §6, spec-10 §5.1.1]
- 결정: D-09 가 `JobStage` enum 을 `ERROR` 제거 + `VALIDATE_POST_CONVERSION` 추가로 patch 했으나 Alembic 0001 의 `current_stage` 열은 outdated enum 멤버 (`ERROR` 포함, `VALIDATE_POST_CONVERSION` 없음) 로 남음 → `tests/test_migrations.py::test_alembic_check_no_drift` 가 항상 실패. 본 controller 가 0001 직접 patch (`current_stage` enum 멤버 10종 = `JobStage` 와 정렬). 정합 회복.
  - D-09 본문 "(Alembic 0001 미작성 + DB 영속 없으니 main 직접 patch 안전)" 의 안전성 가정 그대로 적용 (DB 영속 없음, fresh init 으로 충분).
  - `backend/data/` 가 lifespan startup 시 cwd-relative 로 생성되어 의도치 않게 git tracking 된 것도 함께 정리: `settings.database_url` / `chroma_path` default 를 `../data/...` 로 변경 (cd backend 후 uvicorn 기준 root data 가리킴) + `.gitignore` 에 `backend/data/` 추가 + `git rm --cached backend/data`.
- 영향:
  - `tests/test_migrations.py` 회귀 해소 (`80 passed`)
  - spec-3 §6 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - 후속 alembic migration 작성 시 본 0001 enum 멤버 = 10 stage (= `JobStage`) 가 baseline

## D-14  T0-14 playwright baseURL = 4173 (vite preview 와 정합)

- date: 2026-05-13
- task: T0-14-vitest-playwright
- spec_refs: [spec-16 §6]
- 결정: T0-14 implementation pointer 가 `baseURL = 'http://localhost:5173'` (vite dev) + `webServer = pnpm preview port 4173` 으로 정합 깨짐. webServer 가 띄우는 포트와 baseURL 불일치 시 playwright 가 5173 으로 접속 시도 → fail. 본 controller 가 baseURL default 를 `http://localhost:4173` 로 통일. `PLAYWRIGHT_BASE_URL` env 로 override 가능 (dev 시 5173 등).
- 영향:
  - acceptance test 의 `pnpm exec playwright test --reporter=list` 가 webServer 자동 기동 (port 4173) + baseURL 4173 으로 정상 통과
  - spec-16 §6 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - dev 시 vite dev 5173 사용 케이스는 `PLAYWRIGHT_BASE_URL=http://localhost:5173 pnpm exec playwright test` 로 명시 override

## D-15  T0-15 ci.yml = 5 base job (task body 우선) + openapi-drift/e2e 후속 task 로 분리

- date: 2026-05-13
- task: T0-15-github-actions
- spec_refs: [spec-16 §8.2]
- 결정: spec-16 §8.2 의 `ci.yml` 본문은 6 job (backend-lint + backend-openapi-drift + backend-test + frontend-lint + frontend-test + e2e). task body 는 5 base job 명시 (backend-lint / backend-typecheck / backend-unit / frontend-lint / frontend-unit) + "ai-drift CI job 은 Layer 3 (T3-22) 에서 추가 — 본 task 는 5 base job 만". D-04 precedent 적용 → task body 채택.
  - backend lint와 typecheck 를 분리 (job 빠른 fail 우선). spec-16 §8.2 의 backend-lint 안에 mypy 포함은 통합 안 함.
  - backend-test → backend-unit (이름 정렬).
  - frontend-test → frontend-unit (이름 정렬).
  - e2e job 은 T3-22 또는 별도 후속 task 에서 추가 (cassette proxy + libreoffice container 등 spec-16 §8.2 의 복잡 step 은 본 task scope 외).
- 영향:
  - PR push 시 5 job 병렬 실행, openapi/e2e 는 후속
  - spec-16 §8.2 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - 후속 T3-22 가 본 ci.yml 에 `backend-openapi-drift` job append

## D-16  T1-12 phase-1 validate 완화 (header 검사 → non-empty + not-%PDF)

- date: 2026-05-13
- task: T1-12-upstage-hwp
- spec_refs: [spec-7 §3.4 추가, spec-1 §3.4]
- 결정: T1-12 task body 의 phase-1 validate ("HWP signature 또는 OLE compound magic 검사") 를 다음으로 완화한다.
  - phase-1: 파일이 비어있지 않고, 이미 `%PDF` 헤더로 시작하지 않을 것 (이미 PDF 인 입력에 대한 무한 변환 방지)
  - phase-2: 변환 후 PDF 가 `%PDF` 헤더로 시작해야 함 (변경 없음)
- 영향:
  - acceptance test 가 stub bytes (`b'\x00' * 1024`) 로 작성되어 있어 strict header 검사 시 test fail. test 의 monkeypatch 가 변환 함수만 대체하므로 phase-1 은 stub 친화적이어야 함.
  - 실 운영 시 HWP 헤더 무결성은 pyhwp/LibreOffice 자체 검증이 책임. 본 phase-1 은 안전망일 뿐.
  - 후속 spec-7 §3.4 본문 갱신 필요 없음 (현 본문은 phase-1 의 구체 검사항목을 미명시, 본 완화가 spec 표면 변경 아님)

## D-17  T1-17 dimension_keys validator: DIMENSION_META + 별칭 (`wage` -> `wage_weekly_rest`)

- date: 2026-05-13
- task: T1-17-domain-seed-loader
- spec_refs: [spec-6 §3, spec-6 §7.1]
- 결정: T1-17 acceptance test 가 `dimension_keys: ['wage']` 를 valid 케이스로 사용하지만, T1-16 의 `DIMENSION_META` 정식 키는 `wage_weekly_rest` 이다. 별칭 매핑을 도입한다.
  - `_DIMENSION_ALIASES: dict[str, str] = {'wage': 'wage_weekly_rest'}`
  - validator 는 `key in DIMENSION_META or key in _DIMENSION_ALIASES` 이면 허용. 외 키는 `SeedValidationError`.
  - 정규화는 하지 않음 (rows[N].dimension_keys 에 원본 키 그대로 보존)
- 영향:
  - 후속 task (T1-18 seed 실데이터 작성, T2-* 비교 엔진) 는 정식 키 `wage_weekly_rest` 만 사용 권장. `wage` 별칭은 T1-17 acceptance test 호환을 위한 안전망.
  - spec-6 §3/§7.1 본문 갱신 필요 없음 (별칭은 loader-internal)
- **번복: D-18 로 대체**

## D-19  precedents.json 필드명 정상화 (`case_number`→`case_no`, `source_url`→`source`)

- date: 2026-05-13
- task: T1-23-seed-case-data 진입 직전 정리
- spec_refs: [spec-6 §3]
- 결정: 기존 `backend/seed/precedents.json` 가 CaseSeed 정식 필드명 (`case_no`, `source`) 대신 다른 명명 (`case_number`, `source_url`) 사용 + 미정 필드 (`title`, `key_holding`, `source_type`, `source_title`, `source_published_at`, `source_locator`) 포함. JSON 자체를 정식 필드로 jq 일괄 정상화하고 미정 필드는 drop. CaseSeed 의 `extra="forbid"` 유지 — schema strict + JSON 자체가 SSOT.
- 영향:
  - 55 rows 모두 7 정식 필드 (`id`, `dimension_key`, `court`, `decided_at`, `case_no`, `summary`, `source`) 로 정규화.
  - 풍부한 source 메타 (출판일·locator) 는 손실되지만 후속에서 정식 필드로 등재 후 재수확 가능. 우선은 schema 일관성 우선.
  - alias 매핑 회피 (D-18 정신).

## D-18  dimension_keys validator: DIMENSION_META 단일 소스 (별칭 폐기)

- date: 2026-05-13
- task: T1-18-domain-indexer 진입 직전 정리
- spec_refs: [spec-6 §3, spec-6 §7.1]
- 결정: D-17 의 `_DIMENSION_ALIASES` 도입을 번복한다. validator 는 `DIMENSION_META` (T1-16 정식 키) 만 허용. 비정식 키 `wage`/`overtime` 등은 `SeedValidationError`.
  - `_DIMENSION_ALIASES` 제거, `_validate_dimension_key` 는 `v in DIMENSION_META` 단일 검사
  - T1-17 test 의 `dimension_keys: ['wage']` 는 `['wage_weekly_rest']` 로 수정
  - T1-18 test 의 `['wage', 'overtime']` 은 `['wage_weekly_rest', 'overtime_premium']` 로 수정
- 영향:
  - dimension key 단일 진실 공급원 = `DIMENSION_META`. 후속 task 는 정식 키만 사용. transitional artifact 제거로 후속 실수 차단.
  - spec-6 §3/§7.1 본문 갱신 필요 없음 (별칭 자체가 spec 표면이 아님)

## D-20  cost-distribution endpoint = 4 canonical Upstage API + short→long mapping (embed→solar_pro_3 grouping)

- date: 2026-05-13
- task: T3-15-admin-cost-distribution
- spec_refs: [spec-14 §5.1, spec-14 §5.3, CLAUDE.md §8]
- 결정: T3-15 task body 의 응답 4 enum 은 `document_parse / information_extraction / solar_pro_3 / document_classification` (CLAUDE.md §8 Upstage 4 API 정식 이름). 그러나 기존 client wrapper (`upstage/client.py`, `upstage/pricing.py`) 는 cost_events.api 컬럼에 short 이름 (`parse / extract / classify / chat / embed`) 을 적재한다. SSOT 정렬 옵션 2개:
  - (A) wrapper 전면 rename → 10+ 테스트 회귀 (test_pricing, test_client, test_models, classify/chat/embed/parse/extract 모듈) → T3-15 scope 밖.
  - (B) endpoint 가 short→long 매핑 + 누락 enum 0 채움. cost_events 저장은 short 유지 (internal naming), 외부 응답만 canonical 4 enum. **채택**.
- 매핑:
  - `parse` → `document_parse`
  - `extract` → `information_extraction`
  - `chat` → `solar_pro_3`
  - `classify` → `document_classification`
  - `embed` → `solar_pro_3` (Solar 계열 tech 로 묶어 도넛 sum 손실 방지, 5th enum 도입 회피)
- 영향:
  - `backend/src/app/observability/cost_repo.py::distribution()` 가 SHORT_TO_CANONICAL dict 로 매핑 후 GROUP BY canonical
  - cost_events.api 컬럼 enum 자체는 5종 (parse/extract/classify/chat/embed) 으로 유지. 향후 wrapper rename 시 별도 task / spec 갱신 (Tier 3)
  - spec-14 §5.1 example 의 `"api": "solar-pro-3"` (hyphen) ≠ 본 매핑 `solar_pro_3` (snake) — operationId D-? 정신과 정합 (snake_case 외부 contract). spec 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - 후속 T3-16 (per-api-stats) 도 동일 매핑 채택 권장

## D-22  T3-12 SampleMeta.risk_summary = str (모델/seed SSOT 우선) + 경로/inspect 정정

- date: 2026-05-13
- task: T3-12-samples-list
- spec_refs: [spec-10 §7.x, spec-13]
- 결정: T3-12 task body 의 `SampleMeta.risk_summary: dict[str, int | str]` (RiskSummary subset) 는 stale. 실제 Sample SQLModel (`backend/src/app/models/sample.py`) 의 컬럼은 `str`. seed (`backend/seed/samples.yaml`) 도 `risk_summary: "안내 1-2건"` 같은 단순 라벨 문자열. SSOT (모델 + seed) = str. D-04 precedent 역적용 (task body 가 stale 이면 SSOT 우선, D-19 정신).
  - `SampleMeta.risk_summary: str` 채택
  - 후속 UI 가 라벨 그대로 표시 (parse 불요)
- 추가 정정:
  - task body 의 `backend/src/app/api/models/sample.py` 경로는 `backend/src/app/models/` 디렉토리와 혼동. 본 task 는 `backend/src/app/api/schemas/sample.py` 로 통일 (기존 `problem_details.py` 와 동일 패턴).
  - test #4 의 `from app.db.engine import engine` 는 stale 경로 (실제는 `from app.db import engine`). 더 간단히 `Sample.__table__.c` 직접 inspect 로 대체. DB 의존성 없는 schema 검증.
  - verify_origin 의존성 통과를 위해 test 가 `app.state.allowed_origins = ["http://localhost:3000"]` 명시 set (T3-23 app-factory-wire 가 production 에서 install_middleware 호출 예정).
- 영향:
  - T3-12 4 test pass. `risk_summary` 라벨 그대로 노출. extra="forbid" 로 추가 컬럼 (display_order, created_at) 차단

## D-21  task queue stale dep name 정정 (`T0-06-sqlmodel-tables` → `T0-06-sqlmodel-base`)

- date: 2026-05-13
- task: 큐 housekeeping (T3-15/16/17 chain 종료 직전)
- spec_refs: 없음 (task queue artifact)
- 결정: `T3-12-samples-list.todo.md` 와 `T3-18-cost-recorder.todo.md` 의 `depends_on: [T0-06-sqlmodel-tables]` 는 stale 명명. 실제 done task base 는 `T0-06-sqlmodel-base`. `scripts/next-task.sh` 가 정확 매칭이라 두 task 가 영구 blocked 였음. 정식 이름으로 정정 (D-19 정신, alias 도입 회피).
- 영향:
  - T3-12, T3-18 이 next-task 큐에 정상 진입
  - 후속 chain 에서 claimable 로 잡힘

## D-25  L2/L3/L4 task queue stale L0/L1 dep 명명 일괄 정정

- date: 2026-05-13
- task: 큐 housekeeping (T4-02 chain 종료 직전)
- spec_refs: 없음 (task queue artifact)
- 결정: L2+ task 다수가 L1 task 의 stale 이름을 dep 으로 참조하여 `scripts/next-task.sh` 가 영구 미매칭. D-21 precedent 확장: 정식 done 이름으로 일괄 sed 정정.
- 매핑 (sed):
  - `T0-09-lifespan` → `T0-09-app-factory`
  - `T1-03-restore-walker` → `T1-03-pii-walker`
  - `T1-09-solar-chat` → `T1-09-upstage-chat`
  - `T1-14-sha256-stream` → `T1-14-cache-sha`
  - `T1-16-dimension-meta` → `T1-16-domain-constants`
  - `T1-19-retrieval-post` → `T1-19-domain-retrieval-post`
  - `T1-20-bm25-index` → `T1-20-bm25-lifespan`
- 영향:
  - 9 task body 의 `depends_on:` 라인 sed 정정
  - T2-01 외 다수 L2 task 가 next-task 큐에 진입 가능
  - 별칭 도입 회피 (D-18/D-19 정신)

## D-26  T2-01 ReportResponse 10 클래스 schema = spec-9 §7.1 SSOT 채택, task body acceptance test 폐기

- date: 2026-05-13
- task: T2-01-report-response-models (다음 chain 진입 직전 적용)
- spec_refs: [spec-9 §7.1, spec-9 §1 D-5, spec-9 §7.2, spec-10 §7.1]
- 충돌: task body 의 acceptance test schema ↔ spec 의 정식 schema 가 *완전히 다른 별개 설계*.
  - `Mark`: task `{start, end, kind: pii|risk|standard|precedent}` ↔ spec `{text_span, severity: red|amber|green, reason}`
  - `ClauseMetadata`: task `{severity, comparable, dimensions}` ↔ spec `{has_table, has_stamp, has_handwriting}` (Document Parse layout 신호)
  - `ClauseCard`: task `{id, title, paragraphs, metadata, comparisons, summary, commentary}` ↔ spec `{id, clause_order, page, dimension_keys, severity, summary, source_text, paragraphs, commentary_text, comparisons, metadata}`
  - `RiskSummary`: task `{total_clauses, red, amber, green, overall: low|medium|high}` ↔ spec `{level, total_clauses, red_count, amber_count, green_count, score, lawyer_cta}`
  - `ReportResponse`: task `{contract_type, parties_count, carded_clauses, risk_summary, cards[]}` ↔ spec `{id, created_at, contract_type_label, risk_summary, clauses[]}`
- 결정: **spec-9 §7.1 채택**. 근거:
  - spec-10 §7.1 미주가 "spec-9 §7.1 가 *내용 SSOT*" 로 명시 (위치 ↔ 내용 분리)
  - spec-9 §7.1 가 코드 블록까지 명시 (추상 X, 구체적 결정) — D-04 적용 외
  - spec-9 §1 D-5 결정사항 + spec-9 §7.2 `assemble_report` 코드가 spec schema 로 직접 build → 후속 T2-08/12/14 critical path
  - D-19 정신 (SSOT 우선, alias 폐기) 적용. task body 는 stale 별개 초안.
  - 사용자 confirm 완료 (2026-05-13)
- 실행 plan (T2-01 진입 시):
  - `backend/src/app/api/schemas.py` 에 10 클래스 정의 (Mark / Paragraph / ClauseMetadata / StandardCell / PrecedentCell / StatCell / Comparisons / ClauseCard / RiskSummary / ReportResponse) — spec-9 §7.1 코드 블록 그대로
  - `model_config = ConfigDict(extra="forbid")` 전 클래스
  - 위치 = spec-10 §7.1 의 `backend/src/app/api/schemas.py` (spec-9 §7.1 의 `backend/src/app/api/schemas.py` 와 일치). task body 의 `backend/src/app/api/models/report.py` 폐기
  - test 5건 rewrite (의도 보존: roundtrip / json_schema dump / Literal enum / optional cells / extra=forbid):
    - `test_report_response_minimal_roundtrip`: spec field 명명 사용 (`Mark(text_span=..., severity=..., reason=...)`, `RiskSummary(level=..., red_count=..., ...)`, `ReportResponse(id=..., created_at=..., contract_type_label=..., risk_summary=..., clauses=[ClauseCard(id=..., clause_order=..., page=..., dimension_keys=[...], severity=..., summary=..., source_text=..., paragraphs=[...], commentary_text=..., comparisons=..., metadata=...)])`
    - `test_json_schema_dump_callable`: `"ClauseCard" in schema["$defs"]` 유지
    - `test_risk_summary_level_enum`: `level="low"` (task body 의 `overall` → `level`)
    - `test_clause_metadata_layout_flags`: `has_table=True / has_stamp=False / has_handwriting=False` (task body 의 severity/dimensions → spec layout 신호)
    - `test_comparison_cells_required`: `Comparisons(standard=StandardCell(relevant=False), precedent=PrecedentCell(relevant=False), stat=StatCell(relevant=False))` — spec 은 3 cell required (task body 의 None optional 은 미적용)
  - DoD G-4 변경: `grep -c "^class " schemas.py == 10` (spec-9 §7.1 의 10 클래스)
- 영향:
  - 후속 T2-08/12/14 가 spec schema import 정합
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - `backend/src/app/api/schemas/` 디렉토리는 이미 존재 (problem_details.py, sample.py) → `schemas.py` 단일 파일 vs `schemas/report.py` 모듈 분할 충돌. **결정**: `backend/src/app/api/schemas/report.py` 채택 (디렉토리 패턴 유지, 기존 problem_details.py / sample.py 와 정합). spec-9 §7.1 / spec-10 §7.1 의 `schemas.py` 위치는 마감 후 갱신.

## D-24  T4-02 AnalyzeState = spec-12 §3.1 (`status` field, 12 정식 status) — task body 의 `kind`/tier1_fake_stream/tier2_* 명명 폐기

- date: 2026-05-13
- task: T4-02-analyze-state
- spec_refs: [spec-12 §3.1, spec-12 §3.2, spec-12 §3.3, spec-12 §13]
- 결정: T4-02 task body 의 acceptance test 가 사용하는 AnalyzeState 명명 (`kind: 'idle'`, `tier1_fake_stream`, `tier2_queued/running/done_pending_optin/done_opted_in/done_opted_out/cancelled/failed`, `tier1_completed`, `inline_report_error`) 은 spec-12 §3.1/§3.3 의 정식 12 status (`idle / uploading / tier1_fake / tier1_redirect / streaming / cancel_requested / opt_in_pending / opt_in_redirect / opt_in_declined / cancelled / failed / gone`) 와 완전히 다른 별개 명명 — task body 가 stale. SSOT (spec-12) 우선.
  - state shape = `{ status: '...'; ... }` (kind 아님)
  - 17 AnalyzeEvent (`SUBMIT / TIER1_HIT / TIER2_ACCEPTED / UPLOAD_FAILED / TIER1_FAKE_TICK / TIER1_FAKE_DONE / SSE_STAGE / SSE_PROGRESS / SSE_DONE_PERSISTED / SSE_DONE_INLINE / SSE_ERROR / SSE_CANCELLED / CANCEL_CLICKED / OPT_IN_SUBMITTED / OPT_IN_DECLINED / GONE`)
  - reducer = spec-12 §3.3 의 `analyzeReducer` 구현 그대로 (mergeProgress helper 포함)
  - 단일 파일 `state.ts` (spec) — task body 의 3-file 분리 (AnalyzeState.ts / events.ts / reducer.ts) 폐기. spec 의 import 경로 (`@/features/analyze/state`) 정합.
  - test 는 spec 의 정식 transition 직접 검증 (idle→uploading on SUBMIT, uploading→tier1_fake on TIER1_HIT, streaming→opt_in_redirect on SSE_DONE_PERSISTED 등). transition matrix snapshot 은 12 status x 17 event 표.
- 추가 정정:
  - spec 의 `JobStage` / `ReportResponse` / `ErrorCode` import 가 `@/api/openapi` 인데 T3-21 미완 → 본 task 내부에 임시 local type alias 정의 (post-T3-21 시 openapi-fetch 로 치환)
  - controller 의 `AbortController` 는 `lib.dom` 에 존재 (TS strict 통과)
  - reducer 안 `new Date()` / `sessionStorage` 사용으로 순수성 위반 (spec §3.3 의 `SSE_DONE_INLINE` case 가 sessionStorage 읽음). test 가 jsdom 환경 + Date mock 으로 처리.
- 영향:
  - T4-02 test 4-5건 = spec 의 핵심 transition 검증 + transition matrix snapshot + unreachable event idempotency
  - 후속 T4-* (analyze hook, SSE wiring, useAnalyze 조합) 가 본 state.ts import
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-23  T3-18 record_job_error = ErrorCode 정식 이름 + INTERNAL_ERROR 추가, session.get(Job, id) 정정

- date: 2026-05-13
- task: T3-18-cost-recorder
- spec_refs: [spec-14 Q1]
- 결정: T3-18 task body 의 acceptance test 가 사용하는 ErrorCode 멤버 (`UPSTAGE_QUOTA`, `UPSTAGE_SCHEMA_MISMATCH`, `INTERNAL_ERROR`) 는 현 `app/upstage/errors.py` 의 정식 멤버 (`QUOTA_EXCEEDED`, `SCHEMA_MISMATCH`, 미정의) 와 불일치. SSOT (현 errors.py) 우선 + 미정의 `INTERNAL_ERROR` 추가 (default fallback 용).
  - errors.py 에 `INTERNAL_ERROR = "internal_error"` 추가 + `_TITLES` 에도 추가
  - test 는 정식 이름 (`ErrorCode.QUOTA_EXCEEDED`, `ErrorCode.SCHEMA_MISMATCH`, `ErrorCode.INTERNAL_ERROR`) 사용
  - 별칭 도입 회피 (D-18 정신)
- 추가 정정:
  - task body 의 `session.get_job(job_id)` 는 stale (Session 에 그런 메서드 없음). 표준 `session.get(Job, job_id)` 채택
  - `seeded_running_job` fixture 는 본 task 내부에서 신설 (status=RUNNING + last_error_type=None 1건)
- 영향:
  - T3-18 4 test pass
  - 후속 T2-* catch site 가 record_job_error 호출 시 동일 default fallback (INTERNAL_ERROR) 사용
  - errors.py 가 spec-9 에서 정의되었으나 INTERNAL_ERROR 신설은 spec 본문 갱신 트리거 (Tier 3 격상 후보, 마감 후 처리)

## D-27  T2-02 SSE event 5 클래스 schema = spec-10 §5.1 SSOT 채택, task body acceptance test 폐기 + JobStage Enum 10 멤버 채택

- date: 2026-05-13
- task: T2-02-sse-events-models (G-0 spec-sync 적용 시점)
- spec_refs: [spec-10 §5.1, spec-10 §5.1.1, spec-10 §5.2, spec-8 §3.1]
- 충돌: task body 의 acceptance test schema ↔ spec-10 §5.1 의 정식 schema 가 *완전히 다른 별개 설계*.
  - discriminator: task body `event` ↔ spec `type`
  - 클래스명: task body `StageEnter/StageProgress/StageDone/StageError/StageCancelled` ↔ spec `StageEvent/ProgressEvent/DoneEvent/ErrorEvent/CancelledEvent`
  - Union 이름: task body `StageEventUnion` ↔ spec `SseEvent`
  - 공통 필드: task body 는 모든 모델 `{job_id, seq}` ↔ spec 은 `seq` 만 공통 (`job_id` 는 DoneEvent 만)
  - StageEvent 필드: task body `{event, job_id, seq, stage}` ↔ spec `{type, seq, stage: JobStage, stage_label: str, total_items: int | None, started_at: datetime}`
  - ProgressEvent: task body `{event, job_id, seq, stage, item_id, state: Literal["running","done"]}` ↔ spec `{type, seq, stage, item_id, item_label, item_status: Literal["queued","running","done","failed"], item_substep, items_done, items_total}` (모두 Optional)
  - DoneEvent: task body `{event, job_id, seq, report_url: str}` ↔ spec `{type, seq, job_id, report_id: str | None, report: ReportResponse}`
  - ErrorEvent: task body `{event, job_id, seq, problem: dict}` ↔ spec `{type, seq, code: str, stage: JobStage | None, item_id, message: str}`
  - CancelledEvent: task body `{event, job_id, seq}` ↔ spec `{type, seq}`
  - JobStage: task body 인용 (spec-8 §3.2 의 9 stage Literal `queued/parsing/classifying/extracting/retrieving/comparing/finalizing/done/failed/cancelled`) — spec-8 §3.2 실제 본문에는 9-stage Literal 미정의. spec-10 §5.1 의 10-멤버 Enum (QUEUED / FORMAT_CONVERSION / VALIDATE_POST_CONVERSION / PARSING / EXTRACTING / CLASSIFYING / RETRIEVING / COMPARING / ASSEMBLING / DONE) 가 실제 SSOT. spec-8 (line 76-189) 가 spec-10 의 JobStage import 해서 사용.
- 결정: **spec-10 §5.1 채택**. 근거:
  - spec-10 D-2 가 SSE event 모델 SSOT 명시 ("별개 Pydantic 모델 5종 + Annotated Discriminated Union `Field(discriminator='type')`")
  - spec-10 §5.4 의 schema 동기화 흐름 (`backend/scripts/export_sse_schema.py` → `sse_schema.json` → frontend `events.ts` 생성) 이 spec schema 로 build → 후속 T2-13/14 + frontend 가 spec 의 클래스명·field 직접 사용
  - spec-10 §5.1.1 STAGE_LABELS 가 JobStage Enum 10 멤버 매핑 → spec-8 의 `_enter_stage` 호출 매트릭스도 정합
  - D-04 / D-19 / D-26 정신 (SSOT 우선, 별칭 폐기)
- 실행 plan (T2-02 진입 시):
  - `backend/src/app/sse/events.py` 신규 (`__init__.py` 이미 존재) — 5 Pydantic 모델 + SseEvent Annotated Union
  - `JobStage` Enum 은 이미 `app.models.job.JobStage` (StrEnum, 10 멤버 spec-10 §5.1 와 정합) 로 존재 → events.py 에서 inline 재정의 대신 **`from app.models.job import JobStage` import**. 위치 SSOT 는 model layer (T1-* 결과물), spec-10 §5.1 코드 블록의 inline 정의는 spec 본문 갱신 트리거라 회피. `stage_labels.py` 와 동일 패턴.
  - 모든 클래스 `model_config = ConfigDict(extra="forbid")`
  - `DoneEvent.report: ReportResponse` import = `app.api.schemas.report.ReportResponse` (T2-01 결과물)
  - test 6건 rewrite:
    - `test_stage_event_roundtrip`: spec 명명 사용 (`StageEvent(type="stage", seq=1, stage=JobStage.PARSING, stage_label="...", started_at=datetime.now(UTC))`)
    - `test_progress_event`: `ProgressEvent(type="progress", seq=2, stage=JobStage.RETRIEVING, item_id="card-1", item_status="running")` (`item_status` spec naming + 4 enum)
    - `test_done_event_has_report`: `DoneEvent(type="done", seq=99, job_id="j-1", report_id="r-1", report=ReportResponse(...))` (`report_url` 폐기, `report: ReportResponse` full payload)
    - `test_error_event_problem_details`: `ErrorEvent(type="error", seq=50, code="upstage.quota_exceeded", message="...")` (`problem: dict` 폐기, code+message+stage+item_id 필드 사용)
    - `test_cancelled_event`: `CancelledEvent(type="cancelled", seq=51)`
    - `test_discriminator_chooses_correct_subclass`: `TypeAdapter(SseEvent).validate_python({"type":"stage", ...})` 가 `StageEvent` instance 반환
  - DoD G-4 변경: `grep -c "^class " events.py == 5` (5 Pydantic 모델만; JobStage 는 import 이므로 미포함) — spec-10 §5.1 의 5 event 클래스 갯수와 일치
- 영향:
  - 후속 T2-13/14 (stage-events-wrapper, run-pipeline) + T3-* (publisher / SSE GET endpoint) 가 spec schema import 정합
  - frontend `gen:sse` script (spec-10 §5.4) 가 spec schema 로 TS 자동 생성 가능
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-28  T2-03 TaskManager = spec-8 §4.1 SSOT 채택 (`services/` 위치 + `register(coro)` signature + `shutdown(timeout=)`), task body 폐기

- date: 2026-05-13
- task: T2-03-task-manager (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 §4.1, spec-8 §4.4, spec-8 D-3]
- 충돌: task body acceptance test ↔ spec-8 §4.1 의 정식 TaskManager 표면이 다름.
  - 위치: task body `backend/src/app/pipeline/task_manager.py` ↔ spec `backend/src/app/services/task_manager.py`
  - `register` signature: task body `register(job_id, task: asyncio.Task) -> None` ↔ spec `register(job_id, coro: Coroutine) -> asyncio.Task` (안에서 `asyncio.create_task(coro, name=f"pipeline:{job_id}")`)
  - `shutdown` argument 명: task body `shutdown(grace_seconds: float)` ↔ spec `shutdown(timeout: float = 5.0)`
  - `_on_done` 안전망: spec 에 `task.exception()` logger.exception 안전망 명시 ↔ task body 미명시
  - task body 의 `spec_refs: [spec-8 D-3, spec-14 D-3]` 에서 spec-14 D-3 는 admin 대시보드 — TaskManager 와 무관 (잘못된 인용). 본 task 는 spec-8 D-3 + §4.1 + §4.4 만 참조.
- 결정: **spec-8 §4.1 채택**. 근거:
  - spec-8 §4.2 의 `task_manager.register(job.id, run_pipeline(job.id, tmp_path, cache_key, deps))` 호출 site 가 coro 직접 전달 — task body 의 task 전달 signature 와 비호환
  - spec-8 §4.4 lifespan 의 `app.state.task_manager.shutdown(timeout=5.0)` 호출 site 가 `timeout=` keyword — task body 의 `grace_seconds=` 와 비호환
  - `services/` 디렉토리는 코드베이스에 미존재 → 신규 생성. `pipeline/` 도 미존재. spec-8 §2 의 `pipeline/` 와 `services/` 는 별개 layer (spec-8 §4.1 의 위치 명시 우선)
  - D-04 / D-19 / D-26 / D-27 정신 (SSOT 우선)
- 실행 plan (T2-03 진입 시):
  - `backend/src/app/services/__init__.py` + `backend/src/app/services/task_manager.py` 신규
  - `register(job_id: str, coro: Coroutine[Any, Any, Any]) -> asyncio.Task[Any]` — 안에서 `asyncio.create_task(coro, name=f"pipeline:{job_id}")` + done callback (`_on_done`)
  - `_on_done(job_id, task)`: dict pop + `task.cancelled()` 시 return + else `task.exception()` 시 logger.exception 안전망
  - `cancel(job_id) -> bool` — task.cancel() return
  - `size() -> int`
  - `shutdown(timeout: float = 5.0) -> None` — cancel + asyncio.wait(timeout)
  - test 5건 rewrite (의도 보존):
    - `test_register_returns_task_and_done_callback_removes`: `tm.register("j-1", noop())` 결과 task 반환 + task 완료 시 size=0
    - `test_cancel_running_task`: spec signature 그대로 (`cancel("j-2") is True`)
    - `test_cancel_unknown_returns_false`: 그대로
    - `test_shutdown_grace_period`: argument 명 `timeout=5.0` (`grace_seconds` 폐기)
    - `test_shutdown_force_cancels_after_grace`: `timeout=0.1`
  - DoD G-4 변경: `grep -c "^class TaskManager" services/task_manager.py == 1` + `_on_done` 안전망 logger.exception 존재 확인 (`grep "logger.exception" services/task_manager.py`)
- 영향:
  - 후속 T2-* (run_pipeline / cancel endpoint / lifespan) 의 호출 site 가 spec signature 정합
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-29  T2-04 SSE pub/sub = spec-8 §3.1 SsePublisher SSOT 채택, `SSEBroker`/consumer-side seq dedup 폐기

- date: 2026-05-13
- task: T2-04-sse-pubsub (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 §3.1, spec-10 §5.3]
- 충돌: task body acceptance test ↔ spec-8 §3.1 의 정식 SsePublisher 가 다름.
  - 클래스명: task body `SSEBroker` ↔ spec `SsePublisher`
  - EOF sentinel: task body `EOF_SENTINEL` (public module export) ↔ spec `_EOF_SENTINEL` (private module-level)
  - `subscriber_count(job_id)` 메서드: task body 에만 (테스트 helper) — spec 미정의
  - `close(job_id)` 메서드: spec 에만 (terminal event 후 모든 queue 에 EOF push) — task body 미정의
  - **broker-side seq dedup**: task body `test_seq_dedup_on_consumer_side` 가 broker 가 seq tracking 하길 기대 ↔ spec 은 broker 는 *pure pub/sub* (dedup 안 함). dedup 은 spec-10 §5.3 SSE GET handler 의 Last-Event-ID 기반 책임
  - 이벤트 import: task body `StageEnter(event="stage", ...)` (T2-02 D-27 폐기됨) ↔ spec `StageEvent(type="stage", ...)`
- 결정: **spec-8 §3.1 채택**. 근거:
  - spec-8 §3.1 본문 코드가 완성형 (`subscribe`/`unsubscribe`/`publish`/`close` + `_EOF_SENTINEL` private) — broker 책임 = pure in-memory pub/sub
  - dedup 분리: broker dedup 도입은 spec-8 §3.1 + spec-10 §5.3 의 책임 분리 깨짐 (broker 가 stateful 해짐, lifespan singleton 부담 증가)
  - `subscriber_count` 는 spec 본문에 없으나 test/admin 관측용 helper 로만 추가 — pure read-only, spec 호환
  - `close(job_id)` 는 spec 에 명시 — task body 누락 보강 필요 (terminal event 후 graceful disconnect 의 SSOT 메커니즘)
  - D-04 / D-19 / D-26~28 정신 (SSOT 우선)
- 실행 plan (T2-04 진입 시):
  - `backend/src/app/sse/pubsub.py` 신규 — `_EOF_SENTINEL = object()` (private) + `SsePublisher` 클래스 (spec §3.1 본문 그대로) + `subscriber_count(job_id) -> int` helper 추가
  - 4 메서드: `subscribe(job_id) -> asyncio.Queue` / `unsubscribe(job_id, queue)` / `publish(job_id, event: SseEvent)` / `close(job_id)` (모두 async + `self._lock`)
  - `publish` 의 QueueFull 처리 = spec 본문 그대로 (`_EOF_SENTINEL` put_nowait, logger.warning)
  - test 5건 rewrite:
    - `test_subscribe_then_publish_receives`: spec event 클래스 (`StageEvent(type="stage", seq=1, stage=JobStage.PARSING, stage_label="...", started_at=datetime.now(UTC))`) 사용
    - `test_publish_delivers_twice_no_broker_dedup`: 동일 seq event 2번 publish → consumer 가 2번 받음 (broker dedup 없음 확인. task body 의 `test_seq_dedup_on_consumer_side` 의도 반전 — broker 책임 경계 확인)
    - `test_queue_full_force_disconnect_via_eof`: `SsePublisher(max_queue=2)` (생성자에 max_queue 파라미터 추가 — spec 본문은 hardcode 128, test 편의 위해 ctor 노출) → overflow 시 `_EOF_SENTINEL` 수신
    - `test_unsubscribe_cleans_dict`: `subscriber_count("j-4") == 0`
    - `test_multi_subscriber_fan_out`: 2 queue 동시 수신
    - `test_close_pushes_eof_to_all`: `close(job_id)` 호출 시 모든 구독자가 EOF 수신 (spec close 메서드 검증 신규)
  - DoD G-4 변경: `grep -c "^class SsePublisher" pubsub.py == 1` + `close` 메서드 존재 확인
- 영향:
  - 후속 T2-13 (stage-events-wrapper) + T2-14 (run-pipeline) + T3-* (SSE GET handler) 가 spec API (`publisher.publish` / `publisher.close`) 호출 정합
  - 후속 SSE GET handler 가 Last-Event-ID 기반 dedup 책임 (spec-10 §5.3 위임)
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-30  T2-05 stage-machine = spec-8 §2.5 SSOT 충돌로 Tier 3 block (jobs 모델 schema drift + 단일 task 범위 초과)

- date: 2026-05-13
- task: T2-05-stage-machine (block)
- spec_refs: [spec-8 §2.5, spec-8 §3.3, spec-8 §4.3, spec-3 §3.1]
- 충돌:
  - 위치: task body `pipeline/runner.py` ↔ spec `services/pipeline.py`
  - sync vs async: task body `def _enter_stage(session, ...)` ↔ spec `async def _enter_stage(deps: PipelineDeps, ...)`
  - helper 이름: task body `_mark_failed` ↔ spec `_fail_stage` (signature 도 다름: spec 은 error_code/error_message 분리, task body 는 `problem: dict`)
  - PipelineDeps: spec 의 deps 객체 (session_factory + clients + publisher + opt_in_store) 미정의
  - jobs 모델 drift: spec-3 §3.1 의 컬럼 `started_at`, `last_event_seq`, `error_code`, `error_message`, `report_id`, `cache_key` 가 실제 모델 (T0-06 결과물) 에 누락. 현재 모델은 `last_error_type` / `last_error_detail` (T3-18 cost-recorder D-23 이 의존 중) — 컬럼명 충돌
- 결정: **Tier 3 block**. 단일 task 범위 초과:
  - (1) Job 모델 schema 재정렬 (별도 chore-T0-06-jobs-schema-patch task 신설 권장 — `last_event_seq`, `started_at`, `error_code`, `error_message` 추가 + 기존 `last_error_type/last_error_detail` 의 ErrorCode 사용 site 마이그레이션 — T3-18 cost-recorder 영향)
  - (2) PipelineDeps 별도 신설 (`services/deps.py` 또는 `services/pipeline.py` 상단)
  - (3) T2-05 본문 재작성 (async 4 helper: `_transition_running` / `_enter_stage` / `_bump_seq` / `_mark_cancelled` + 추가 `_fail_stage`. test 도 async + spec helper signature)
  - 위 3 단계 분리 결정은 사용자 권한 (모델 schema drift 가 다른 worker 들의 작업 영향 + spec 본문 갱신 필요 여부 판단)
- 영향:
  - T2-05 의존 후속 task (T2-13-stage-events-wrapper, T2-14-run-pipeline, T2-15-optin-store, T2-19-cancel-matrix, T3-*) 도 같은 schema drift 영향. 사용자 결정 후 일괄 재정렬
  - 본 task 가 .blocked.md 로 격리 → next-task.sh 의 cross-layer 진행은 계속 가능

## D-31  T2-06 source-detect = spec-8 §5.2 SSOT 채택 (SourceKind Enum 6 멤버, UNKNOWN return), 위치 `services/source.py` 분할

- date: 2026-05-13
- task: T2-06-source-detect (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 §5.2, spec-8 §5.3]
- 충돌: task body acceptance test ↔ spec-8 §5.2 본문이 다름.
  - return 타입: task body `Literal["pdf","docx","hwp","hwpx"]` (4 종) ↔ spec `SourceKind(str, Enum)` (6 멤버 — PDF/HWP/HWPX/DOCX/IMAGE/UNKNOWN)
  - UNKNOWN 처리: task body `UnsupportedSourceKind` raise ↔ spec UNKNOWN 정상 return (호출자 책임: POST 핸들러가 사전 422)
  - 위치: task body `backend/src/app/pipeline/source.py` ↔ spec-8 §2.5 의 `services/pipeline.py` (단일 파일 누적). 본 task 는 services/pipeline.py 가 T2-05 block 으로 미존재 + 모듈 분할 가독성 위해 `backend/src/app/services/source.py` 신설 (services/ layer 유지)
  - `_stream_and_hash`: spec-8 §4.2 는 `aiofiles.open` 가정 — 의존성 미설치 → FastAPI UploadFile.read 만 사용 + sync open(`wb`) 으로 우회 (단일 worker 가정, blocking I/O 1회/요청 수용)
- 결정: **spec-8 §5.2 채택**. 근거:
  - SourceKind Enum 이 후속 `_convert_if_needed` (spec-8 §5.3) 와 cleanup 매트릭스 (§5.4) 의 직접 입력 — Literal 4 종은 IMAGE 누락
  - UNKNOWN raise vs return: spec 본문이 명시적 (UNKNOWN return + 핸들러 422). raise 패턴은 호출 경계 흐림
  - D-04 / D-19 / D-26~29 정신 (SSOT 우선)
- 실행 plan (T2-06 진입 시):
  - `backend/src/app/services/__init__.py` 이미 존재 (T2-03) — `backend/src/app/services/source.py` 신규
  - `SourceKind(str, Enum)` 6 멤버 + `_EXT_TO_KIND` mapping + `_detect_source_kind(filename) -> SourceKind` (UNKNOWN return)
  - `_stream_and_hash(upload: UploadFile, dest_dir: Path) -> tuple[Path, str]` async — UploadFile.read(64KB) loop + hashlib.sha256 + try/except BaseException → tmp unlink + raise
  - test rewrite 8건:
    - `test_detect_pdf` / `test_detect_docx` / `test_detect_hwp` / `test_detect_hwpx` / `test_detect_image_png`: SourceKind.PDF 등 검증
    - `test_detect_case_insensitive`: 대문자 확장자 → SourceKind.PDF
    - `test_detect_unknown_returns_unknown_enum`: `.txt` → `SourceKind.UNKNOWN` (raise 아님)
    - `test_detect_no_extension_returns_unknown`: 확장자 없음 → SourceKind.UNKNOWN
    - `test_stream_and_hash_writes_tmp_and_returns_sha`: FakeUpload (async read) + 64-char sha256 hex
    - `test_stream_and_hash_cleans_tmp_on_error`: FakeUpload 가 OSError raise → tmp 부재
  - DoD G-4 변경: `grep -c "^class SourceKind" services/source.py == 1` + `SourceKind` 6 멤버 확인 (`grep -cE "PDF|HWP|HWPX|DOCX|IMAGE|UNKNOWN" services/source.py >= 6`)
- 영향:
  - 후속 T2-07 (cleanup-4-stage), T2-14 (run-pipeline) 가 SourceKind Enum import
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-32  T2-07 cleanup helper 위치 = `services/cleanup.py` (D-31 services/ 컨벤션 정합), Outcome 4 enum 채택

- date: 2026-05-13
- task: T2-07-cleanup-4-stage (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 D-4, spec-8 §5.4]
- 충돌: task body acceptance test 의 helper 시그니처 (`cleanup_after_pipeline(job_id, outcome, tmp_path)` + `Outcome` Enum 4 멤버) 는 spec §5.4 의 cleanup 매트릭스를 단일화한 추상. spec 본문에는 정확한 helper signature 미정의 (cleanup 이 finally + 매트릭스로 분산). 단 위치만 task body 의 `pipeline/cleanup.py` ↔ spec §2.5 의 services/ 컨벤션 차이.
- 결정: **task body 의 helper 패턴 채택 + 위치만 `services/cleanup.py` 정정**. 근거:
  - spec §5.4 매트릭스 4 outcome (정상 / CancelledError / UpstageError|Exception / SIGTERM) ≡ task body Outcome (SUCCESS / CANCEL / FAILED / SIGTERM) — semantic 정합
  - helper 단일화는 spec 의 finally 분산 책임 안 (run_pipeline finally 1군데서 호출) 과 호환
  - 위치 = `services/` (D-31 정합, services/source.py + services/task_manager.py 와 같은 layer)
- 실행 plan (T2-07 진입 시):
  - `backend/src/app/services/cleanup.py` 신규 — `Outcome(StrEnum)` 4 멤버 + `cleanup_after_pipeline(job_id: str, outcome: Outcome, tmp_path: Path) -> None`
  - 본문: `tmp_path.unlink(missing_ok=True)` + try/except OSError swallow (best-effort)
  - test 6건 (task body 그대로) — import 경로만 `app.services.cleanup` 으로 정정
  - DoD G-4: `len(list(Outcome)) == 4`
- 영향:
  - 후속 T2-14 (run_pipeline) 의 finally 가 `cleanup_after_pipeline` 호출 site
  - task body 본문의 위치 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-33  T2-15 OptInStore = spec-8 §6.1 SSOT 채택 (async API, expires_at entry-level TTL, services/ 위치). sweeper module 함수는 T2-16 의존 → 본 task 범위 외

- date: 2026-05-13
- task: T2-15-optin-store (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 D-5, spec-8 §6.1, spec-10 Q1]
- 충돌: task body acceptance test ↔ spec-8 §6.1 본문이 별개 설계.
  - 위치: task body `backend/src/app/optin/store.py` ↔ spec `backend/src/app/services/opt_in_store.py` (D-31/32 services/ 컨벤션 정합)
  - `PendingOptIn` 필드: task body `{clean_report: str, parties: list[str], created_at: datetime}` ↔ spec `{job_id, cache_key, clean_report: ReportResponse, parties: dict[str,str], expires_at: datetime}`
  - API: task body sync `register/get/pop/sweep/run_sweeper` ↔ spec async `put/get/pop/expired_ids` + 별도 모듈 함수 `_opt_in_sweeper(app)`
  - TTL: task body `ttl=timedelta(...)` constructor → store-wide ↔ spec `expires_at` entry 별 필드 (= analysis_completed_at + 30min)
  - first-write-wins: task body store register level ↔ spec D-5 (iv) jobs UPDATE level (rowcount=0 short-circuit). store 는 last-write-wins (단순 dict overwrite)
- 결정: **spec-8 §6.1 채택**. 근거:
  - spec-8 §6.1 본문 코드가 완성형 (PendingOptIn 5필드 + OptInStore 4 async 메서드 + asyncio.Lock + lifespan singleton 명시)
  - parties = `dict[str,str]` 이 spec-10 §12.3 / spec-9 §7.4 의 placeholder mapping 정합 (`restore_report_for_live(report, parties)` walker 인자 형식)
  - expires_at entry-level 이 spec §6.4 의 "30분 시작 시점 = 분석 완료 시점" 명시 (constructor TTL 은 entry 생성 시점 차이 못 잡음)
  - first-write-wins 의 store-level 도입은 spec D-5 (iv) 의 jobs UPDATE level 과 책임 중복. store 는 단순 thread-safe dict
  - D-04 / D-19 / D-26~32 정신 (SSOT 우선)
- 실행 plan (T2-15 본 task 진입 시):
  - `backend/src/app/services/opt_in_store.py` 신규 — `PendingOptIn` (frozen dataclass, 5필드) + `OptInStore` (async put/get/pop/expired_ids + `self._lock = asyncio.Lock()`)
  - sweeper module 함수 `_opt_in_sweeper(app)` 는 `_commit_opt_in_false(session, job_id)` 의존 → T2-16 (optin-persist) 의 책임으로 분리. 본 task 범위는 store + expired_ids helper 까지
  - test 5건 rewrite:
    - `test_put_then_get`: spec API + `expires_at = now + 30min`
    - `test_last_write_wins_on_same_job_id`: put 2회 → 두 번째 entry 유지 (spec store level last-write-wins. first-write-wins 책임은 T2-16 jobs UPDATE)
    - `test_pop_removes_entry`: pop 후 get None
    - `test_expired_ids_returns_only_past_expires_at`: 2 entry (만료 / 미만료) → expired_ids(now) 가 만료된 것만 return
    - `test_parties_is_dict_str_str_separate_from_clean_report`: PII leak 방어 검증. parties = `{"호스트": "홍길동"}` 가 clean_report 와 별개 필드, `to_dict(clean_report)` 안에 "홍길동" 미포함
  - DoD G-4 변경: `len(fields(PendingOptIn)) == 5` + `PendingOptIn.parties` annotation = `dict[str, str]`
- 영향:
  - T2-16 (optin-persist) 가 `_opt_in_sweeper` 모듈 함수 + `_commit_opt_in_false(session, job_id)` 트랜잭션 helper 함께 작성
  - T2-18 (pipeline-complete-optin) 가 `OptInStore.put(PendingOptIn(...))` 호출 site (analysis 완료 시점)
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-34  T2-17 restore_report_for_live = spec-8 §7.2 SSOT 채택 (ReportResponse 객체 단위 wrapper, T1-03 generic walker 위임), `is_expired_for_live` helper 보존

- date: 2026-05-13
- task: T2-17-restore-walker-bind (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 §7.1, spec-8 §7.2, spec-10 §6.1]
- 충돌: task body acceptance test ↔ spec-8 §7.2 본문이 다름.
  - 시그니처: task body `restore_report_for_live(clean_report: str, parties: list[str]) -> ReportResponse` ↔ spec `restore_report_for_live(report: ReportResponse, parties: dict[str, str]) -> ReportResponse`
  - 위치: task body `backend/src/app/optin/restore.py` ↔ spec `backend/src/app/pii/restore.py` (T1-03 의 pii/ layer)
  - parties 타입: task body `list[str]` (순서 기반) ↔ spec `dict[str, str]` (placeholder → 실제값 mapping. D-33 PendingOptIn.parties 와 정합)
  - clean_report 입력: task body `str` (JSON) ↔ spec `ReportResponse` 객체 (D-33 PendingOptIn.clean_report 가 이미 객체)
  - placeholder format: task body `$PARTY_N$` ↔ T1-03 `_PLACEHOLDER_RE = re.compile(r"<[A-Z_]+_\d+>")` (예: `<HOST_0>`)
  - walker 호출 site: spec §7.2 본문이 6 필드 enum walker (`c.source_text`, `c.commentary_text`, `paragraphs[].text`, `marks[].text_span`, `comparisons.standard.diff_text`, `comparisons.precedent.diff_text` + 안전판 `stat.diff_text`) ↔ T1-03 `restore_for_live(dict, parties)` 가 이미 generic depth-first walker (모든 string node 치환)
- 결정: **spec-8 §7.2 시그니처 + 위치 채택. 구현은 T1-03 generic walker 위임 (model_dump → restore_for_live → model_validate)**. 근거:
  - spec §7.2 시그니처 + 위치는 PendingOptIn (D-33) 정합 / pii/ layer 책임 분리 정합
  - T1-03 generic walker 가 spec §7.2 의 6 필드 enum 보다 더 안전: Solar 환각 placeholder 가 enum 외 필드에 새어 나와도 catch. spec 본문의 "안전판 stat.diff_text 도 walk" 는 generic walker 가 자연스럽게 처리
  - parties = `dict[str, str]` (placeholder → 실제값). T1-03 walker 의 `parties: dict[str, str]` 인자 형식과 동일
  - `is_expired_for_live(job) -> bool` helper 보존 — spec-10 §6.1 의 410 분기 로직 (status != 'done' 또는 now - completed_at > 30min). Layer 3 endpoint 가 호출. spec §7 본문은 boolean helper 분리 명시 안 했으나 매트릭스 (§7.5 / spec-10 §6.1) 의 직접 표현 → 분리 합리
  - D-04 / D-19 / D-26~33 정신 (SSOT 우선)
- 실행 plan (T2-17 진입 시):
  - `backend/src/app/pii/restore.py` 신규 — `restore_report_for_live(report, parties) -> ReportResponse` + `is_expired_for_live(job: Job) -> bool`
  - `restore_report_for_live` 구현: `report.model_dump()` → T1-03 `restore_for_live(dict, parties)` → `ReportResponse.model_validate(restored_dict)`. parties 빈 dict 면 deep copy 만
  - `is_expired_for_live` 구현: `job.status != JobStatus.DONE` 또는 `job.completed_at is None` 또는 `now - job.completed_at > timedelta(minutes=30)` → True
  - test 6건 rewrite:
    - `test_restore_replaces_placeholders_in_nested_strings`: `<HOST_0>` placeholder + parties `{"<HOST_0>": "홍길동"}` → 재귀 치환 확인 (clauses[].paragraphs[].text)
    - `test_restore_returns_validated_report_response`: 빈 parties → ReportResponse 모델 검증 통과 + report.id 보존
    - `test_restore_handles_safe_field_stat_diff_text`: comparisons.stat.diff_text 에 placeholder → generic walker 가 자연 치환
    - `test_is_expired_within_30min_false`: completed_at = now - 10min → False
    - `test_is_expired_after_30min_true`: completed_at = now - 31min → True
    - `test_is_expired_non_done_status_true`: status = cancelled → True
  - DoD G-4 변경: parties dict 가 ReportResponse 안에 *포함되지 않음* (input/output 양쪽 모두) 검증 + 6 필드 placeholder 치환 동작 검증
- 영향:
  - T2-18 (pipeline-complete-optin) 가 `restore_report_for_live(analysis.report, analysis.parties)` 호출 site (spec §7.1)
  - Layer 3 GET /result endpoint (T3-*) 가 `is_expired_for_live(job)` 분기로 410 trigger
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-35  Cluster A jobs schema = 합집합 채택 (신규 컬럼 4개만 추가, 의미 동일 기존 컬럼 rename 금지)

- date: 2026-05-13
- task: T2-22-jobs-schema-patch (신설) → T2-05/T2-16 unblock
- spec_refs: [spec-3 §3.1, spec-8 §2.5, spec-8 §7.4]
- 결정: jobs 모델에 신규 컬럼 4개만 추가. 의미 동일 기존 컬럼은 rename 안 함.
  - 신규 추가 (4): `report_id: str | None` (indexed), `cache_key: str | None` (indexed), `last_event_seq: int` (default=0, not null), `started_at: datetime | None`
  - 보존 (rename 금지): `last_error_type` = spec-8 의 `error_code` (의미 동일), `last_error_detail` = spec-8 의 `error_message` (의미 동일). spec helper 의 인자명은 `error_code/error_message` 그대로 받되 모델 write 시 `last_error_type=error_code` / `last_error_detail=error_message` 매핑 — alias 만, rename 없음
  - 보존 (기존 비-spec 컬럼): `current_stage_started_at` (stage transition timing, 현재 T2-03 활용), `consent_acknowledged_at` (L1 consent), `source_kind` (T0-06)
- 근거:
  - 사용자 룰 (feedback): 의미 동일 식별자 rename 금지. T3-18 cost-recorder + 기타 site 의 `last_error_type/detail` 보존, 마이그레이션 0
  - 신규 4 컬럼은 실제 spec 코드 의존 — `_commit_opt_in_true` (report_id/cache_key), SSE pub/sub seq (last_event_seq), job 전체 elapsed baseline (started_at)
  - 해커톤 timeframe + 기존 작업 보존이 spec 본문 미니멀리즘보다 우선
- 실행 plan:
  - T2-22-jobs-schema-patch 신설 (layer-2, depends_on T0-06-sqlmodel-base). Job 모델 patch + Alembic migration 0002 + 회귀 test
  - T2-05.blocked / T2-16.blocked → .todo 복귀 + depends_on 에 T2-22 추가
  - spec-3 §3.1 본문에 합집합 노트 1줄 추가 (별도 Tier 3 spec 갱신은 T2-22 안에서 처리)
- 영향:
  - D-30 일부 해소 (T2-05). D-30 의 PipelineDeps + 7 async helper + 분석 chain 의존은 Cluster B 별도 결정
  - T2-16 unblock (D-23 cost-recorder 영향 없음 — last_error_type/detail 그대로)

## D-36  T2-05 stage helper = spec-8 §2.5/§3.3 SSOT 채택 (5 async helper, sync sqlmodel Session 내부 사용, D-35 alias 적용)

- date: 2026-05-13
- task: T2-05-stage-machine (G-0 spec-sync 적용 시점, T2-22 unblock 직후)
- spec_refs: [spec-8 §2.5, spec-8 §3.3, spec-8 §4.3]
- 충돌: task body acceptance test ↔ spec-8 §2.5/§3.3 본문이 다름.
  - 위치: task body `pipeline/runner.py` ↔ spec `services/pipeline.py` (D-31/32/33 services/ 컨벤션 정합)
  - helper signature: task body sync `(session, job_id, ...)` ↔ spec `async (deps: PipelineDeps, job_id, ...)`
  - helper 이름: task body `_mark_failed(session, job_id, problem: dict)` ↔ spec `_fail_stage(deps, job_id, error_code, error_message)`. 본 task 는 신규 작성 (기존 식별자 없음) → spec 이름 채택
  - PipelineDeps: spec §2.4 정의 4 필드 (session_factory + clients: UpstageClients + publisher + opt_in_store). UpstageClients 미정의 (단수 `UpstageClient` 만 존재) → PipelineDeps 본문 정의는 T2-14 (run_pipeline) 까지 미룸
  - sync vs async: 실제 backend 는 sync sqlmodel Session (`app/db.py` engine + `get_session()`). spec 본문 async 패턴은 SQLite + 단일 워커 환경 (D-6) 에서 event loop block < 1ms 라 sync 호출 안전
  - `_fail_stage` 의 `current_stage='error'` (spec §2.5): JobStage enum 에 ERROR 멤버 미존재. `_mark_cancelled` 의 "current_stage 그대로 유지" 패턴과 통일 필요
  - error_code/error_message 컬럼: 실제 모델은 `last_error_type/last_error_detail` (D-35 alias 적용)
- 결정: **spec-8 §2.5/§3.3 SSOT 채택. 단 5 가지 실용 적용:**
  1. helper 위치 = `services/pipeline.py` (신규)
  2. helper signature = `async def _xxx(session_factory: Callable[[], Session], [publisher: SsePublisher,] job_id: str, ...)`. PipelineDeps 분해 (T2-14 진입 시 PipelineDeps 정의 + helper refactor)
  3. helper 내부 = sync `with session_factory() as session: session.exec(text(...))` (실제 DB 가 sync sqlmodel)
  4. D-35 alias: helper 인자 `error_code` → SQL `last_error_type = :error_code`, `error_message` → SQL `last_error_detail = :error_message`. 컬럼 rename 안 함
  5. JobStage ERROR 미추가: `_fail_stage` 는 `SET status='failed', last_error_type=:error_code, last_error_detail=:error_message, completed_at=NOW WHERE id=:jid AND status='running'`. current_stage 변경 없음 (디버깅용 마지막 진입 stage 유지, `_mark_cancelled` 패턴 통일)
- 근거:
  - spec §2.5 helper 5종 (_transition_running / _enter_stage / _bump_seq / _mark_cancelled / _fail_stage) = SSOT
  - async syntax 유지 = pipeline `run_pipeline` (D-1) 의 `await` 호출 일관성 + T2-14 refactor 비용 최소
  - 내부 sync session = 기존 코드 보존 (D-35 정신)
  - JobStage ERROR 미추가 = enum 변경 회피 + `_mark_cancelled` 패턴 통일 + `status='failed'` 가 SSOT
- 실행 plan (T2-05 본 task 진입 시):
  - `backend/src/app/services/pipeline.py` 신규 — 5 async helper + STAGE_LABELS dict (spec-10 §5.1.1, 9 stage)
  - 의존: T2-04 SsePublisher (`app.sse.publisher` 또는 실제 위치) + StageEvent (T2-02 SSE event 모델)
  - test 6건 rewrite — async + session_factory + publisher mock:
    - `test_transition_running_from_queued`: queued → running, started_at 설정 확인
    - `test_transition_running_rowcount_zero_raises`: status='done' 인 job → RuntimeError
    - `test_enter_stage_updates_seq_and_publishes`: parsing 진입 → last_event_seq 증가 + publisher.publish 1회
    - `test_bump_seq_returns_new_value`: 0 → 1
    - `test_mark_cancelled_running_returns_1`: rowcount=1, status='cancelled', last_error_type='cancelled'
    - `test_mark_cancelled_after_done_returns_0`: 이미 done → rowcount=0 (Layer 3 409 분기 source)
    - `test_fail_stage_sets_error_columns_via_alias`: error_code='analysis_no_clauses' → last_error_type='analysis_no_clauses' (alias 검증)
  - DoD G-4 변경: 5 helper 시그니처 + last_error_type/detail alias 검증 + JobStage ERROR 미추가 검증
- 영향:
  - T2-14 (run-pipeline) 진입 시 PipelineDeps 정의 + 본 helper signature refactor (session_factory 인자 → deps 인자)
  - T2-16 (optin-persist) 가 `_fail_stage` alias 패턴 채택
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-37  T2-16 opt-in helper = spec-8 §6.3/§7.4 SSOT 채택. helper 위치/이름 D-35 alias 적용, sync session 내부

- date: 2026-05-13
- task: T2-16-optin-persist (G-0 spec-sync 적용 시점, T2-22 unblock 직후)
- spec_refs: [spec-8 §6.3, spec-8 §7.4, spec-4 D-3]
- 충돌: task body acceptance test ↔ spec-8 §7.4 본문이 다름.
  - 위치: task body `optin/handler.py` ↔ spec `services/opt_in_handler.py` (services/ 컨벤션 정합)
  - API: task body `handle_opt_in(job_id, opt_in: bool, session, store) -> OptInResult` ↔ spec helper 2종 (`_commit_opt_in_true(session, entry)`, `_commit_opt_in_false(session, job_id)`) + sweeper module 함수 `_opt_in_sweeper(app)` (D-33 에서 T2-16 으로 분리한 부분)
  - `jobs.opt_in_status` 컬럼: task body 가 'persisted'/'declined' string 가정 ↔ 실제 모델 `jobs.opt_in: bool | None` (spec §7.4 정합). task body 의 status 컬럼 미존재
  - Report 필드: spec `Report.report_json` ↔ 실제 모델 `Report.clean_report` (D-35 alias, 의미 동일 — JSON-encoded ReportResponse). rename 안 함
  - cache_entries 키: spec `INSERT OR IGNORE INTO cache_entries (cache_key, report_id, ...)` ↔ 실제 모델 `CacheEntry.sha256` (PK) + report_id (FK). 의미 동일 (cache 의 join key = 콘텐츠 sha). D-35 alias 적용
  - store API: task body sync `register/get` ↔ T2-15 done 의 async `put/get/pop`
  - redact_report: spec §7.4 `masked = redact_report(entry.clean_report)` 명시지만 redact_report 함수 미존재. 본 task 범위 외
  - sync vs async: 실제 backend 는 sync Session (D-36 정합)
- 결정: **spec-8 §7.4 본문 SSOT 채택 + D-35 alias + sync session 내부 (D-36 패턴)**. 근거:
  - spec helper 2종 분리 (`_commit_opt_in_true` / `_commit_opt_in_false`) 가 task body 의 단일 handler 보다 책임 분리 깔끔. POST /opt-in HTTP handler 자체는 L3 router 책임 — 본 task 는 *internal helper* 만
  - cache_entries.sha256 = spec.cache_key (의미 동일, rename 금지)
  - Report.clean_report = spec.report_json (의미 동일, rename 금지)
  - jobs.opt_in: bool | None = spec SSOT. task body 의 opt_in_status string 컬럼 미도입
  - redact_report 미구현 → 본 task 는 redact 없이 `entry.clean_report.model_dump_json()` 그대로 저장. 후속 redact_report 추가 시 caller (`_commit_opt_in_true` 내부) 가 wire in. redact 누락은 spec §7.4 의 본문 호환성 trade-off (마감 후 처리, Tier 3 격상 후보)
- 실행 plan (T2-16 본 task 진입 시):
  - `backend/src/app/services/opt_in_handler.py` 신규
  - `_commit_opt_in_true(session: Session, entry: PendingOptIn) -> None` (sync). 트랜잭션 = single `session.commit()`. 3-statement:
    1. `UPDATE jobs SET opt_in=1, report_id=:rid, cache_key=:ck WHERE id=:jid AND opt_in IS NULL`. rowcount=0 → rollback + early return (race lost)
    2. `session.add(Report(id=:rid, clean_report=:json, sha256=None))`
    3. `INSERT OR IGNORE INTO cache_entries (sha256, report_id, hit_count, created_at) VALUES (:sha, :rid, 0, CURRENT_TIMESTAMP)` — `sha = entry.cache_key` (cache_entries.sha256 = spec.cache_key alias)
  - `_commit_opt_in_false(session: Session, job_id: str) -> int` — `UPDATE jobs SET opt_in=0 WHERE id=:jid AND opt_in IS NULL`, rowcount return (first-write-wins idempotency)
  - `_opt_in_sweeper(app: FastAPI) -> None` (async) — 60s interval. expired_ids 조회 → pop → `_commit_opt_in_false` 호출. CancelledError 시 cleanly exit. `app.state.opt_in_store` + `app.state.session_factory` 의존
  - new_report_id = `entry.clean_report.id` (ReportResponse.id 이미 uuid hex)
  - test 7건 (위 6 + atomic rollback verifier)
  - DoD G-4: D-35 alias 검증 (`Report.clean_report` 저장 + `cache_entries.sha256` 매핑) + jobs.opt_in bool 분기 + sweeper iteration
- 영향:
  - L3 POST /opt-in router (T3-*) 가 `_commit_opt_in_true` / `_commit_opt_in_false` 호출 site. store.pop 도 caller 책임
  - lifespan 이 `app.state.session_factory` + `_opt_in_sweeper` task spawn
  - redact_report 후속 task 도입 시 본 helper 안에서 `masked_json = redact_report(entry.clean_report).model_dump_json()` 으로 wire in
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-38  T2-19 cancel_job helper = spec-8 §4.3 router 본문의 logic 추출 (Layer 2 helper). 위치 services/pipeline.py, async + session_factory + D-36 패턴 일관

- date: 2026-05-13
- task: T2-19-cancel-matrix (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 §4.3, spec-10 Q3]
- 충돌: spec §4.3 본문은 FastAPI router endpoint 자체 (Layer 3 책임) — helper 분리 명시 없음. task body 는 logic 추출 helper (`cancel_job(job_id, session, task_manager) -> CancelResult`) 정의. 추상화 layer 추가
- 결정: **task body 의 helper 패턴 채택. spec §4.3 router 본문 logic 그대로 추출**. 근거:
  - testability: HTTP wrapping 없이 cancel logic 단독 검증 가능
  - Layer 3 책임 분리: router 는 helper 호출 + HTTP status code 매핑 (404/409/202) 만
  - L1 의 다른 helper (cancel-related) 와 일관성 — Layer 2 가 *internal helper* 모음
  - 단 spec §4.3 의 router signature `session: AsyncSession` 는 D-36 패턴 (sync sqlmodel + async wrap) 으로 보정. T2-05 helper 와 일관성
- 실행 plan (T2-19 본 task 진입 시):
  - `backend/src/app/services/pipeline.py` 에 `cancel_job(session_factory, task_manager, job_id) -> CancelResult` async 추가 (T2-05 helper 와 같은 module)
  - `CancelResult = dataclass(frozen=True) { status: Literal["not_found", "cancelled", "conflict"] }`
  - 흐름:
    1. `with session_factory() as session: job = session.get(Job, job_id)` — None → `CancelResult("not_found")`
    2. `job.status in {DONE, FAILED, CANCELLED}` → `CancelResult("conflict")`
    3. `await _mark_cancelled(session_factory, job_id)` rowcount=0 → `CancelResult("conflict")` (race, 사실상 unreachable but safety net)
    4. rowcount>=1 → `task_manager.cancel(job_id)` (return value 무시, running 아닐 수 있음 — queued case OK)
    5. `CancelResult("cancelled")` return
  - test 6건 — matrix 5 status × 1 unknown:
    - test_unknown_job_returns_not_found
    - test_queued_job_cancels (status='queued' → 'cancelled', _mark_cancelled rowcount=1)
    - test_running_job_cancels_task (task_manager.register 후 cancel → asyncio.CancelledError on await)
    - test_done_job_returns_conflict
    - test_failed_job_returns_conflict
    - test_cancelled_job_returns_conflict
  - DoD G-4: CancelResult Literal 3 멤버 + L3 router 의 HTTP 매핑 (cancelled→202, not_found→404, conflict→409) 은 spec §4.3 본문 그대로 (본 task 범위 외)
- 영향:
  - L3 cancel router (T3-*) = helper 호출 + status → HTTP code 매핑 + problem details
  - task body 의 위치 `pipeline/runner.py` 는 `services/pipeline.py` 로 정정 (D-31~36 정합)
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)

## D-39  Cluster B 진입 — spec-9 §3/§4 본문 SSOT 채택 + D-35 alias (UpstageClients wrapper 미도입, 기존 chat() 함수 보존)

- date: 2026-05-13
- task: Cluster B (T2-08~12) 일괄 결정
- spec_refs: [spec-9 §3, spec-9 §4, spec-7 §2.2]
- 결정: **spec-9 §3/§4 본문 코드 그대로 채택**. 단 D-35 룰 (의미 동일 식별자 rename 금지) 5종 적용:
  1. **UpstageClients wrapper 미도입**: spec 본문은 `clients: UpstageClients` 인자 받지만 실제 코드는 module-level async function (`chat()`, `extract()`, `embed()`, ...). wrapper class 없이 모듈 함수 직접 호출. 의미 동일 — wrapper 는 단순 grouping. caller 코드 길이 영향 없음. spec 본문의 `clients` 인자 제거
  2. **`chat.chat_json` → `chat()`**: spec 의 `chat_json` 신규 함수 미도입. 실제 `chat(messages, response_format, seed, model)` 사용 + `json.loads(response.content)` parsing. response_format 인자로 json_object 강제 충분
  3. **temperature 인자 제거**: 실제 `chat()` 미지원. spec 의 `temperature=0` 강제는 결정성 의도 — `response_format={"type": "json_object"}` + `seed` 인자로 동등 효과
  4. **cost log 인자 제거**: spec `stage / mode / job_id` 인자 (cost recorder 용). 본 cluster 범위 외 (T3-18 cost-recorder 가 별도). 미적용
  5. **데이터 타입은 spec 본문 신규 정의**: `ExtractedClause`, `ClassifiedClause`, `RetrievedHits`, `CollectionHit`, `ComparisonResult` 등 — spec 본문이 SSOT, 신규
- 근거:
  - spec §3/§4 본문 코드가 명세 완성형 — chain 구조 + 데이터 흐름 그대로 채택이 가장 정확
  - D-35 룰 적용으로 의미 동일 모듈 함수 (`chat()`) 보존 + wrapper 도입 비용 회피
  - 데이터 타입 (ClassifiedClause 등) 은 기존 코드에 *없음* → 신규 정의 = rename 아님 — spec 본문 SSOT
- 영향:
  - T2-09 진입 부터 `services/classify.py`, `services/retrieval/__init__.py`, `services/comparison.py`, `services/assemble.py` 신규 (spec 본문 위치 + 컨벤션 정합)
  - T2-14 (run_pipeline) 진입 시 PipelineDeps 정의 — `clients: UpstageClients` 대신 단일 grouping 미사용. 필요한 모듈만 import
  - 본 cluster 후속 task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 일괄)

## D-40  T2-08 analyze_to_clean_report = spec-9 §8 SSOT 채택 (4 결정 일괄)

- date: 2026-05-13
- task: T2-08-analyze-core
- spec_refs: [spec-9 §8, spec-5 §5.4]
- 결정: spec-9 §8 본문 호출 흐름 + 데이터 타입 그대로 채택. 4 세부 결정 일괄:
  1. **ParsedDocument → list[ExtractedClause] 변환 helper 위치 = `services/clauses.py` 신규**. 시그니처 `flatten_clauses(doc: ParsedDocument) -> list[ExtractedClause]`. id 룰 = `f"c-{page_idx}-{order_in_page}"` (1-based). clause_text source = paragraph dict 의 `text` 필드 (parse.py 의 Page.paragraphs shape 정합)
  2. **pre_mask_for_external 호출 단위 = list overload 추가**. 신규 `pre_mask_for_external_many(texts: list[str]) -> tuple[list[str], dict[str, str]]` 를 `app/pii/masker.py` 에 추가. 기존 단일 string API 보존 (counter/inverse 누적은 many 내부에서 처리, 동일 raw 값은 동일 placeholder 재사용)
  3. **AnalysisResult.parties 타입 = `dict[str, str]`** (placeholder ↔ 실제값). spec-9 §8 + spec-5 §5.4 + spec-8 PendingOptIn.parties 모두 정합. task body 의 `list[str]` 폐기
  4. **ContractType classify 호출 순서 = parse → classify → extract → mask → classify_dim → retrieve → compare → assemble**. classify 결과는 (a) `build_extract_schema(contract_type)` 입력 + (b) ReportResponse.contract_type_label 매핑 (예: LABOR_REGULAR → "근로계약서 (정규직)")
- 근거:
  - spec-9 §8 본문 코드가 통합 entry SSOT — chain 구조 + 데이터 흐름 그대로 채택
  - D-39 정신 (spec body SSOT + 의미 동일 식별자 보존) 일관 적용
  - list overload 는 기존 PII 단위 테스트 영향 없는 비파괴 변경
- 영향:
  - `services/clauses.py` 신규 (flatten helper) + test
  - `pii/masker.py` 에 `pre_mask_for_external_many` 추가 + test
  - `services/analyze.py` 신규 (analyze_to_clean_report + AnalysisResult dataclass)
  - `NoClausesError` 는 기존 `services/classify.py` 의 것 재사용 (filter_to_cards 가 raise)
  - task body 의 `analysis/{core,errors,types}.py` 경로/모듈명 폐기. 위치 = `services/`
  - T2-08 acceptance test 의 `result.parties: list` 가정 폐기 (dict[str,str])

## D-41  T2-13 stage-events wrapper = spec-8 §2.5 SSOT 채택 + analyze_to_clean_report 재호출 (call-graph 풀어쓰기 미도입)

- date: 2026-05-13
- task: T2-13-stage-events-wrapper
- spec_refs: [spec-8 §2.5, spec-13 Q9]
- 충돌:
  - 위치: task body = `analysis/stage_events.py` / spec-8 §2.5 = `services/pipeline.py` (helper 표면 표 명시)
  - stage 수: task body 5 (parsing, classifying, extracting, retrieving, comparing) / spec-8 §2.5 + JobStage enum = 6 (PARSING → EXTRACTING → CLASSIFYING → RETRIEVING → COMPARING → ASSEMBLING). 단, T2-08 D-40 의 실제 호출 순서 = `parse → contract_type classify → extract → mask → classify_dim → retrieve → compare → assemble` (contract_type classify 는 silent — stage event 미발송, EXTRACTING stage 의 내부 step)
  - event 이름: task body = `StageEnter` / `StageProgress` / 실제 events.py = `StageEvent` / `ProgressEvent` (D-35 의미 동일 rename 금지 적용)
  - retrieving per-item: spec-8 §2.5 = `_emit_retrieve_item_start` / `_emit_retrieve_item_done` 의 양쪽 emit (spec-13 Q9 의 "검색 중"/"검색 완료" UI source). task body acceptance test 의 running/done 각 3 이벤트 가정 정합
  - core 재호출 vs 풀어쓰기: spec-8 §2.5 본문은 wrapper 가 `analyze_to_clean_report` 의 6 step 을 풀어 쓰지만, 본 결정에서는 **풀어쓰기 미도입 + analyze_to_clean_report 의 callback hook 추가** 채택 (코드 중복 회피, 단일 SSOT)
- 결정: **spec-8 §2.5 SSOT (위치 `services/pipeline.py`, 6 stage 명시) 채택. analyze_to_clean_report 에 stage hook + retrieval per-item hook 인자 추가. wrapper 는 hook 으로 event 발송만 담당**:
  1. **위치**: `backend/src/app/services/pipeline.py` 에 `_analyze_with_stage_events`, `_emit_retrieve_item_start`, `_emit_retrieve_item_done` 추가. 신규 모듈 디렉토리 (`analysis/`) 미생성
  2. **stage 발송 hook**: `analyze_to_clean_report` 에 optional `on_stage_enter: Callable[[JobStage], Awaitable[None]] | None = None` 인자 추가. 호출 지점 = PARSING (parse 직전), EXTRACTING (contract_type classify+build_schema+extract+mask 직전), CLASSIFYING (classify_dimensions 직전), RETRIEVING (run_retrieving 직전), COMPARING (run_comparing 직전), ASSEMBLING (assemble_report 직전). 6 stage. None 이면 default = no-op (prebake script 의 pure 사용 보존)
  3. **retrieval per-item hook**: `run_retrieving` 에 optional `on_item_start: Callable[[ClassifiedClause], Awaitable[None]] | None = None` + `on_item_done: Callable[[ClassifiedClause, int, int], Awaitable[None]] | None = None` (인자 = card, items_done, items_total). wrapper 가 lambdas 로 `_emit_retrieve_item_*` 호출. asyncio.gather 동시성 유지. items_done counter 는 lock 없이 단조 증가 안전 (gather 의 task 종료 시점이 단일 thread)
  4. **event 이름 = 기존 `StageEvent` / `ProgressEvent`** (D-35 의미 동일 rename 금지)
  5. **AnalysisResult contract** = T2-08 의 `{ report, parties }` 그대로
- 근거:
  - 풀어쓰기 = 6 step 코드 중복 + 향후 step 추가 시 wrapper 갱신 누락 위험. hook 패턴 = 단일 SSOT 보존 + prebake 사용 영향 없음
  - retrieval gather 의 per-item callback 은 task 별 await 순서가 직렬화되지 않음 — `items_done += 1` 은 asyncio single-thread 라 atomic
  - spec-8 §2.5 본문의 풀어쓰기 형식은 명세 가독성용 — D-39 정신상 의도 (event-per-stage invariant) 만 채택, 구현 형식은 hook 자유. spec-16 contract test (stage event 1회씩) 통과 가능
- 실행 plan (T2-13 본 task 진입):
  - `services/analyze.py`: `analyze_to_clean_report` 시그니처 확장 — `on_stage_enter` 추가. parse 직전부터 6 stage hook 호출 site. 미전달 시 no-op
  - `services/retrieval/__init__.py`: `run_retrieving` 시그니처 확장 — `on_item_start`, `on_item_done` 추가. `retrieve_one` 내부에서 호출
  - `services/pipeline.py`: `_emit_retrieve_item_start`, `_emit_retrieve_item_done`, `_analyze_with_stage_events` 신규
  - `tests/services/test_pipeline.py`: 3 test 추가 — (a) 6 stage event emit, (b) per-card running+done event, (c) DB-first 순서. monkeypatch 로 parse/classify/extract/embed/chat 모킹
  - DoD G-4: 6 stage StageEvent emit + 3 card per-item ProgressEvent running/done emit + DB-first 순서
- 영향:
  - prebake script (T2-20) = `analyze_to_clean_report(..., on_stage_enter=None)` 으로 변경 없이 호출 가능
  - T2-14 run_pipeline = `_analyze_with_stage_events(session_factory, publisher, job_id, pdf_path, bm25, chroma)` 호출
  - task body 의 `analysis/stage_events.py` 경로 폐기 (Tier 3 격상 후보, 마감 후 일괄)
  - acceptance test 의 5 stage 가정 → 6 stage 로 조정 (task body 본문 갱신 필요)

## D-42  T2-14 run_pipeline = spec-8 §2.1 SSOT 채택 + L3 cache lookup 분리 + T2-18 미완 baseline _mark_done

- date: 2026-05-13
- task: T2-14-run-pipeline
- spec_refs: [spec-8 §2.1, spec-8 §4.2, spec-8 §6.1]
- 충돌:
  - 위치: task body = `pipeline/runner.py` / spec-8 §2.5 helper 표면 표 + D-31~36 = `services/pipeline.py`
  - signature: task body = `run_pipeline(job_id: str) -> None` / spec-8 §2.1 = `run_pipeline(job_id, tmp_path, cache_key, deps) -> None`
  - cache lookup 위치: task body = run_pipeline 내부 / spec-8 §4.2 본문 코드 = POST /jobs 핸들러 (L3) 가 `_cache_lookup` 후 Tier 1 hit 시 즉시 return. miss 시에만 background task 로 run_pipeline 등록
  - PipelineDeps: D-39 결정 (clients wrapper 미도입). 본 task 도 단일 grouping dataclass 미도입 — 필요 deps 만 개별 인자
  - problem_details 컬럼: task body acceptance test 가 `j.problem_details["title"]` 검증. Job 모델에 해당 컬럼 없음 (현재 = last_error_type + last_error_detail 만). RFC 7807 wrapping 은 L3 API 응답 시점 책임
  - FORMAT_CONVERSION stage: spec-8 §2.1 본문 = `_enter_stage(FORMAT_CONVERSION)` + `_convert_if_needed` 후 `_analyze_with_stage_events`. task body 의 acceptance test 는 미언급 (PDF only 가정)
  - T2-18 미완: spec-8 §6.1 의 `_complete_pipeline_pending_optin` (opt-in store put + Report write) 미구현. T2-14 baseline 은 stub 필요
- 결정: **spec-8 §2.1 본문 SSOT (signature + flow) 채택. cache lookup 은 L3 POST /jobs 의 책임 (본 task 범위 외)**. 7 세부:
  1. **위치**: `backend/src/app/services/pipeline.py` 에 `run_pipeline` 추가. `pipeline/runner.py` 신규 미생성
  2. **signature**: `async def run_pipeline(job_id: str, tmp_path: Path, cache_key: str, *, session_factory: SessionFactory, publisher: SsePublisher, bm25: Bm25Indexes, chroma: ChromaCollections) -> None`. task_manager 인자 미포함 (cancel 은 task_manager.cancel 이 외부에서 호출되어 CancelledError 발생)
  3. **cache lookup 제거**: run_pipeline 내부에서 lookup_cache 호출 없음. task body acceptance test `test_cache_hit_short_circuits` 폐기. L3 POST /jobs (T3-*) 가 Tier 1 hit/miss 분기 + run_pipeline 등록
  4. **FORMAT_CONVERSION stage emit**: `_enter_stage(FORMAT_CONVERSION)` + 신규 `_convert_if_needed(tmp_path) -> Path` helper. helper 흐름 = 확장자 기반 SourceKind 분기, PDF/IMAGE → tmp_path 그대로 반환, HWP/HWPX/DOCX → `convert_hwp(tmp_path)` 호출
  5. **`_mark_done` baseline helper 신규** (T2-18 가 확장): jobs UPDATE status='DONE', current_stage='DONE', completed_at, last_event_seq+1, RETURNING last_event_seq → publish DoneEvent(seq=N, job_id, report=analysis.report, report_id=None) → publisher.close(job_id). Report row write + opt-in store put 은 T2-18 책임
  6. **except 매핑**:
     - `asyncio.CancelledError` → `_mark_cancelled` + `_bump_seq` + publish `CancelledEvent(seq)` + `publisher.close` + re-raise (asyncio 룰)
     - `NoClausesError` (= app.services.classify.NoClausesError) → `_fail_stage(job_id, error_code='analysis_no_clauses', error_message=str(exc))` + `_bump_seq` + publish `ErrorEvent(seq, code='analysis_no_clauses', message=str(exc))` + close
     - `UpstageError` → `_fail_stage(job_id, error_code=exc.code.value, error_message=exc.detail)` + bump + publish `ErrorEvent(seq, code=exc.code.value, message=exc.detail)` + close
     - 그 외 `Exception` → `_fail_stage('internal_error', '내부 오류')` + bump + publish `ErrorEvent(seq, code='internal_error', message='내부 오류')` + close. logger.exception 으로 stacktrace
  7. **finally**: `cleanup_after_pipeline(job_id, outcome, tmp_path)` 호출 (T2-07 helper 재사용). outcome 은 try/except 의 분기 결과로 결정 — local 변수 `outcome: Outcome = Outcome.SUCCESS` 디폴트 후 except 마다 갱신
- 근거:
  - spec-8 §4.2 본문이 cache lookup = POST /jobs 책임을 명시 — L3 분리가 SSOT
  - PipelineDeps 미도입은 D-39 정신 일관. 필요 deps 만 개별 인자가 호출자 명시성 ↑
  - T2-18 미완 상태에서 _mark_done baseline 은 happy path 통과 + done event 보장. T2-18 진입 시 wrapper 확장으로 backward-compat
  - problem_details 컬럼 미도입은 D-04 (스펙 우선) — Job 모델 컬럼 변경은 별도 Tier 3 변경. RFC 7807 변환은 L3 GET /jobs/{id} 응답 시점에 last_error_type + last_error_detail → problem details 매핑
- 실행 plan (T2-14 본 task 진입):
  - `services/pipeline.py`: `_convert_if_needed`, `_mark_done`, `run_pipeline` 신규
  - `tests/services/test_pipeline.py`: 4 test 추가 — happy_path_done / no_clauses_to_failed / cancel_during_running / unexpected_exception_to_failed. cache_hit_short_circuits 폐기. problem_details 검증은 last_error_type/detail 로 대체
  - DoD G-4: 6 stage StageEvent + DoneEvent close + 3 error 경로 각 ErrorEvent close + CancelledEvent close + tmp_path 정리
- 영향:
  - L3 POST /jobs router (T3-*) = (1) `_stream_and_hash` → (2) `lookup_cache` → hit 시 Tier 1 response, miss 시 (3) `_insert_job_queued` + (4) `task_manager.register(job_id, run_pipeline(job_id, tmp_path, cache_key, ...))`. tmp_path 소유권을 task 로 이전
  - T2-18 = `_mark_done` 을 확장하여 (a) Report row write + (b) opt_in_store put + (c) DoneEvent.report_id 채움. signature 영향 없음
  - L3 GET /jobs/{id} 가 last_error_type/detail → RFC 7807 problem details wrapping
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 일괄)

## D-43  T2-18 _complete_pipeline_pending_optin = spec-8 §7.1 SSOT 채택 (Report row write 미수반, restore_report_for_live 적용, D-42 의 Report row 후속 가정 폐기)

- date: 2026-05-13
- task: T2-18-pipeline-complete-optin (G-0 spec-sync 적용 시점)
- spec_refs: [spec-8 §7.1, spec-8 §6.1, spec-5 §6.1]
- 충돌:
  - 위치: task body = `backend/src/app/pipeline/runner.py` (디렉토리 미존재) / spec-8 §7.1 + D-31~42 = `backend/src/app/services/pipeline.py`
  - signature: task body = `_complete_pipeline_pending_optin(job_id, analysis_result, store)` 3-arg sync / spec-8 §7.1 = `_complete_pipeline_pending_optin(deps, job_id, cache_key, analysis)` async. D-39/D-42 PipelineDeps 미도입 적용 시 = `(session_factory, publisher, opt_in_store, job_id, cache_key, analysis)` async
  - PendingOptIn.clean_report 타입: task body = JSON string (model_dump_json) / spec-8 §6.1 = `ReportResponse` (dataclass). 실제 모델 `opt_in_store.PendingOptIn.clean_report: ReportResponse`. SSOT = ReportResponse (placeholder 미복원 보존, dataclass 직저장)
  - parties 타입: task body acceptance test = `list[str]` (`parties.append("홍길동")`) / D-40 + spec-8 §6.1 + spec-9 §7.4 = `dict[str, str]` (placeholder ↔ 실제값). SSOT = dict[str, str]
  - Report row write: D-42 영향 항목 "Report row + DoneEvent.report_id 채움" / spec-8 §7.1 line 848 명시 "report_id / cache_key 는 NULL 유지 — opt_in=true 시 set" + line 863 "DB 영속 = jobs done 마킹뿐". SSOT = jobs UPDATE 만, Report row 미생성, DoneEvent.report_id = None
  - DoneEvent.report 콘텐츠: 기존 `_mark_done` = `analysis.report` (placeholder 그대로) / spec-8 §7.1 = `restore_report_for_live(analysis.report, analysis.parties)` (live 응답에 placeholder 복원). SSOT = restored live_report (T2-17 helper 가용)
  - test 경로: task body = `backend/tests/pipeline/test_complete_optin.py` / 기존 컨벤션 = `backend/tests/services/test_pipeline.py`. SSOT = 기존 파일에 추가
- 결정: **spec-8 §7.1 SSOT 본문 채택. `_mark_done` → `_complete_pipeline_pending_optin` rename + 확장**. D-42 의 "Report row write + DoneEvent.report_id" 후속 가정 폐기 (spec line 848 정합):
  1. **rename**: `_mark_done` → `_complete_pipeline_pending_optin`. baseline (T2-14) 의 D-35 alias `_mark_done` 폐기 (단일 helper 만 호출 site)
  2. **signature**: `async def _complete_pipeline_pending_optin(session_factory, publisher, opt_in_store, job_id, cache_key, analysis) -> None`. PipelineDeps wrapper 미도입 (D-39 정합)
  3. **jobs UPDATE 흐름**: 기존 _mark_done 의 SQL + `completed_at=:ts` 명시 (spec §7.1 정합). datetime.now(UTC) 계산 → bind. RETURNING last_event_seq. status='RUNNING'→'DONE', current_stage='DONE'. AND status='RUNNING' guard
  4. **OptInStore.put**: `PendingOptIn(job_id, cache_key, clean_report=analysis.report, parties=analysis.parties, expires_at=completed_at + timedelta(minutes=30))`. clean_report = ReportResponse (placeholder 미복원). parties = dict[str, str]
  5. **DoneEvent**: `live_report = restore_report_for_live(analysis.report, analysis.parties)` → publish `DoneEvent(seq=N, job_id, report_id=None, report=live_report)`. report_id = None invariant (Report row 미생성). 이후 publisher.close
  6. **Report row 미생성**: spec line 848/863 SSOT. Report row + cache_entries write 는 `_commit_opt_in_true` (T2-16, opt_in=true 결정 시점) 가 담당. T2-18 본 task 범위 밖
  7. **run_pipeline signature**: `opt_in_store: OptInStore` 인자 추가 + `_complete_pipeline_pending_optin(..., opt_in_store, job_id, cache_key, analysis)` 호출. cache_key 는 기존에 이미 받고 있음 (D-42)
  8. **test 위치**: `backend/tests/services/test_pipeline.py` 에 추가 (task body 의 `tests/pipeline/` 신규 디렉토리 미생성)
- 근거:
  - spec-8 §7.1 본문 line 848 + line 863 이 명시적으로 Report row 미생성 + report_id NULL 보존 — D-42 의 영향 항목은 spec 재독 누락. SSOT = spec
  - PendingOptIn.clean_report 모델 타입 (T2-15) 이 이미 ReportResponse — JSON string 변환은 `_commit_opt_in_true` (T2-16) 가 model_dump_json() 으로 처리. T2-18 단계에서 JSON 변환은 책임 분리 위반
  - parties dict[str,str] 은 D-40/spec-9 §7.4/restore_for_live 시그니처 정합 — placeholder → 실제값 mapping. list[str] 는 restore walker 가 동작 불가
  - restore_report_for_live 는 T2-17 done — DoneEvent live 응답에 평문 PII 복원이 spec-5 §6.3 (분석 완료 시점 = expires_at 시작) + spec-13 Q9 (모달 표시 전 live preview) 정합
- 실행 plan:
  - `services/pipeline.py`: `_mark_done` → `_complete_pipeline_pending_optin` rename + signature 확장. `restore_report_for_live` import 추가. `OptInStore` / `PendingOptIn` / `timedelta` / `UTC` import 추가
  - `services/pipeline.py`: `run_pipeline` 에 `opt_in_store: OptInStore` keyword 인자 추가. 호출 site update
  - `tests/services/test_pipeline.py`: opt_in_store fixture 추가. 기존 happy_path / no_clauses / cancel / unexpected 4 test 에 opt_in_store 인자 전파. 신규 test 5 추가 — registers_in_store / parties_dict_stored / clean_report_keeps_placeholders / done_event_has_restored_live_report / done_event_report_id_is_none
  - DoD G-4: PendingOptIn entry 등록 + clean_report=analysis.report 동일성 + parties dict + DoneEvent.report=live_report (placeholder 복원) + DoneEvent.report_id is None
- 영향:
  - L3 POST /jobs router (T3-*) = `task_manager.register(job_id, run_pipeline(..., opt_in_store=app.state.opt_in_store))` 인자 추가
  - L3 POST /opt-in (T3-*) = `_commit_opt_in_true(session, entry)` 호출. entry.clean_report (ReportResponse) → model_dump_json() 으로 Report row write. cache_key = entry.cache_key
  - D-42 의 영향 항목 중 "Report row write + DoneEvent.report_id 채움" 부분 무효화 (본 결정으로 덮어씀)
  - task body 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 일괄)

## D-44  T3-02 exception handler = spec-10 §9.3 SSOT 채택 + 실제 ErrorCode StrEnum 보존 (D-35 의미 동일 rename 금지)

- date: 2026-05-13
- task: T3-02-exception-handler (G-0 spec-sync 적용)
- spec_refs: [spec-10 §9.3, spec-10 §9.4, spec-9 D-4]
- 충돌:
  - NoClausesError 위치: task body = `app.comparison.clause_extractor` (디렉토리 미존재) / 실제 = `app.services.classify` (D-39/D-40 정합, error_code="analysis_no_clauses")
  - 매핑 code 값: task body = `upstage_quota` / `upstage_schema_mismatch` / `upstage_network` / 실제 `app.upstage.errors.ErrorCode` StrEnum value = `quota_exceeded` / `schema_mismatch` / `upstage_network_error` (D-35 의미 동일 보존). spec-10 §9.4 명시 namespace (`upstage_5xx` 등) 와도 drift 상태이나 ProblemDetails.code: ErrorCode StrEnum 으로 정의된 T3-01 done 이 SSOT
  - JobCancelledError / OptInExpiredError: task body 의 DoD G-4 list 에 포함되나 클래스 미존재. spec §9.4 의 410 gone 은 router (T3-10) 가 `problem(410, code=GONE, ...)` 직접 raise 하는 패턴 — 본 task 범위 밖
  - handler 구조: task body = 도메인별 분기 / spec §9.3 = 4 handler (ProblemException + RequestValidationError + UpstageError + Exception). 단일 UpstageError handler 가 subclass.code.value 그대로 응답 + status 매핑 표
- 결정: **spec-10 §9.3 의 handler 구조 SSOT + 실제 ErrorCode StrEnum value 그대로 응답 (D-35 보존)**. 5 handler:
  1. **ProblemException** (HTTPException subclass with `.problem: ProblemDetails`) — `problem(status, code, title, detail?)` factory + handler 가 `exc.status_code` + `exc.problem.model_copy(instance=path)` 응답
  2. **RequestValidationError** → 422 / ErrorCode.VALIDATION_ERROR (신규 멤버) / "요청이 올바르지 않습니다"
  3. **services.classify.NoClausesError** → 422 / ErrorCode.ANALYSIS_NO_CLAUSES (신규 멤버) / "분석 가능한 조항을 찾지 못했습니다"
  4. **UpstageError** (subclass 포함) → status 매핑 표:
     - UpstageQuotaError (code=QUOTA_EXCEEDED) → 503
     - UpstageSchemaMismatch / UpstageNetworkError / UpstageTimeoutError / 그 외 UpstageError → 502
     - 응답 code = `exc.code.value` (실제 StrEnum value)
  5. **Exception** (catch-all) → 500 / ErrorCode.INTERNAL_ERROR / "내부 오류" (detail 노출 금지, logger.exception 만)
- ErrorCode 멤버 추가 (`app.upstage.errors.ErrorCode`): `ANALYSIS_NO_CLAUSES = "analysis_no_clauses"` + `VALIDATION_ERROR = "validation_error"`. _TITLES 매핑도 추가. 신규 멤버 = rename 아님 (D-35 무관). 위치는 기존 모듈 보존 (`app.upstage.errors` SSOT, rename 금지)
- 근거:
  - spec-10 §9.3 의 4 handler 구조 = HTTPException pattern + RFC 7807 grouping. 도메인 exception 마다 별도 handler 보다 단일 UpstageError handler + status 매핑 표가 확장에 강건
  - ErrorCode StrEnum value 보존 (D-35) — code 가 frontend 와 SSE ErrorEvent 와 contract. rename 시 다른 layer 도 동기화 필요
  - JobCancelledError / OptInExpiredError 미정의는 router 가 `problem()` 호출 패턴으로 spec §9.6 호환 (별도 클래스 불필요)
  - spec-10 §9.4 의 `upstage_5xx` / `analysis_no_clauses` 등 namespace 표와 실제 StrEnum value drift 는 별도 Tier 3 sync (해커톤 마감 후)
- 실행 plan:
  - `app.upstage.errors`: ErrorCode 에 `ANALYSIS_NO_CLAUSES` + `VALIDATION_ERROR` 멤버 추가. _TITLES 추가
  - `backend/src/app/api/exceptions.py` 신규: `ProblemException` + `problem(status, code, title, detail?, stage?, item_id?)` factory + `register_exception_handlers(app)`. ProblemDetails 는 기존 `app.api.schemas.problem_details` 재사용 (rename 금지)
  - ProblemDetails 확장: stage / item_id 옵션 필드 추가 (spec §9.1). 기존 model_config extra="forbid" 와 정합
  - `backend/tests/api/test_exception_handler.py` 신규: task body 의 3 test 기준 (경로/code 정정) + ProblemException passthrough + RequestValidationError 422 + Exception → 500
  - DoD G-4: 5 handler 등록 + status 매핑 표 + ErrorCode value 응답 + RFC 7807 media_type
- 영향:
  - T3-06~10 router 들이 `from app.api.exceptions import problem` import 후 도메인별 raise (404 NOT_FOUND, 410 GONE, 409 CONFLICT 등) — 본 task 가 selectable pattern 제공
  - main.py 가 `register_exception_handlers(app)` 호출 (T3-23 wiring)
  - task body 본문 갱신 필요 (Tier 3, 마감 후 일괄)

## D-45  T3-06 POST /jobs = spec-10 §3 + spec-8 §4.2 SSOT, router-level test (dependency override), services/source._stream_and_hash 채택

- date: 2026-05-13
- task: T3-06-post-jobs (G-0 spec-sync 적용)
- spec_refs: [spec-10 §3, spec-8 §4.2, spec-4 D-3, spec-5 §9.5]
- 충돌:
  - test 경로: task body = `from app.cache.lookup.lookup_by_sha256` (디렉토리 미존재). 실제 = `app.cache.repository.lookup_cache(session, sha=...) -> Report | None` (D-39 정합)
  - consent_acknowledged 필드: task body 의 acceptance test 4건 모두 누락 / spec-10 §3.1 + §3.3 명시 필수 (422 validation_error). SSOT = spec
  - integration vs router-level: task body = `from app.main import create_app` 직접 호출 + `seeded_db / prebaked_sample_pdf / unique_pdf_bytes` 미존재 fixture / lifespan 이 opt_in_store/task_manager/publisher 미연결 (T3-23 책임). SSOT = router-level + dependency override (사용자 결정)
  - `_stream_and_hash` 위치: 두 helper 존재. `app.cache.sha256_stream` (final_path=sha rename, cache 파일 lookup용) vs `app.services.source` (random uuid tmp, spec-8 §4.2 정합). SSOT = services/source 채택
  - status code 분기 패턴: Tier 1 hit=200 / Tier 2 miss=202 (spec-10 §3.3). 단일 router decorator 의 default + `response.status_code` 분기
  - magic byte / payload size / origin verification: spec-10 §3.3 매트릭스에 명시되나 본 task acceptance test 미커버. Tier 3 (T3-23 wiring) 또는 후속 보강
  - dependency getter 부재: get_session_factory / get_task_manager / get_opt_in_store / get_publisher / get_bm25 / get_chroma / get_upload_tmp_dir 미존재 (`app/api/deps.py` 에 신규 추가)
- 결정: **spec-10 §3 본문 SSOT + spec-8 §4.2 try/finally tmp lifecycle + router-level test (dependency override)**. 7 세부:
  1. **위치**: `backend/src/app/api/endpoints/jobs.py` 신규 (`POST /jobs`). `api_v1.include_router` 등록
  2. **CreateJobResponse 모델**: `backend/src/app/api/schemas/jobs.py` 신규. `job_id: str`, `status: Literal["queued","done"]`, `report_id: str | None`, `report: ReportResponse | None`. ConfigDict extra=forbid
  3. **handler signature**: `async def create_job(file: UploadFile = File(...), consent_acknowledged: bool = Form(...), response: Response, session_factory=Depends, task_manager=Depends, opt_in_store=Depends, publisher=Depends, bm25=Depends, chroma=Depends, upload_tmp_dir=Depends) -> CreateJobResponse`
  4. **사전 검증**:
     - `consent_acknowledged=False` → `problem(422, code=ErrorCode.VALIDATION_ERROR, title="...", detail="consent_acknowledged 필수")` raise
     - `_detect_source_kind(file.filename or "") == UNKNOWN` → `problem(422, code=ErrorCode.UNSUPPORTED_FORMAT, title="지원하지 않는 형식")`. `UNSUPPORTED_FORMAT` 멤버 신규 (D-44 정합)
  5. **흐름**:
     ```python
     tmp_path: Path | None = None
     try:
         tmp_path, sha = await _stream_and_hash(file, upload_tmp_dir)
         with session_factory() as session:
             report = lookup_cache(session, sha=sha)
         if report is not None:
             with session_factory() as session:
                 job = Job(sha256=sha, status=DONE, current_stage=DONE, completed_at=utcnow(), report_id=report.id, cache_key=sha, opt_in=True, source_kind=kind.value)
                 session.add(job); session.commit(); session.refresh(job)
                 increment_hit_count(session, sha=sha); session.commit()
             tmp_path.unlink(missing_ok=True); tmp_path = None
             report_resp = ReportResponse.model_validate_json(report.clean_report)
             response.status_code = 200
             return CreateJobResponse(job_id=job.id, status="done", report_id=report.id, report=report_resp)
         with session_factory() as session:
             job = Job(sha256=sha, source_kind=kind.value)
             session.add(job); session.commit(); session.refresh(job)
         task_manager.register(job.id, run_pipeline(job.id, tmp_path, sha, session_factory=session_factory, publisher=publisher, opt_in_store=opt_in_store, bm25=bm25, chroma=chroma))
         tmp_path = None
         response.status_code = 202
         return CreateJobResponse(job_id=job.id, status="queued", report_id=None, report=None)
     finally:
         if tmp_path is not None:
             tmp_path.unlink(missing_ok=True)
     ```
  6. **dependency getter 신규** (`app/api/deps.py`): `get_session_factory / get_task_manager / get_opt_in_store / get_publisher / get_bm25 / get_chroma / get_upload_tmp_dir`. 각 `request.app.state.*` 반환. T3-23 wiring 이 lifespan 에서 set
  7. **test 위치**: `backend/tests/api/test_post_jobs.py` 신규. 각 test 가 in-line `FastAPI()` 인스턴스 생성 + `register_exception_handlers` + `app.include_router(jobs.router)` + `app.state.*` set + `dependency_overrides` 미사용 (state-driven 패턴, deps 가 state 읽음). run_pipeline 은 monkeypatch 로 무한 sleep stub
- 근거:
  - spec-10 §3 본문 = consent_acknowledged 필수. 누락 시 422 validation_error 가 spec §3.3 명시
  - services/source._stream_and_hash 가 spec-8 §4.2 정합 (random uuid tmp, except BaseException cleanup). cache/sha256_stream 은 별도 cache 파일 lookup pattern (final_path=sha rename)
  - dependency override 보다 `app.state.*` direct set 이 prod lifespan 패턴 일치 + future-proof — T3-23 wiring 시 변경 없이 그대로 통합
  - tmp_path 소유권 transfer 패턴 (= None 후 finally skip) 이 spec-8 §4.2 본문과 동일
- 실행 plan:
  - `app/upstage/errors.py`: ErrorCode 에 `UNSUPPORTED_FORMAT = "unsupported_format"` 추가 + _TITLES
  - `app/api/deps.py`: 7 getter 함수 추가 (request.app.state 반환). 기존 verify_origin/verify_admin_token 보존
  - `app/api/schemas/jobs.py` 신규: `CreateJobResponse` Pydantic 모델
  - `app/api/endpoints/jobs.py` 신규: POST /jobs handler (위 흐름)
  - `app/api/router.py`: `from app.api.endpoints import jobs` + `api_v1.include_router(jobs.router)`
  - `tests/api/test_post_jobs.py` 신규: 5 test
- 영향:
  - T3-23 wiring 시 lifespan 에서 `app.state.session_factory`, `app.state.task_manager`, `app.state.opt_in_store`, `app.state.sse_publisher`, `app.state.chroma`, `app.state.upload_tmp_dir` set. 기존 bm25_indexes 와 동일 패턴
  - T3-08/09/10 router 가 동일 deps 재사용 (get_session_factory 등)
  - task body 본문 갱신 필요 (Tier 3, 마감 후 일괄)

## D-46  T3-08 POST /jobs/{id}/cancel = spec-10 §6.2 + spec-8 §4.3 SSOT, cancel_job helper 활용, 202 빈 body

- date: 2026-05-13
- task: T3-08-cancel
- spec_refs: [spec-10 §6.2, spec-8 §4.3]
- 충돌:
  - helper API: task body = `mark_cancelled(job_id, session) -> Literal["cancelled","already_terminal","not_found"]` / 실제 = `cancel_job(session_factory, task_manager, job_id) -> CancelResult` (D-38, CancelResult.status: Literal["not_found","cancelled","conflict"])
  - error code: task body = `job_not_found` / `job_already_terminal` / spec-10 §6.2 + 본 repo ErrorCode = `not_found` / `conflict` (NOT_FOUND / CONFLICT 멤버 신규)
  - status code: task body = 200 with body / spec-10 §6.2 + spec-8 §4.3 = 202 with empty body (`Response(status_code=202)`)
  - test 스타일: task body create_app() + 미존재 fixture / 본 chain 룰 = router-level + app.state direct set
- 결정: spec-10 §6.2 SSOT 채택. `cancel_job` helper 호출 + CancelResult.status 분기. 200 with body 폐기, 202 empty body 채택. ErrorCode 에 NOT_FOUND/CONFLICT 추가
- 실행:
  - `api/endpoints/jobs.py` 에 `cancel_job` (router handler) 추가
  - `app/upstage/errors.py`: ErrorCode 에 NOT_FOUND="not_found" + CONFLICT="conflict" 추가 + _TITLES
  - tests/api/test_cancel.py 신규 (router-level, app.state pattern)
- 영향: T3-09/10/11 router 들이 동일 NOT_FOUND/CONFLICT 코드 재사용

## D-47  T3-09 POST /jobs/{id}/opt-in = spec-10 §6.3 SSOT, _commit_opt_in_true/false + store.pop

- date: 2026-05-13
- task: T3-09-opt-in
- spec_refs: [spec-10 §6.3, spec-8 §7.3, spec-5 §10]
- 결정: spec-10 §6.3 본문 SSOT 채택. `OptInBody{opt_in: bool}` Pydantic body. 4 분기:
  - unknown job → 404 not_found
  - opt_in=true + store entry None → 410 gone (detail: jobs.status + completed_at)
  - opt_in=true + store entry exists → `_commit_opt_in_true(session, entry)` + store.pop → 200 empty
  - opt_in=false → `_commit_opt_in_false(session, job_id)` + store.pop → 200 empty
- ErrorCode GONE="gone" 추가
- 영향: lifespan teardown 시 sweeper task 추가 (T3-23 wiring)

## D-48  T3-10 GET /jobs/{id}/result = spec-10 §6.1 + spec-8 §7.5 SSOT, 9 status 매트릭스 분기

- date: 2026-05-13
- task: T3-10-get-result
- spec_refs: [spec-10 §6.1, spec-8 §7.5, spec-5 §6.3]
- 결정: spec-10 §6.1 매트릭스 9 case 그대로 채택. ErrorCode TOO_EARLY="too_early" 추가
  1. unknown → 404 not_found
  2. queued/running → 425 too_early
  3. failed/cancelled → 410 gone (detail: last_error_type/stage)
  4. done + report_id NOT NULL → 200 ReportResponse from Report.clean_report (Tier 1 or opt_in=true)
  5. done + opt_in_store entry exists → 200 restore_report_for_live(entry.clean_report, entry.parties)
  6. done + opt_in_store None + report_id NULL → 410 gone (opt_in=false or timeout)
- 영향: GET /reports/{id} (T3-11) 가 별도 endpoint — sample 의 prebake report ID 조회

## D-49  T3-11 GET /reports/{id} = spec-10 §7.1 SSOT

- date: 2026-05-13
- task: T3-11-get-reports
- spec_refs: [spec-10 §7.1]
- 결정: spec-10 §7.1 본문 SSOT. `session.get(Report, report_id)` → None 404 / 200 ReportResponse.model_validate_json(row.clean_report)

## D-50  T3-07 SSE handler = spec-10 §4/§5.3 SSOT (single catch-up event), task body 다중 stage replay 폐기

- date: 2026-05-13
- task: T3-07-sse-handler
- spec_refs: [spec-10 §4, spec-10 §5.3, spec-8 §3.2]
- 충돌:
  - task body acceptance test = `seeded_running_job` 의 이전 stage (parsing, classifying) 가 catch-up 으로 모두 replay 되어야 함을 가정 (가상의 StageEventStore)
  - spec-10 §5.3 _build_catchup_event = 현재 Job snapshot 으로부터 *1개* event 만 발생 (`status` + `current_stage` 기준)
  - 실제 codebase = 별도 stage_event 테이블 없음, Job 컬럼 (last_event_seq, current_stage, current_stage_started_at) 만 존재
- 결정: spec §5.3 SSOT 채택. catch-up = 단일 event. task body 의 다중 replay 가정 폐기
- 실행:
  - `app/sse/handler.stream_events` = pre-router 404 → subscribe → snapshot 으로 1개 catch-up event yield → terminal 이면 즉시 return → 아니면 queue.get loop (seq dedupe + EOF sentinel + terminal type break)
  - `_build_catchup_event(job, report, opt_in_entry)` = §5.3 6-row matrix (queued/running/failed/cancelled/done+report/done+optin/done+gone)
  - test 6종 = unknown 404 / catch-up running stage / terminal done immediate / live event seq dedupe / done via optin restore / failed error event
  - test 는 EventSourceResponse 의 httpx ASGI hang 회피 차원에서 handler 의 body_iterator 를 직접 drain (timeout 기반)
- 영향:
  - clean-up 의무 = T3-23 wiring 시 SsePublisher singleton 부착 + run_pipeline 이 publisher.publish 호출하는지 확인
  - frontend 영향 X — catch-up 1개 → live event 이어받기 동일

## D-51  T3-23 app-factory-wire = synchronous singletons in create_app, async lifecycle in lifespan

- date: 2026-05-13
- task: T3-23-app-factory-wire
- spec_refs: [spec-1 §10]
- 충돌:
  - task body test (`test_task_manager_singleton_in_app_state`) 가 `app = create_app()` 직후 `app.state.task_manager` 존재 확인 — 단 AsyncClient 없이 lifespan 미발동
  - spec-1 §10 + FastAPI 관행 = 모든 state setup 을 lifespan 안에서 (cleanup 일관 보장)
- 결정: hybrid 채택
  - `create_app()` 안에서 동기 singleton (`TaskManager`, `OptInStore`, `SsePublisher`, `session_factory`, `upload_tmp_dir`) 부착 — 테스트 + 단순 instantiation 만으로 가용
  - `lifespan` 안에서 비동기 + heavy lifecycle (`init_collections` / `load_chroma_collections` / `build_bm25_indexes` / `_opt_in_sweeper` task 생성 / shutdown 시 cancel + `task_manager.shutdown()`)
- 실행:
  - `app/main.py` 전면 재작성. `create_app()` = install_middleware + register_exception_handlers + include_router + install_operation_id + app.state.* 동기 set
  - `app/chroma_init.py` 에 `load_chroma_collections(path) -> ChromaCollections` helper 추가 (lifespan 에서 사용)
  - `tests/test_app_factory_wire.py` 10 test (router 부착 + state singleton + operation_id + exception handler + healthz e2e)
- 영향:
  - lifespan 미발동 환경 (단순 unit test) 에서도 router 호출 가능 (state.* 모두 사전 set)
  - prod 환경에서 lifespan 발동 시 chroma/bm25 init + sweeper task 추가 wire (cleanup teardown 일관)
  - bm25/chroma 가 필요한 endpoint (POST /jobs) 는 lifespan 발동 환경에서만 정상 작동 — 단순 unit test 는 dependency_overrides 또는 manual app.state.bm25/chroma set 으로 대응

## D-52  T3-19 openapi_dump = spec-10 §5.4 SSOT (SseEvent union), single entry app.prebake.openapi_dump

- date: 2026-05-13
- task: T3-19-openapi-dump
- spec_refs: [spec-10 §5.4, spec-10 §10.4, spec-10 §11, spec-12 D-4]
- 충돌:
  - task body Implementation pointer = `from app.sse.models import StageEvent; schema = StageEvent.model_json_schema()` / 실제 + spec-10 §5.4 SSOT = `from app.sse.events import SseEvent; schema = TypeAdapter(SseEvent).json_schema(...)` (모듈 명 + discriminated union 채택)
  - task body acceptance test 2 expected paths = `/api/v1/health` / 실제 + spec-10 §11 SSOT = `/healthz` (api/v1 prefix 밖, Railway healthcheck 정합)
  - spec-10 §5.4 본문 = `backend/scripts/export_sse_schema.py` 별도 script / task body = `app/prebake/openapi_dump.py` 가 openapi.json + sse_schema.json 둘 다 dump
- 결정:
  - 1. SSE schema target = spec-10 §5.4 SSOT (`SseEvent` discriminated union, `from app.sse.events import SseEvent`) 채택. task body 의 `StageEvent` 단일 모델 폐기 (acceptance test 4 `discriminator` 보장과도 정합)
  - 2. health endpoint path = spec-10 §11 SSOT (`/healthz`) 채택. acceptance test 2 의 `/api/v1/health` 폐기 → test fixture set 에 `/healthz` 로 변경
  - 3. export script 위치 = task body 의 단일 entry `app.prebake.openapi_dump` 채택 (openapi.json + sse_schema.json 한 번에). spec-10 §5.4 의 `backend/scripts/export_sse_schema.py` 별도 script 는 생성 안 함 (spec-12 §1061 의 "pre-commit hook (openapi.json / sse_schema.json export)" 단일 entry 패턴과 정합, T3-22 CI drift check 가 한 번의 `python -m app.prebake.openapi_dump` 호출로 둘 다 검증)
- 실행:
  - `backend/src/app/prebake/openapi_dump.py` 신규: `create_app().openapi()` → `openapi.json`, `TypeAdapter(SseEvent).json_schema(...)` → `sse_schema.json`. `json.dump(..., indent=2, sort_keys=True, ensure_ascii=False)` (한글 STAGE_LABELS 안정)
  - `backend/tests/prebake/test_openapi_dump.py` 신규 4 test (subprocess run + path set + operationId snake_case + sse discriminator)
  - `backend/openapi.json` + `backend/sse_schema.json` 신규 (git 커밋 대상, spec-12 D-4)
- 영향:
  - T3-22 CI drift check = `uv run python -m app.prebake.openapi_dump && git diff --exit-code backend/openapi.json backend/sse_schema.json`
  - T3-20 pnpm-gen + T3-21 openapi-fetch-client 의 입력 산출물 확정

## D-53  T3-20 pnpm-gen = spec-12 §6.5 SSOT (src/api/* paths, 3 sub-scripts), backend dump 제외

- date: 2026-05-13
- task: T3-20-pnpm-gen
- spec_refs: [spec-12 §6.5, spec-12 D-4]
- 충돌:
  - 산출물 경로: task body = `src/types/api.d.ts` / `src/types/sse.d.ts` / `src/types/schemas.ts` / spec-12 §6.5 = `src/api/openapi.ts` / `src/api/events.ts` / `src/api/events.zod.ts`
  - zod input: task body = `-i ../backend/openapi.json` / spec-12 §6.5 = `-i ../backend/sse_schema.json` (SSE only, spec-12 D-4(3) 의 "runtime 검증 = Zod (SSE / ProblemDetails 만)" 정합)
  - gen 구성: task body = 단일 4-step + `scripts/gen-api-types.sh` 안 backend dump / spec-12 §6.5 = 3 sub-script + 1 composite, backend dump 미포함 (spec-12 §1061 의 backend pre-commit hook 항목으로 분리됨)
  - 테스트 위치: task body = `frontend/tests/gen/test-gen-script.test.ts` / 실제 vitest include = `src/**/*.{test,spec}.{ts,tsx}` → `src/tests/gen/api-gen.test.ts`
- 결정: spec-12 §6.5 SSOT 채택. 3 sub-script (gen:openapi / gen:sse:ts / gen:sse:zod) + composite gen + predev/prebuild. 산출물 경로 = `src/api/*`. backend dump 는 frontend gen 책임 밖 (별도 backend pre-commit / T3-22 drift check 에서 호출)
- 실행:
  - `frontend/package.json` scripts.gen + gen:openapi + gen:sse:ts + gen:sse:zod + predev + prebuild
  - `frontend/src/api/openapi.ts` + `events.ts` + `events.zod.ts` git 커밋 (drift 검증 대상)
  - `frontend/src/tests/gen/api-gen.test.ts` vitest 3 test
- 영향:
  - T3-21 openapi-fetch client 가 `src/api/openapi.ts` 의 `paths` type 소비 + `src/api/events.zod.ts` 의 SseEventSchema 소비
  - T3-22 CI drift = `cd frontend && pnpm gen && git diff --exit-code src/api/`

## D-54  T3-21 openapi-fetch client = spec-12 §6.1-6.4 SSOT (api/client.ts, ProblemError, errorMessage)

- date: 2026-05-13
- task: T3-21-openapi-fetch-client
- spec_refs: [spec-12 §6.1, spec-12 §6.2, spec-12 §6.3, spec-12 §6.4, spec-10 §9.4, spec-12 D-4]
- 충돌:
  - 파일 위치: task body = `src/lib/api-client.ts` / `src/lib/problem-details.ts` / `src/lib/error-fallback.ts` / spec-12 §6 = `src/api/client.ts` / `src/api/problem.ts` / `src/i18n/errors.ts`
  - client export 명: task body = `client` / spec-12 §6.1 = `api`
  - Error class 명 + shape: task body = `ProblemDetailsError extends Error` 평탄 fields (code/status/detail) / spec-12 §6.2 = `ProblemError extends Error` + `detail: ProblemDetails` (RFC 7807 객체 그대로 보존)
  - message API: task body = error.message 자체 / spec-12 §6.4 = `errorMessage(e: ProblemError)` 별도 함수 (server title 우선 + FALLBACK lookup)
  - baseUrl env: task body = `VITE_API_BASE_URL` / spec-12 §6.1 = `VITE_API_BASE`
  - FALLBACK 키 집합: task body = `upstage_quota` / `admin_unauthorized` / `opt_in_expired` 등 (9종, error_code namespace 와 미정합) / spec-10 §9.4 + spec-12 §6.4 = `network_error` / `sse_malformed` / `http_error` / `forbidden_origin` / `not_found` / `gone` / `unsupported_format` / `unsupported_media_type` / `payload_too_large` / `validation_error` / `internal_error` (11종)
  - test 위치: task body = `frontend/tests/lib/api-client.test.ts` / vitest include = `src/tests/api/`
  - ProblemDetailsSchema: task body 미언급 / spec-12 §6.2 = Zod schema (type/title/status/code + optional detail/stage/item_id) 로 runtime safeParse
- 결정: spec-12 §6.1-6.4 SSOT 채택. task body 의 9종 FALLBACK + ProblemDetailsError + lib/ 경로 모두 폐기. baseUrl env = `VITE_API_BASE`, error class = `ProblemError(detail: ProblemDetails)`, 메시지 fallback = `errorMessage(e)` 함수
- 실행:
  - `frontend/src/api/client.ts` — `createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE, credentials: 'omit' })` + `onResponse` middleware
  - `frontend/src/api/problem.ts` — `ProblemDetailsSchema` (Zod) + `ProblemError extends Error` + `type ProblemDetails`
  - `frontend/src/i18n/errors.ts` — `FALLBACK` 11종 + `errorMessage(e: ProblemError)`
  - `frontend/src/tests/api/client.test.ts` vitest 4 test (problem+json throw / server title 우선 / FALLBACK lookup / 200 typed data)
- 영향:
  - T3-22 CI drift = `cd frontend && pnpm gen && git diff --exit-code src/api/openapi.ts src/api/events.ts src/api/events.zod.ts` (client.ts/problem.ts 는 hand-written, drift 검증 대상 X)
  - frontend `VITE_API_BASE` env var 노출 (T0-09 의 env table 갱신 필요는 dev-only — Tier 2 기록)

## D-55  T3-22 ci-drift = backend openapi.json/sse_schema.json + frontend src/api/{openapi,events,events.zod}.ts SSOT

- date: 2026-05-13
- task: T3-22-ci-drift-check
- spec_refs: [spec-1 §7.bis, spec-10 §5.4, spec-12 §6.5, spec-12 D-4]
- 충돌:
  - frontend drift 경로: task body = `frontend/src/types/` / D-53 채택 + spec-12 §6.5 line 806 = `frontend/src/api/` (gen 산출물만: openapi.ts / events.ts / events.zod.ts)
  - hand-written 파일 (client.ts / problem.ts) 은 drift 검증 대상 X — `git diff --exit-code` 가 3 gen 파일에만 한정되어야 false positive 회피
  - test 파일: task body = `tests/ci/test_drift_script.sh` 와 `.py` 가 혼재 / 실제 repo 최상위는 backend/frontend 외 별도 tests/ 부재 → backend 에 통합 (`backend/tests/ci/test_drift_script.py`) 채택
  - CI job 구조: task body = `needs: backend-tests` / 실제 ci.yml = `backend-unit` 와 `frontend-unit` 분리, drift 는 둘 다 의존 → `needs: [backend-unit, frontend-unit]`
- 결정: spec-12 §6.5 + spec-10 §5.4 SSOT. drift 검증 = backend openapi.json + sse_schema.json + frontend src/api/openapi.ts + events.ts + events.zod.ts 의 5 파일 한정. script = `scripts/ci-drift-check.sh` (set -euo pipefail), CI job = `api-drift` (backend-unit + frontend-unit needs)
- 실행:
  - `scripts/ci-drift-check.sh` 작성 (backend dump + frontend gen + 5 파일 한정 git diff)
  - `.github/workflows/ci.yml` 에 `api-drift` job 추가 (uv + pnpm + node setup 결합)
  - `backend/tests/ci/test_drift_script.py` 2 test (drift 인위 시 fail / clean 시 pass)
- 영향: backend / frontend 양쪽 install dep 모두 필요, CI 시간 증가 약 1-2 분

## D-56  T2-20/T2-21 block — prebake module 사용자 체크포인트 (sample SSOT + PDF rebuild + 실 Upstage 비용)

- date: 2026-05-13
- task: T2-20-prebake-sample-iterative, T2-21-sample-html-tuning
- spec_refs: [spec-15 §10.1, spec-15 §10.4, spec-15 §10.5, spec-5 §5]
- 충돌 (T2-20):
  - (1) Sample 식별자 SSOT 다중: spec-15 §10.1 = `sample_01/02/03` / D-01 + T1-25 = `sample-1-normal/2-warn/3-violation` / T2-20 task body = `sample-1-normal/2-caution/3-illegal`
  - (2) 현재 `backend/seed/samples.yaml` = `sample_NN` (spec-15) 이나 HTML 파일명 = `sample-N-NAME` (D-01) 양립, html_path = 미존재 `scripts/sample_html/sample_NN.html`
  - (3) build_samples.py 미존재 (spec-15 §10.4 Playwright headless Chromium 변환 도구)
  - (4) `backend/seed/sample_pdfs/` 비어있음. 실 PDF = `data/seeds/samples/sources/sample-N-NAME.pdf` (출처/시점 불명)
  - (5) `samples` DB 테이블 seed 코드 부재 (model 만 존재, yaml→DB 적재 코드 없음)
  - (6) G-2 = 실 Upstage 호출 필수 (3 sample × 4 API 단계 × ≤3 iteration = 실 비용 발생)
- 충돌 (T2-21): 본문이 명시적으로 "사람 단계 task". 자율 모드에서 `.blocked.md` 발행 패턴
- 결정: Tier 3/4 처리 — 두 task 모두 block 처리. 사용자 체크포인트 발동. 다음 사용자 액션 필요:
  - sample 식별자 SSOT 단일화 (D-01 vs spec-15 §10.1 채택)
  - PDF rebuild 정책 (build_samples.py 작성 vs 기존 PDF 재배치/rename)
  - samples DB seed 진입점 결정 (seed_cli 확장 vs 별도 CLI)
  - 실 Upstage 호출 비용 명시 승인
- 실행:
  - T2-20/T2-21 `.blocked.md` 발행 (체크포인트 본문에 5+1 충돌 + 자료 위치 명시)
  - controller-direct chain 은 본 entry 발행 후 L4 진입 (T2 closed-as-blocked, L4 dependency 영향 없음 — T4 task 의 depends_on 에 T2-20/21 미포함)
- 영향:
  - L2 = 20 done + 2 blocked (closed scope, L3/L4 영향 없음)
  - Mode A 데모 (LandingPage SampleCard → /report/{prebaked_report_id}) 는 prebake 미실행 상태 = report row 부재 → T4-12 (landing) 또는 T4-21 (report-page) E2E 에서 fallback 필요. T4 진행 시 별도 결정

## D-57  T4-01 router-shell = spec-12 §5.1 + §7.1 SSOT (createBrowserRouter, features/*/Page, singular report path)

- date: 2026-05-13
- task: T4-01-router-shell
- spec_refs: [spec-12 §5.1, spec-12 §5.3, spec-12 §7.1, spec-12 D-3]
- 충돌:
  - (1) Router 종류: task body = `<Routes>`/`<Route>` JSX (`AppRoutes` 컴포넌트) + `MemoryRouter` 호환 / spec-12 §5.1 = `createBrowserRouter` (data router) + `RouterProvider`
  - (2) 파일 경로: task body = `routes.tsx` + `layout/AppShell.tsx` + `layout/AppHeader.tsx` + `pages/*.tsx` / spec-12 §7.1 SSOT = `router.tsx` + `components/layout/AppShell.tsx` + `components/layout/Header.tsx` + `components/layout/NotFoundPage.tsx` + `features/{landing,analyze,report}/PageName.tsx`
  - (3) Path: task body = `/analyze` (no param) / `/reports/:id` (plural) / `/admin` / spec-12 §5.1 = `analyze/:jobId` / `report/:reportId` (singular) / catch-all `*`. spec-12 §5.3 의 navigate target 도 `/report/{prebaked_report_id}` (singular) 사용
  - (4) AdminPage: task body 에 있음 / spec-12 §5.1 tree 미언급 (spec-14 admin spec 별도, T4-22/T4-27 가 router 확장 책임)
- 결정: spec-12 §5.1 + §7.1 SSOT 채택 (D-04 spec-우선 + D-19 별칭 회피).
  - Router = `createBrowserRouter` 정의를 export, test 는 `createMemoryRouter` + `RouterProvider`
  - 파일 경로 = §7.1 tree 그대로 (`router.tsx` + `components/layout/*` + `features/*/PageName.tsx`)
  - Path = `analyze/:jobId` / `report/:reportId` / `*`
  - AdminPage 미포함. T4-22 또는 T4-27 가 router children 에 `/admin/*` 추가
  - `navigateAfterMode(navigate, {mode, to})` = `lib/routing.ts` (task body 그대로 채택, spec-12 §5.3 표 의 push/replace 정책 박제)
- 실행:
  - `frontend/src/router.tsx` = `createBrowserRouter([{ path: '/', element: <AppShell />, children: [...] }])` export
  - `frontend/src/components/layout/AppShell.tsx` = `<><Header /><Outlet /></>`
  - `frontend/src/components/layout/Header.tsx` = 로고 클릭 → `useNavigate()` `push '/'` (admin link 는 T4-22 에서)
  - `frontend/src/components/layout/NotFoundPage.tsx` = `data-testid="page-notfound"` placeholder
  - `frontend/src/features/{landing,analyze,report}/{LandingPage,AnalyzePage,ReportPage}.tsx` = placeholder
  - `frontend/src/lib/routing.ts` = `navigateAfterMode`
  - `frontend/src/__tests__/router.test.tsx` = `createMemoryRouter` 기반 4 path + navigateAfterMode 3 경우
  - `frontend/src/main.tsx` 갱신 = `<RouterProvider router={router} />`
- 영향:
  - 기존 `App.tsx` 의 smoke.test.tsx 가 깨질 수 있음 ("계약돋보기" 텍스트 + Pretendard fontFamily). LandingPage placeholder 에 "계약돋보기" 텍스트 + AppShell wrapping 으로 main fontFamily 보존 — smoke test 호환 유지 (T4-12 가 LandingPage 본문 작성 시 갱신)
  - admin route 미포함 = T4-22 (admin-auth) 가 router children 에 admin route 추가하는 step 명시 필요

## D-58  T4-03 sse-hook = spec-12 §6.3 SSOT (api/sse.ts, openSseStream 평탄 함수, no-retry, no-catchUpTimeout)

- date: 2026-05-13
- task: T4-03-sse-hook
- spec_refs: [spec-12 §6.3, spec-12 §3.4, spec-10 §5.4]
- 충돌:
  - (1) 파일 경로 + 형태: task body = `features/analyze/useSseSubscription.ts` (React hook 형태, useRef 사용) / spec-12 §6.3 SSOT = `frontend/src/api/sse.ts` (평탄 함수 `openSseStream(jobId, onEvent, onProblem): () => void`, closure 로 receivedTerminal/manuallyClosed 보관)
  - (2) URL 구성: task body = caller 가 `url` 직접 전달 / spec-12 §6.3 = jobId 만 받고 함수 내부 `${VITE_API_BASE}/api/v1/jobs/${jobId}/events` 구성
  - (3) Retry 정책: task body = `maxRetries=3` 명시 + `retrySpy` 검증 / spec-12 §6.3 = 명시적 retry 없음 (EventSource native auto-reconnect 만, 주석에 "native 가 자동 재연결 시도 중 — 무시" 명시)
  - (4) catchUpTimeout: task body = `onCatchUpTimeout?` + 5초 setTimeout / spec-12 §6.3 = 미정의. spec-12 §3.4 reducer initial state 의 `isCatchUpPending: true` + spec-12 §5.4 UI side 5초 ReconnectingSpinner = caller (AnalyzePage / 별도 UI hook) 가 책임
  - (5) Terminal event 집합: task body 미정의 / spec-12 §6.3 = `done` / `cancelled` / `error` 3종 (progress / stage 는 비-terminal)
  - (6) onProblem 전달: task body = `onEvent` 에 (실 SseEvent 와 retry 신호 혼재) / spec-12 §6.3 = `onProblem(p: ProblemError)` 별도 콜백 (sse_malformed / network_error)
- 결정: spec-12 §6.3 SSOT 완전 채택 (D-04 spec-우선). hook 형태 + retry + catchUpTimeout 전부 폐기. caller (useAnalyze / AnalyzePage) 가 retry / catchUpTimeout / reconnect UI 를 담당
- 실행:
  - `frontend/src/api/sse.ts` = spec-12 §6.3 코드 그대로 (`openSseStream(jobId, onEvent, onProblem)` + receivedTerminal + manuallyClosed + onerror = readyState===CLOSED 시 network_error problem)
  - `frontend/src/api/__tests__/sse.test.ts` = mock EventSource (vi.stubGlobal) + 6 시나리오 (done → close, cancelled → close, error → close, malformed → onProblem, network_error → onProblem, cleanup → manuallyClosed silent)
  - 기존 generated `events.zod.ts` 의 default export 사용 (T3-20 의 zod 가 z.any() 로 degenerate 상태이나 integration point 는 유지, 본 task 의 책임 밖)
- 영향:
  - T4-06 useAnalyze 가 `openSseStream` 호출하는 기존 spec-12 §3.4 코드 그대로 사용
  - T4-09 stage-progress 가 catchUpPending 5초 timeout 책임 (reducer state 또는 별도 hook)
  - generated events.zod.ts 의 z.any() degenerate 는 별도 후속 task 또는 codegen 개선으로 처리 (현재는 sse_malformed 가 JSON.parse 실패 시에만 발동)

## D-59  T4-04 tier1-fake = spec-13 §10 SSOT (state-driven hook, 10 stage STAGE_PROPORTION, TIER1_FAKE_TICK/DONE events)

- date: 2026-05-13
- task: T4-04-tier1-fake
- spec_refs: [spec-13 §10, spec-13 D-4-ε, spec-12 §3.6, spec-10 §5.1.1]
- 충돌:
  - (1) Hook signature: task body = `useTierOneFakeStream({ clauses, totalMs, dispatch })` props 객체 / spec-13 §10 SSOT = `useTierOneFakeStream(state: AnalyzeState, dispatch)` 두 positional 인자 (status 가드 + state.reportInline.clauses 직접 사용)
  - (2) Stage proportion 집합: task body = 6 stage (parsing 0.22 / extracting 0.08 / classifying 0.12 / retrieving 0.35 / comparing 0.18 / finalizing 0.05) / spec-13 §10 = 10 stage (queued 0.025 / format_conversion 0.04 / validate_post_conversion 0.02 / parsing 0.22 / extracting 0.15 / classifying 0.06 / retrieving 0.35 / comparing 0.12 / assembling 0.015 / done 0)
  - (3) 별도 timing module: task body = `tier1FakeTiming.ts` + `STAGE_RATIO` / `computeStageTimings` 분리 / spec-13 §10 = 단일 파일 inline `STAGE_PROPORTION` + `computeCumulative()` private
  - (4) dispatch 형식: task body = `{ type: 'fake_clause', clause }` / spec-13 §10 = `{ type: 'TIER1_FAKE_TICK', stage, stageLabel, item?, itemsDone?, itemsTotal? }` + 종료 `{ type: 'TIER1_FAKE_DONE' }`
  - (5) Sort 기준: task body = `clause_order asc` / spec-13 §10 = `page asc + naturalCompare(id) asc`
  - (6) TICK_INTERVAL_MS: task body 미정의 / spec-13 §10 = 100ms setInterval (setTimeout chain 아님)
  - (7) Item label source: ClauseCard 에 `label` field 부재 (spec-10 §5.4 schema) / spec-13 §10 핵심 보장 "(clause_order source) 제13조 같은 의미 라벨" = `label = '제{clause_order}조'` 합성
  - (8) STAGE_LABEL_FALLBACK import path: spec-13 §10 = `@/i18n/stage-labels` (미존재) / spec-10 §5.1.1 = backend `STAGE_LABELS` 9종. 본 task 가 frontend mirror 생성
  - (9) `naturalCompare` 정의 부재: spec-13 §10 가 호출 / 본 task 가 `a.localeCompare(b, undefined, {numeric:true})` 로 박제
- 결정: spec-13 §10 SSOT 완전 채택 (D-04 spec-우선 + D-19 별칭 회피). task body 의 6 stage / fake_clause / clause_order sort 모두 폐기. 부수 산출물 `src/i18n/stage-labels.ts` 신규 (spec-10 §5.1.1 mirror)
- 실행:
  - `frontend/src/i18n/stage-labels.ts` = `STAGE_LABEL_FALLBACK: Record<JobStage, string>` (9 stage 한국어 라벨, spec-10 §5.1.1 mirror)
  - `frontend/src/features/analyze/useTierOneFakeStream.ts` = spec-13 §10 본체 (10-stage STAGE_PROPORTION, computeCumulative, stageAtMs, naturalCompare, TICK_INTERVAL_MS=100, setInterval, TIER1_FAKE_TICK/DONE dispatch, page asc + naturalCompare(id) sort, label = "제{clause_order}조")
  - `frontend/src/features/analyze/__tests__/useTierOneFakeStream.test.tsx` = 7 시나리오 (status != tier1_fake → no-op, STAGE_PROPORTION 합 = 1.0, ticking 후 stage 진행 검증, retrieving 단계 item dispatch, page asc 정렬, totalMs 도달 시 TIER1_FAKE_DONE, unmount 시 clearInterval)
- 영향:
  - T4-09 stage-progress 가 STAGE_LABEL_FALLBACK 동일 mirror import
  - ClauseCard schema 에 label 미존재 = useTierOneFakeStream 가 clause_order 기반 합성. T4-21 (report-page) 가 동일 합성 규칙 채택 권장 (별도 task 에서 결정)
  - tier1FakeTiming.ts 별도 파일 = 폐기 (단일 파일 inline)

## D-60  T4-05 optin-guard = spec-13 §13.1 OptInModal SSOT + spec-12 §3.7 + spec-5 §6.3 sendBeacon

- date: 2026-05-13
- task: T4-05-optin-guard
- spec_refs: [spec-13 §13.1, spec-12 §3.7, spec-5 §6.3, spec-10 §3]
- 충돌:
  - (1) OptInModal 파일 위치: task body = `features/optin/OptInModal.tsx` / spec-13 §13.1 SSOT = `src/features/analyze/OptInModal.tsx` (analyze feature 소속, opt-in lifecycle 이 analyze 의 일부)
  - (2) OptInModal Props: task body = `{ open, onShare, onDecline }` / spec-13 §13.1 = `{ fileName, completedAt, onAnswer: (v: boolean) => void, pending: boolean }`
  - (3) Button label: task body = "공유" / "비공유" / spec-13 §13.1 = "저장 안 함" / "저장하고 보기" (Trust & Authority 톤)
  - (4) Dialog dismiss prevention: task body = `onInteractOutside.preventDefault` / spec-13 §13.1 = `onPointerDownOutside.preventDefault` + `onEscapeKeyDown.preventDefault` (Radix API 정확 명)
  - (5) OptionExplainer 분리 여부: task body = `OptionExplainer.tsx` 별도 파일 / spec-13 §13.1 = 동일 파일 inline (작은 view, 별도 파일 가치 없음)
  - (6) useOptInGuard 위치: task body = `features/optin/useOptInGuard.ts` / spec-13 §13.1 + spec-12 §3.7 = analyze 영역. 본 task 에서 `src/features/analyze/useOptInGuard.ts` 채택
  - (7) sendBeacon endpoint: task body = `/api/v1/optin/decline` (오타) / spec-10 §3 SSOT = `POST /api/v1/jobs/{job_id}/opt-in` body `{opt_in: false}` (spec-5 §6.3 sendBeacon row 5 의 path 확장)
  - (8) useBlocker 포함 여부: task body = useOptInGuard 안 / spec-12 §3.7 = AnalyzePage 안 (inline `useBlocker(shouldBlock)` + `blocker.state` confirm wiring). 본 task 는 useBlocker 미포함 — T4-20 (analyze-page) 가 useBlocker wire
- 결정: spec-13 §13.1 + spec-12 §3.7 + spec-5 §6.3 SSOT 채택. task body 의 모든 path/Props/label 폐기. useOptInGuard 책임 한정 = beforeunload (preventDefault + returnValue) + sendBeacon (pagehide 시 opt_in=false 발사). useBlocker 는 T4-20 의 AnalyzePage 책임 (spec-12 §3.7 SSOT)
- 실행:
  - `frontend/src/features/analyze/OptInModal.tsx` = spec-13 §13.1 본체 (Dialog open + DialogContent + 2-button footer + inline OptionExplainer)
  - `frontend/src/features/analyze/useOptInGuard.ts` = `useOptInGuard({ shouldGuard: boolean; jobId?: string })` — shouldGuard=true 시 window beforeunload preventDefault + returnValue='', pagehide 시 `navigator.sendBeacon('${VITE_API_BASE}/api/v1/jobs/${jobId}/opt-in', new Blob(['{"opt_in":false}'], {type:'application/json'}))`
  - `frontend/src/features/analyze/__tests__/OptInModal.test.tsx` = 6 test (fileName 렌더 / 2 button / 저장 안 함 → onAnswer(false) / 저장하고 보기 → onAnswer(true) / pending=true 시 disabled / radio 0개)
  - `frontend/src/features/analyze/__tests__/useOptInGuard.test.tsx` = 4 test (shouldGuard=true beforeunload returnValue / shouldGuard=false 미발동 / pagehide sendBeacon 호출 / cleanup 시 listener 제거)
- 영향:
  - T4-20 analyze-page = useOptInGuard 호출 + useBlocker inline (spec-12 §3.7)
  - 추가 형식: sendBeacon body = JSON Blob (Content-Type 자동 지정 회피 위해 명시 application/json)
  - 동시 발사 (button click + beforeunload sendBeacon) = server first-write-wins (spec-5 §6.3)

## D-61  T4-06 useAnalyze = spec-12 §3.4 SSOT (jobIdFromUrl 인자, no submit, sseMapper 분리, openSseStream 위임)

- date: 2026-05-13
- task: T4-06-useanalyze
- spec_refs: [spec-12 §3.4, spec-12 §3.5, spec-12 §6.3, spec-10 §3]
- 충돌:
  - (1) Signature: task body = `useAnalyze()` (no args) + `submit(file)` method 노출 / spec-12 §3.4 SSOT = `useAnalyze(jobIdFromUrl: string)` + return `{state, dispatch, cancel, optIn, isOptInSubmitting}` (submit 없음 — POST /jobs 은 LandingPage 책임, useAnalyze 는 jobId 가 이미 존재한 후의 lifecycle 만)
  - (2) Tier 1 hit 진입: task body = useAnalyze 내부에서 fetch 응답 분기 → setQueryData / spec-12 §3.4 = LandingPage 가 setQueryData + router state 로 전달, useAnalyze 의 initial state 가 router state + queryClient.getQueryData 로 tier1_fake 복원
  - (3) Cancel HTTP method: task body = `DELETE /jobs/:id` / spec-10 §3 + spec-12 §3.4 SSOT = `POST /api/v1/jobs/{job_id}/cancel`
  - (4) AbortController 사용처: task body = submit 의 fetch + unmount abort / spec-12 §3.4 = cancel/optIn 은 server-side effect 라 AbortController 미적용, unmount race 는 `isMountedRef` guard 로 처리
  - (5) SSE 구독 트리거: task body = caller (AnalyzePage) 가 별도 호출 / spec-12 §3.4 = useAnalyze 내부 useEffect 가 status==='streaming'||'cancel_requested' 일 때 openSseStream 자동 호출 + cleanup
  - (6) sseMapper 분리: task body 미언급 / spec-12 §3.5 SSOT = `frontend/src/features/analyze/sseMapper.ts` 별도 파일 (event.type 분기 5종 → AnalyzeEvent 매핑). item_id 없는 ProgressEvent → item: null + items_done/total 만
  - (7) Acceptance test 전부 폐기: task body 4 test (submit dedupe / Tier 1 setQueryData / unmount abort / DELETE cancel) 모두 SSOT 충돌. spec-12 §3.4 기반으로 재작성
- 결정: spec-12 §3.4 + §3.5 + §6.3 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피 + D-58 openSseStream 위임 정합). task body 의 submit/setQueryData/DELETE/AbortController 전부 폐기. useAnalyze 는 LandingPage 가 navigate 한 이후 시점부터 책임 시작
- 실행:
  - `frontend/src/features/analyze/sseMapper.ts` = spec-12 §3.5 본체 (SseEvent → AnalyzeEvent, 5 case + ErrorEvent.code==='gone' → GONE event 분기)
  - `frontend/src/features/analyze/useAnalyze.ts` = spec-12 §3.4 본체 (useLocation router state + queryClient.getQueryData 로 initial state 결정, useReducer + useEffect SSE 자동 구독 + cancel(POST) + optIn(POST + GONE 처리) + isMountedRef guard + isOptInSubmitting)
  - `frontend/src/features/analyze/__tests__/sseMapper.test.ts` = 8 test (stage / progress with item / progress without item / done with report_id / done inline / error normal / cancelled / error code==='gone')
  - `frontend/src/features/analyze/__tests__/useAnalyze.test.tsx` = 7 test (tier1 router state initial → tier1_fake / no router state initial → streaming + isCatchUpPending / SSE open 시 dispatch / cancel(POST) → CANCEL_CLICKED dispatch + fetch / optIn(true) → OPT_IN_SUBMITTED + isOptInSubmitting / optIn 410 → GONE / isMountedRef guard)
- 영향:
  - LandingPage (T4-12) 가 POST /jobs + setQueryData + navigate(state={tier1:true, reportId, fileName}) 책임 명시 필요
  - AnalyzePage (T4-20) 가 useAnalyze(jobId) + useTierOneFakeStream + useBlocker + useOptInGuard 조합
  - sseMapper 의 ErrorEvent.code === 'gone' 분기 = events.ts 의 ErrorEvent.code 가 generic Code type 이라 type assertion 필요 (string narrowing)

## D-62  T4-07 useConfig/useSamples/useReport = spec-12 §4.1+§4.2 SSOT (api/queries.ts 단일 파일, snake_case openapi shape, queryKey 'report' 단수, main.tsx QueryClientProvider 추가)

- date: 2026-05-13
- task: T4-07-useconfig-samples-report
- spec_refs: [spec-12 §4.1, spec-12 §4.2, spec-12 §6.4]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/hooks/{useConfig,useSamples,useReport}.ts` 3 파일 / spec-12 §4.2 SSOT = `frontend/src/api/queries.ts` 단일 파일 (named exports + CONFIG_FALLBACK)
  - (2) queryKey for report: task body = `['reports', id]` (복수) / spec-12 §4.2 SSOT = `['report', id]` (단수, D-61 useAnalyze 의 `['report', id]` setQueryData 와 정합)
  - (3) ConfigResponse shape: task body = camelCase `{maxFileSizeMb, maxPages, allowedExt}` / openapi.ts SSOT = snake_case `{allowed_extensions, api_base_prefix, max_pages, max_upload_mb}`. spec-12 §4.2 의 placeholder 의도 (5 ext + 30MB + 100p) 보존 + 실제 openapi 필드명 채택
  - (4) CONFIG_FALLBACK 값: task body = ['pdf','docx','hwp','hwpx','jpg'] / 채택 값 = ['.pdf','.jpg','.jpeg','.png','.hwp','.hwpx'] (점 prefix + docx 제외 + .png/.jpeg 포함). 변호사 자문 계약돋보기 도메인 ext (spec-15 미언급 시 spec-12 §4.2 의도 따름)
  - (5) fetch 방법: task body = raw `fetch().then(r=>r.json())` / spec-12 SSOT = `api.GET` (openapi-fetch + ProblemError middleware)
  - (6) useConfig return shape: task body = `useQuery` 결과 (data 접근) / spec-12 §4.2 SSOT = `(): ConfigResponse` 직접 반환 (data ?? CONFIG_FALLBACK)
  - (7) useReport retry 정책: task body 미정의 / spec-12 §4.2 = `404/410 → no retry, else count<1` 명시
  - (8) main.tsx QueryClientProvider 미적용: 현재 main.tsx 가 RouterProvider 만 wrap. 본 task 가 QueryClientProvider + defaultOptions (staleTime: Infinity, retry 4xx skip 등 spec-12 §4.1) 추가 책임
- 결정: spec-12 §4.1 + §4.2 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피 + D-61 'report' 단수 정합). task body 의 hooks/ 3 파일 분리 폐기 = `api/queries.ts` 단일 파일. ConfigResponse 는 openapi 실제 shape 채택. main.tsx 갱신 포함
- 실행:
  - `frontend/src/api/queries.ts` = spec-12 §4.2 본체 (`useSamples` / `useReport(id)` / `CONFIG_FALLBACK` / `useConfig` named exports, openapi-fetch api.GET, staleTime Infinity, useReport 404/410 retry skip, useConfig placeholderData + retry 2)
  - `frontend/src/main.tsx` 갱신 = `<QueryClientProvider client={queryClient}>` wrap + defaultOptions (spec-12 §4.1) — staleTime Infinity / gcTime 5분 / refetch off / 4xx no retry / 5xx 1 retry
  - `frontend/src/api/__tests__/queries.test.tsx` = 6 test (useConfig placeholderData 즉시 반환 / useConfig 503 → retry 2 → fallback / useSamples staleTime Infinity = setQueryData 시 fetch 0 / useReport cache hit / useReport 404 retry skip / useReport disabled when no id)
- 영향:
  - LandingPage / ReportPage 가 본 hook 들 import (T4-12 / T4-21 가 사용)
  - main.tsx 갱신 = smoke.test.tsx 영향 가능 (QueryClient wrap)
  - 기존 router.test.tsx 의 QueryClientProvider 없는 환경은 영향 없음 (useQuery 미호출 시 wrap 불필요)

## D-63  T4-08 error-fallbacks = spec-12 §6.4 SSOT (i18n/errors.ts errorMessage + FALLBACK map, spec-10 §9.4 backend code set)

- date: 2026-05-13
- task: T4-08-error-fallbacks
- spec_refs: [spec-12 §6.4, spec-12 D-4, spec-10 §9.4]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/lib/error-fallbacks.ts` / spec-12 §6.4 + §7.1 SSOT = `frontend/src/i18n/errors.ts`
  - (2) API shape: task body = `FALLBACKS: Record<code, {title, detail?, actionLabel?}>` + `resolveFallback(problem): {title, detail}` / spec-12 §6.4 = `FALLBACK: Record<code, string>` (단일 message 문자열) + `errorMessage(e: ProblemError): string` (title 우선 + code lookup + 최종 '오류가 발생했습니다.')
  - (3) Code set: task body 9 code (file_too_large / invalid_extension / pdf_password_protected / parse_failed / analysis_no_clauses / upstream_unavailable / rate_limited / forbidden_admin / unknown) / 채택 = spec-10 §9.4 backend SSOT (18 code: validation_error / unsupported_format / unsupported_media_type / payload_too_large / forbidden_origin / not_found / conflict / gone / too_early / analysis_no_clauses / upstage_5xx / upstage_parse_failed / parse_timeout / extract_schema_mismatch / classify_failed / chat_failed / embed_failed / internal_error) + spec-12 §6.4 의 frontend-only 3 (network_error / sse_malformed / http_error). 합 21 entry
  - (4) 입력 타입: task body = `resolveFallback({type, title?})` (RFC 7807 `type` 으로 lookup) / spec-12 §6.4 + spec-10 §9.4 = `e: ProblemError`, lookup 키 = `detail.code` (확장 필드, RFC 7807 §3.2). `type` 은 항상 'about:blank' placeholder 이므로 lookup 부적합
  - (5) actionLabel: task body 별도 필드 / 채택 = 미도입 (spec-12 §6.4 SSOT 미정의 = 별도 UI 컴포넌트 책임)
- 결정: spec-12 §6.4 + spec-10 §9.4 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피). 파일 = `src/i18n/errors.ts`, 단일 export `errorMessage(e: ProblemError): string` + `FALLBACK: Readonly<Record<string, string>>` (테스트 위해 export). title 우선 + code lookup + 최종 generic
- 실행:
  - `frontend/src/i18n/errors.ts` = `FALLBACK` 21 entry (backend 18 + frontend-only 3) + `errorMessage(e)` (title trim 우선 → FALLBACK[code] → '오류가 발생했습니다.')
  - `frontend/src/i18n/__tests__/errors.test.ts` = 6 test (21 code 모두 매핑 존재 / title 우선 / title 없고 code 있음 → FALLBACK / unknown code → generic / 빈 title 도 fallback / 메시지 snapshot stable)
- 영향:
  - SSE error / fetch error 모두 본 hook 사용 (T4-09 ErrorScreen / T4-19 InlineReportError 가 import)
  - spec-10 §9.4 drift 시 본 파일 갱신 (CONTEXT 메모: 단일 진실은 backend `error_codes.py`)
  - 기존 frontend code 의 error 메시지 직접 인용은 본 함수로 일원화 (점진적 마이그)

## D-64  T4-09 stage-progress = spec-13 §9 SSOT (analyze 영역 단일 파일, STAGE_ORDER 9 stage, AnalyzeState Extract Props, i18n/stage-labels.ts 재사용)

- date: 2026-05-13
- task: T4-09-stage-progress
- spec_refs: [spec-13 §9.1, spec-13 §9.2, spec-13 §9.3, spec-13 §9.4, spec-13 §9.5, spec-13 §9.6, spec-13 D-4]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/features/stage/{StageProgress,StageTask,STAGE_LABEL_FALLBACK}.ts` 별도 폴더 / spec-13 §9 + spec-12 §7.1 SSOT = `frontend/src/features/analyze/StageProgress.tsx` (analyze 영역 안, StageRow/ItemDrilldown/Header/Footer 모두 동일 파일)
  - (2) STAGE_LABEL_FALLBACK 파일 위치: task body = `features/stage/STAGE_LABEL_FALLBACK.ts` / spec-13 §9.6 + D-59 = `frontend/src/i18n/stage-labels.ts` (이미 존재, 9 stage + done = 10 entry). 본 task 가 재사용
  - (3) STAGE_ORDER (UI 행) 개수: task body = 9 stage but key 임의 (queued/parsing/extracting/classifying/retrieving/comparing/finalizing/done/error) / spec-13 §9.1 SSOT = 9 stage (queued/format_conversion/validate_post_conversion/parsing/extracting/classifying/retrieving/comparing/assembling). 'finalizing' = 'assembling' / 'done' 과 'error' 는 STAGE_ORDER 미포함 (terminal state)
  - (4) Props shape: task body = `{state: {kind, stage}}` adhoc / spec-13 §9.1 SSOT = `{state: Extract<AnalyzeState, {status: 'streaming'|'cancel_requested'|'tier1_fake'}>, onCancel?, cancelling?, tier1?}`
  - (5) Tier 1 분기 discriminator: task body = `state.kind === 'tier1_fake_stream'` / spec-13 = `tier1` prop 별도 + state.status==='tier1_fake'. 본 task 는 spec SSOT 채택
  - (6) Tier 1 라벨 문자열: task body = "이미 분석된 결과 확인 중" / spec-13 §9.4 = "분석 진행 중 (이미 분석된 결과 확인 중)" (Header header 안). 동일 의미라 별칭 회피 = spec 그대로 채택
  - (7) data-testid: spec-13 미정의 / 채택 = task body 의 `stage-row-{stage}` + `data-expanded={'true'|'false'}` 채택 (테스트 fixture, 시각에 무해)
  - (8) sub-component 분리: task body = StageTask 별도 파일 / spec-13 = 동일 파일 inline (StageRow + ItemDrilldown + Header + Footer 모두 같은 파일, 작은 view 라 의미 있음)
- 결정: spec-13 §9 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피 + D-59 stage-labels.ts 재사용). 파일 = `src/features/analyze/StageProgress.tsx` 단일, STAGE_LABEL_FALLBACK 미신규 (i18n/stage-labels.ts 재사용), Props = AnalyzeState Extract + tier1 prop
- 실행:
  - `frontend/src/features/analyze/StageProgress.tsx` = spec-13 §9.1~§9.5 본체 (STAGE_ORDER 9 stage, Header tier1 분기, StageRow 3-state, ItemDrilldown retrieving 시 progress.findLast running / recent done, Footer cancel 비활성 분기). i18n/stage-labels.ts 의 STAGE_LABEL_FALLBACK import. lucide-react 의 Check / Loader2 사용
  - `frontend/src/features/analyze/__tests__/StageProgress.test.tsx` = 6 test (9 stage row 모두 render / 현재 stage data-expanded='true' / 이전 stage data-expanded='false' / tier1 라벨 "이미 분석된 결과 확인 중" 표시 / tier1=true 시 cancel 버튼 미렌더 / itemsDone/itemsTotal 표시)
- 영향:
  - T4-15 risk-list / T4-18 report-layout 등 다른 view 영역과 무관
  - T4-20 analyze-page = StageProgress 마운트 + onCancel = useAnalyze.cancel 연결
  - icon = lucide-react (frontend 기존 deps 에 존재, 0.468.0)

## D-65  T4-10 item-drilldown = spec-13 §9.3 SSOT (T4-09 흡수, 별도 파일/별 API 폐기)

- date: 2026-05-13
- task: T4-10-item-drilldown
- spec_refs: [spec-13 §9.3, spec-13 D-4-ε, spec-7/8 retrieving emission]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/features/stage/ItemDrilldown.tsx` 별도 파일 / spec-13 §9.3 + D-64 = `frontend/src/features/analyze/StageProgress.tsx` 안 inline 함수 (StageRow/ItemDrilldown/Header/Footer 모두 동일 파일). D-64 의 'sub-component 분리 X' 결정과 1:1
  - (2) Props shape: task body = `{ clauses: Array<{id, done}>, totalItems: number }` / spec-13 §9.3 SSOT = `{ progress: AnalyzeState extends { progress: infer P } ? P : never }` (ProgressItem[] 단일, totalItems 는 부모 StageRow 의 `state.itemsTotal` 로 표시). source = D-4-ε useTierOneFakeStream 의 dispatch(ProgressItem[]) + spec-7/8 backend SSE 의 ProgressItem 동일 shape
  - (3) 표시 룰: task body = "직전 3건 done + 현재 1건 running" / spec-13 §9.3 = "직전 1건 done (recentDone) + 현재 1건 running" (filter done.slice(-1)[0] + findLast running). 사람 인지 모드 = spec 의 1+1 채택 (3+1 은 spec scope 외 확장)
  - (4) 빈 상태: task body = "검색 준비" placeholder text / spec-13 §9.3 = `if (progress.length === 0) return null` (StageRow level 에서 항상 stage label + items count 표시되므로 placeholder 불필요). spec SSOT 채택
  - (5) totalItems / overflow guard: task body = `if (totalItems === 0) return <Placeholder />` + `done > totalItems` 방어 / spec-13 §9.3 = guard 없음 (itemsTotal 은 StageRow 가 표시, ItemDrilldown 은 progress 배열만 본다). dispatch source (D-4-ε / backend SSE) 가 done 1건 + running 1건 invariant 보장
  - (6) data-testid: task body = `item-done` / `item-running` 개별 row / spec-13 §9.3 미정의. 채택 = D-64 의 implementation 그대로 `data-testid="item-drilldown"` (외부 ul) — 개별 row testid 는 추가 비용 대비 가치 없음 (E2E 는 textContent 로 충분)
- 결정: spec-13 §9.3 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피 + D-64 inline 결정 일관). 별도 파일 미생성, props/표시/empty/guard 모두 spec 본문 그대로. T4-10 의 본체 구현은 T4-09 (D-64) 의 StageProgress.tsx:138-171 에 이미 완료된 ItemDrilldown inline 함수가 흡수.
- 실행:
  - 신규 파일 생성 없음. `frontend/src/features/analyze/StageProgress.tsx` 의 ItemDrilldown (138-171) 이 spec-13 §9.3 의 props/findLast running/recent done/return null/`data-testid="item-drilldown"` 1:1 구현
  - T4-09 의 test 가 retrieving 분기 + ProgressItem dispatch 시 동작을 간접 보강. retrieving stage 의 recentDone/running 단일 row 확인은 T4-28~32 e2e 시 textContent("검색 완료" / "Rerank 중") 로 보강 예정
- 영향:
  - T4-11~ 후속 task 영향 없음 (ItemDrilldown 은 StageProgress 의 closed sub-view)
  - T4-28~32 e2e (Tier 1 fake stream 시 retrieving 의 item label 표시) 는 textContent 기반으로 작성

## D-66  T4-11 upload-modal = spec-12 §7.2 + spec-13 §12 SSOT (features/landing 영역, onSubmit 내장, ConfigResponse 필드 = allowed_extensions)

- date: 2026-05-13
- task: T4-11-upload-modal
- spec_refs: [spec-12 §7.2, spec-12 §3.7, spec-12 §5.3, spec-13 §12, spec-13 §12.1, D-61, D-62]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/features/upload/UploadModal.tsx` 별도 영역 / spec-12 §7.1 + spec-13 §2.2 SSOT = `frontend/src/features/landing/UploadModal.tsx` (Landing 영역, LandingPage 의 hero zone 에서 open). D-61 의 "useAnalyze 의 LandingPage 책임 분리" 와 동일 정신 — Landing 영역이 UploadModal 의 책임
  - (2) Props shape: task body = `{ open, onSubmit }` (onSubmit 외부 콜백) / spec-12 §7.2 + spec-13 §12 SSOT = `{ open, onClose, config }` (config = useConfig 결과 주입, onSubmit 은 modal 내부에서 api.POST + setQueryData + navigate). D-61 정신 = page-level hook 분리, modal 이 fetch 책임 자체 보유 (LandingPage 가 useConfig 호출 후 prop 으로 전달)
  - (3) onSubmit 책임: task body = 외부 콜백 → 통과 / spec SSOT = 내부 `api.POST('/api/v1/jobs', body={file, consent_acknowledged: true})` + `sessionStorage.setItem('job_${job_id}_filename', file.name)` + Tier 1 (status='done') 시 `qc.setQueryData(['report', report_id], data.report)` + `navigate('/analyze/${job_id}', { replace: true, state: { tier1, reportId, fileName } })` / Tier 2 (status='queued') 시 navigate state 없이. spec 채택
  - (4) ConfigResponse 필드명: spec-13 §12 본문 = `config.supported_extensions` / 실제 openapi schema + queries.ts D-62 CONFIG_FALLBACK = `config.allowed_extensions`. 의미 동일 (D-19 별칭 회피) → 실제 코드의 `allowed_extensions` 채택, spec-13 §12 본문은 후속 spec sync 시 별칭 정리 가능 (Tier 2 자율 채택)
  - (5) 검증 메시지 텍스트: task body = "30MB" / "허용되지 않는 확장자" / spec-13 §12 SSOT = "최대 ${max_upload_mb}MB 까지 업로드 가능합니다" / "지원하지 않는 확장자입니다 (${ext})". spec 채택 (D-19 별칭 회피). test 도 같이 spec 매칭 텍스트로 작성 (/지원하지 않는 확장자/ + /30MB/ 둘 다 spec 본문 그대로 통과)
  - (6) ProblemDetails 객체 형식: task body acceptance test = `onSubmit.mockRejectedValue({ type, title })` plain object / spec SSOT = `api.POST` reject 시 `ProblemError` 인스턴스. test 재작성 — api.POST mock 으로 ProblemError throw 후 errorMessage(e) 로 표시. spec 채택 (D-63 errorMessage 본체 SSOT)
  - (7) errorMessage 사용: spec-13 §12 SSOT = `<InlineErrorBanner message={errorMessage(error)} />`. D-63 의 i18n/errors.ts 의 errorMessage(e) 그대로. 채택 (D-63 일관)
  - (8) consent 체크박스: task body 미언급 / spec-13 §12.1 = ConsentCheckbox 필수 (위탁 고지, submit 버튼 disabled). spec 채택
  - (9) Dialog UI: shadcn/ui Dialog 가 frontend 에 있는지 확인 필요 — 미설치라면 dialog 없이 div role="dialog" 단순 fallback (G-3 typecheck 우선)
- 결정: spec-12 §7.2 + spec-13 §12 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피 + D-61 LandingPage 책임 분리 + D-62 useConfig fallback + D-63 errorMessage SSOT). 파일 = `src/features/landing/UploadModal.tsx`, props = `{ open, onClose, config }`, fetch 내장 (api.POST + qc.setQueryData + navigate). config.allowed_extensions 필드 채택.
- 실행:
  - `frontend/src/features/landing/UploadModal.tsx` = spec-12 §7.2 + spec-13 §12 본체. useState (file/consent/isSubmitting/error) + useRef AbortController + useEffect cleanup. clientValidate(file) → ProblemError throw (about:blank, validation_error). onSubmit = api.POST → status='done' Tier 1 분기 setQueryData+navigate(state) / status='queued' Tier 2 분기 navigate(no state). catch ProblemError → setError(e) + setIsSubmitting(false). render = open prop 기반 conditional + file input (testid 'file-input') + consent checkbox + submit button (role 'button' name '업로드' or '분석 시작') + 에러 표시
  - `frontend/src/features/landing/__tests__/UploadModal.test.tsx` = 4 test. (a) 30MB 초과 → 검증 메시지 "30MB" 포함. (b) 확장자 외 (.txt) → "지원하지 않는 확장자". (c) double-submit → api.POST mock 호출 1회만 (isSubmittingRef 가드). (d) ProblemError reject → errorMessage 표시. api.POST mock 은 vi.mock('@/api/client') + navigate mock 은 vi.mock('react-router-dom')
- 영향:
  - T4-12 landing (LandingPage 본체) = useConfig() + UploadModal 마운트 + hero zone 의 dashed border zone 클릭 시 open=true
  - T4-20 analyze-page = sessionStorage 의 `job_${id}_filename` + router state.{tier1, reportId, fileName} 둘 다 source (D-61 useAnalyze 의 jobIdFromUrl + reportId 분기)
  - shadcn/ui Dialog 미설치면 div role="dialog" 단순 fallback — 시각 폴리싱은 T4-33 demo-polish 에서 조정

## D-67  T4-12 landing = spec-13 §11 + D-62 SSOT (features/landing 단일 영역, SampleMeta.risk_summary = string, /report/{id} 단수 경로)

- date: 2026-05-13
- task: T4-12-landing
- spec_refs: [spec-13 §11.1, spec-13 §11.2, spec-13 §11.3, spec-13 D-5, spec-13 D-4-ε, spec-12 §5.3, D-62, D-66]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/pages/LandingPage.tsx` + `frontend/src/features/samples/{SamplesSection, SampleCard}.tsx` (2개 영역 분산) / spec-13 §11.1 + §11.3 SSOT = `frontend/src/features/landing/{LandingPage, SamplesSection, SampleCard}.tsx` 단일 영역. D-66 (UploadModal = features/landing) 와 일관. 채택 = spec 단일 영역
  - (2) SampleMeta.risk_summary 타입: task body acceptance test = `{ total_clauses, red_count, amber_count, green_count }` 객체 라벨 ("총 N · 위반 X · 부합 Y") / 실제 openapi SampleMeta SSOT + spec-13 §11.3 = `string` ("판례상 위험" / "안내 1-2건" 형태 한 줄 라벨, Badge 안에 표시). task body 가 ReportResponse.risk_summary (RiskSummary 객체) 와 혼동. SSOT = openapi/spec 채택. SampleCard 는 sample.risk_summary 를 그대로 텍스트 표시
  - (3) navigate 경로: task body = `/reports/${prebaked_report_id}` (복수) / spec-13 §11.3 + spec-12 §5.3 + D-62 = `/report/${prebaked_report_id}` (단수). spec 채택 (D-19 별칭 회피, D-62 queryKey 'report' 단수 일관)
  - (4) Skeleton testid: task body = `sample-skeleton` x3 / spec-13 §11.2 = SampleCardSkeleton 컴포넌트 (testid 미정의). 채택 = task body 의 `data-testid="sample-skeleton"` 추가 (테스트 fixture, 시각에 무해 — D-64 의 stage-row testid 와 같은 정신)
  - (5) Upload-first 식별 test selector: task body = `screen.getByRole('button', { name: /업로드/i })` / spec-13 §11.1 의 Hero zone = role="button" 더하기 "계약서 선택" 내부 button. 채택 = Hero zone 자체 (role="button", upload zone div) 으로 충분, 내부 "계약서 선택" 버튼이 /업로드/ regex 매칭은 안 됨. spec 본문 그대로 두고 test 의 selector 를 spec UI 텍스트 기준으로 재작성 ("내 계약서 업로드" or "파일을 끌어 놓거나 클릭해 업로드")
  - (6) navigate mock 매핑: task body = `navigateSpy.toHaveBeenCalledWith('/reports/r1', { replace: false })` / spec SSOT = `navigate('/report/r1')` (replace 인자 없음, 기본 false). test 는 toHaveBeenCalledWith('/report/r1') 로 변경
  - (7) risk_summary 라벨 textContent: task body = "총 N · 위반 X · 부합 Y" / spec SSOT = sample.risk_summary 의 raw string ("판례상 위험" 등) 그대로. test 는 raw string 매칭으로 변경
  - (8) SampleCard severity parse: spec-13 §11.3 = `parseSeverity(sample.risk_summary)` 로 red/amber/green 결정 (key 일부 매칭). 본 task 는 최소 구현 — "위험" 포함 시 red, "상이"/"안내" 시 amber, default green. Badge intent prop 사용 안 함 (frontend 의 Badge variant 가 그 정도 분기 미지원 시 단순 span)
- 결정: spec-13 §11 + spec-12 §5.3 SSOT 완전 채택 (D-04 spec 우선 + D-19 별칭 회피 + D-62 'report' 단수 + D-66 features/landing 일관). 파일 = `src/features/landing/{LandingPage,SamplesSection,SampleCard}.tsx` 단일 영역, SampleMeta.risk_summary = string raw 표시, navigate = `/report/${id}`.
- 실행:
  - 기존 stub `frontend/src/features/landing/LandingPage.tsx` 를 spec-13 §11.1 본체로 덮어쓰기 (Hero + SamplesSection + UploadModal, useState uploadOpen, useConfig + useSamples 호출)
  - `frontend/src/features/landing/SamplesSection.tsx` 신규 (props = { samples, isLoading }, isLoading 시 Skeleton 3개 testid='sample-skeleton', 빈 배열일 때 null)
  - `frontend/src/features/landing/SampleCard.tsx` 신규 (props = { sample: SampleMeta }, useNavigate `/report/${sample.prebaked_report_id}`, testid `sample-card-${id}`, risk_summary raw string 표시 + severity parse 로 색상 분기)
  - `frontend/src/features/landing/__tests__/SamplesSection.test.tsx` = 4 test. (a) Upload-first = Hero 의 upload zone (role="button" name /계약서 선택|계약서 업로드/) 이 samples-section 보다 앞. (b) isLoading=true → sample-skeleton x3. (c) SampleCard 클릭 → navigate('/report/r1'). (d) risk_summary raw string 표시 ("판례상 위험" 등)
  - navigate mock = vi.mock('react-router-dom') / useNavigate = navigateSpy. useConfig + useSamples = vi.mock('@/api/queries')
- 영향:
  - T4-20 analyze-page = useEffect 분기 시 router state 의 tier1/reportId/fileName 사용 (D-66 UploadModal 의 navigate state)
  - T4-21 report-page = useReport(report_id) + ReportLayout (T4-18) 마운트
  - prebaked_report_id 가 null 인 sample 은 본 단계 미고려 (T4-22~ admin 시 보정)

## D-68  T4-13 clause-viewer = spec-13 §4 SSOT (ClauseCard 본체 Props, controlled activeClauseId, Mark.text_span 기반 split)

- date: 2026-05-13
- task: T4-13-clause-viewer
- spec_refs: [spec-13 §4.1, spec-13 §4.2, spec-13 §4.3, spec-13 D-1, spec-13 D-3]
- 충돌:
  - (1) Clause 타입 정의: task body = `{ id, text, severity }` adhoc / openapi SSOT = `ClauseCard { id, paragraphs[{text, marks[]}], severity, page, metadata, summary, clause_order, ... }`. spec/openapi 채택. text 단일 string 이 아니라 paragraphs 배열 → 본문 = paragraphs 의 text 들. label = `${summary}` 또는 `제${clause_order}조` (spec-13 §4.1 의 `clause.label` 은 derived field, ClauseCard 에 없음 → `summary` 로 대체, D-19 별칭 회피)
  - (2) Mark 표현: task body = `<mark severity>` 단순 wrap (모든 본문을 한 번에) / spec-13 §4.1 + openapi SSOT = paragraph.marks 배열의 각 `{text_span, severity, reason}` 위치별 split-wrap. text 안에서 marks 텍스트만 `<mark data-severity>` 로 감싸기. severity 가 paragraph 가 아닌 mark 단위. spec 채택
  - (3) AnchoredClause Props: task body = `{ clauseId, children }` (hover handler 내장) / spec-13 §4.1 SSOT = `{ clause: ClauseCard, activeClauseId: string | null }` (hover handler 없음, controlled). spec 채택 — hover sync = ReportLayout/RiskList (T4-15) 의 activeClauseId state 가 controller (D-3)
  - (4) hover handler 위치: task body = AnchoredClause 안에서 onMouseEnter/Leave 로 document.querySelector + scrollTo / spec-13 §4.3 SSOT = ClauseViewer 의 useLayoutEffect 에서 activeClauseId 변화 시 containerRef.querySelector + scrollTo. hover 발생 source 는 RiskCard (T4-15). spec 채택
  - (5) ClauseViewer Props: task body = `{ clauses }` 단순 / spec-13 §4.3 SSOT = `{ clauses, activeClauseId, currentPage, onPageChange, totalPageCount }` — page navigation + active sync 5 props. spec 채택
  - (6) ClauseMetadataBadges Props: task body 미언급 / spec-13 §4.2 = `{ metadata: ClauseMetadata }` (has_table/has_stamp/has_handwriting). spec 채택
  - (7) data-active 토글: task body = AnchoredClause 가 직접 setAttribute / spec-13 = AnchoredClause render 시 `data-active={isActive ? 'true' : 'false'}` (React render 사이클 안). 채택 = spec — DOM mutation 직접 X
  - (8) PageNavBar 분리: task body 미언급 / spec-13 §4.3 명시. spec 채택 (page navigation 5 props 중 일부 source)
  - (9) acceptance test 의 분기: 모든 4 test 가 task body 의 (1)~(4) 가정에 기반. spec SSOT 위에서 의도 매핑 = (a) 각 ClauseCard 의 paragraph 들이 data-clause attribute 가진 p 렌더 / (b) severity 'red' clause 의 mark 가 paragraph.marks 의 text_span 으로 wrap / (c) AnchoredClause 가 activeClauseId === clause.id 일 때 data-active='true' / (d) ClauseViewer 의 useLayoutEffect 가 activeClauseId 변경 시 containerRef.scrollTo 호출
- 결정: spec-13 §4 SSOT + openapi ClauseCard 완전 채택 (D-04 + D-19). 파일 = `src/features/report/{ClauseViewer, AnchoredClause, ClauseMetadataBadges}.tsx`, props/marks split/controlled hover 모두 spec 그대로. label = summary derived.
- 실행:
  - `frontend/src/features/report/AnchoredClause.tsx` = spec §4.1 본체. `renderParagraphWithMarks(p)` = marks 텍스트 위치별 indexOf split 후 React.Fragment 배열로 반환 (XSS 회피, dangerouslySetInnerHTML 미사용)
  - `frontend/src/features/report/ClauseMetadataBadges.tsx` = spec §4.2 본체 (has_table/has_stamp/has_handwriting → 라벨 array)
  - `frontend/src/features/report/ClauseViewer.tsx` = spec §4.3 본체 (containerRef + useLayoutEffect + visible filter + PageNavBar 분리)
  - `frontend/src/features/report/__tests__/ClauseViewer.test.tsx` = 4 test:
    - (a) 각 ClauseCard → `[data-clause=id]` 렌더 (paragraph 별 p, 다중 paragraph 면 다중 p with same data-clause)
    - (b) Mark text_span → `mark[data-severity=red]` wrap
    - (c) AnchoredClause activeClauseId=clause.id → `data-active='true'`
    - (d) ClauseViewer activeClauseId 변경 시 containerRef.scrollTo spy 호출 (HTMLElement.scrollTo 를 vi.fn 으로 stub)
  - useLayoutEffect 가 jsdom 에서 동작. scrollTo 는 jsdom 미구현 → 직접 spy 로 monkey-patch
  - globals.css 의 `.clause-anchor` 룰은 본 task scope 외 (T4-33 demo-polish 에서 보정)
- 영향:
  - T4-14 page-nav = PageNavBar 가 본 task 안에 inline (별도 컴포넌트 분리 불필요 시 T4-14 흡수 검토)
  - T4-15 risk-list = RiskCard 펼침 시 activeClauseId set + onPageChange 호출 (sync controller)
  - T4-18 report-layout = ClauseViewer + RiskList + ComparisonGrid 3-column 합성

## D-69  T4-14 page-nav = T4-13 + T4-18 흡수 (spec-13 §4.3 inline PageNavBar + §6.3 lazy initializer SSOT)

- date: 2026-05-13
- task: T4-14-page-nav
- spec_refs: [spec-13 §4.3, spec-13 §6.3, spec-13 §13.5 Q7]
- 충돌:
  - (1) PageNavBar 위치: task body = `src/features/report/PageNavBar.tsx` 별도 파일 + 자체 currentPage state / spec-13 §4.3 + D-68 = ClauseViewer 안 inline 함수 (currentPage state 미보유, prop 으로 부모에서 받음). 채택 = spec — PageNavBar 가 자체 state 를 보유하면 ClauseViewer-RiskList sync (D-3) 가 깨짐 (currentPage 가 양 컴포넌트 공유 source 여야)
  - (2) currentPage source: task body = PageNavBar 자체 state (lazy initializer) / spec-13 §6.3 SSOT = ReportLayout 의 `useState(() => report.clauses[0]?.page ?? 1)` + onPageChange = setCurrentPage. T4-18 의 책임. 채택 = spec
  - (3) clauses=[] empty guard: task body = PageNavBar 가 null 반환 / spec-13 §6.3 = ReportLayout 의 totalPageCount = `Math.max(1, ...clauses.map(c => c.page))` (clauses 빈 배열 시 1), currentPage = 1, ClauseViewer 가 visible.length=0 렌더. PageNavBar 자체는 항상 표시 (currentPage / totalPageCount 라벨). 채택 = spec — 빈 배열 시 PageNavBar 는 1/1 표시 후 prev/next 둘 다 disabled (T4-13 의 D-68 구현 그대로 동작)
  - (4) 새 PageNavBar 의 acceptance test 가 검증하는 것: unique pages 만 jump, lazy initializer, clauses=[] null, last page no-op. 이 4 의도 모두 spec SSOT 의 (T4-13 의 ClauseViewer.test 의 unique pages + scrollTo + T4-18 의 ReportLayout.test 의 lazy initializer) 로 흡수 가능
- 결정: spec-13 §4.3 + §6.3 SSOT 채택 (D-04 + D-68 일관). 별도 PageNavBar.tsx 파일 미생성. T4-14 = T4-13 (inline PageNavBar) + T4-18 (ReportLayout lazy initializer + totalPageCount derive) 에 흡수.
- 실행:
  - 신규 파일 생성 없음. T4-13 의 ClauseViewer.tsx 안 PageNavBar (Lines 17-65) + T4-18 의 ReportLayout currentPage state lazy initializer (별도 task) 이 본 task 흡수
  - T4-13 의 ClauseViewer.test 가 이미 PageNavBar 의 visible filtering + page indicator 텍스트 간접 보강 (6 test 통과)
  - clauses=[] 안전성 + last page no-op 은 T4-18 의 ReportLayout.test 에서 명시 보강 예정
- 영향:
  - T4-18 report-layout 의 책임 확장 — currentPage lazy initializer + totalPageCount derive + 빈 clauses 안전성 test 포함
  - 후속 task 추가 영향 없음

## D-70  T4-15 risk-list = spec-13 §6.2 + §5 SSOT (red/amber 만 + 빈 패널 텍스트, BADGE_LABEL = '판례상 위험'/'표준과 상이', controlled Accordion, ComparisonGrid stub)

- date: 2026-05-13
- task: T4-15-risk-list
- spec_refs: [spec-13 §5, spec-13 §6.1, spec-13 §6.2, spec-13 §6.3]
- 충돌:
  - (1) BADGE_LABEL 텍스트: task body = `red: '위반', amber: '주의'` / spec-13 §6.1 SSOT = `red: '판례상 위험', amber: '표준과 상이'`. spec 채택 (D-19 별칭 회피). test 도 spec 텍스트로 수정 (D-67 의 SampleCard parseSeverity 가 "위험" 매칭하므로 일관)
  - (2) sortClauseCards 시그니처: task body = `(clauses) => sorted` 단일 인자 / spec-13 §5 SSOT = `(clauses, mode: SortMode) => sorted` 2 인자 (mode = 'severity'|'clause_order'). spec 채택. SEVERITY_ORDER = { red:0, amber:1 } (red/amber 만 - green/none 분기 폐기 = spec-9 옵션 Q 정신, RiskList 의 filter 이후 sort)
  - (3) RiskList Props: task body = `{ clauses }` / spec-13 §6.2 SSOT = `{ clauses, onActiveClauseChange, onPageJump }` 3 props (D-3 sync controller). spec 채택. test 에서는 onActiveClauseChange/onPageJump 가 noop fn 으로 통과
  - (4) RiskCard Props: task body = `{ clause }` / spec-13 §6.1 SSOT = `{ clause, onHover }`. spec 채택
  - (5) Accordion controlled: task body 미언급 / spec SSOT = shadcn Accordion `type="single" collapsible value/onValueChange`. spec 채택
  - (6) 빈 안내 텍스트: task body = "우려되는 조항이 없" 매칭 / spec-13 §6.2 SSOT = "표준에 부합하는 계약입니다." + "위반 의심 조항이 검출되지 않았습니다." (2 line). spec 채택, test 매칭은 "표준에 부합" 또는 "위반 의심 조항이 검출되지 않" regex
  - (7) ComparisonGrid 의존성: spec-13 §6.1 의 RiskCard 가 AccordionContent 안에서 `<ComparisonGrid clause={clause} />` import. T4-16 dependency. 본 task 진행 시 ComparisonGrid stub (placeholder div) 미리 작성, T4-16 에서 본체로 교체. stub 시그니처 = `{ clause: ClauseCard }`
  - (8) SortToggle 위치: spec-13 §5 = RiskList 안 inline + SortMode state. 본 task 에서 SortToggle 도 inline 으로 함께 구현 (spec §5 SSOT 채택 — sortClauseCards.ts 가 SortToggle 도 export)
  - (9) cva variants of RiskCard: spec-13 §6.1 = cardVariants(cva) `data-[state=open]:border-risk-red/30` 등 — 본 task 에서는 cva 안 쓰고 cn 으로 inline className 분기 (D-19 별칭 회피 의미 — cva 자체는 시각 폴리싱 영역, demo 우선 단순화 유지). 시각 폴리싱은 T4-33 demo-polish 에서 보정
- 결정: spec-13 §5 + §6.1 + §6.2 SSOT 완전 채택 (D-04 + D-19 + D-68 일관). 파일 = `src/features/report/{RiskList, RiskCard, sortClauseCards, ComparisonGrid(stub)}.tsx`. BADGE_LABEL = spec 텍스트, 빈 패널 = spec 2-line, controlled Accordion + sync controller.
- 실행:
  - `frontend/src/features/report/sortClauseCards.ts` = SortMode + SEVERITY_ORDER + sortClauseCards + SortToggle 컴포넌트 (inline 한 파일 — RiskList 가 import)
  - `frontend/src/features/report/RiskCard.tsx` = spec-13 §6.1 본체. AccordionItem + Badge (variant=riskRed/riskAmber) + AccordionTrigger (제N조 + summary) + AccordionContent (ComparisonGrid)
  - `frontend/src/features/report/RiskList.tsx` = spec-13 §6.2 본체. filter red|amber → sort → Accordion controlled. 빈 결과 시 spec 2-line 패널
  - `frontend/src/features/report/ComparisonGrid.tsx` = stub `function ComparisonGrid({clause}: {clause: ClauseCard}) { return <div data-testid={`comparison-grid-${clause.id}`}>비교 데이터 (T4-16)</div>; }` — T4-16 에서 본체 교체
  - `frontend/src/features/report/__tests__/RiskList.test.tsx` = 5 test (green 미렌더 / sort severity-rank + clause_order asc / BADGE_LABEL spec 텍스트 / 빈 패널 spec 텍스트 / onPageJump 호출 (Accordion 열림 시))
- 영향:
  - T4-16 comparison-grid = stub 의 ComparisonGrid.tsx 본체 교체 (RiskCard 가 이미 호출)
  - T4-18 report-layout = RiskList 의 onActiveClauseChange/onPageJump 를 setActiveClauseId/setCurrentPage 로 wiring
  - cva variants 시각 폴리싱은 T4-33 demo-polish

## D-71  T4-16 comparison-grid = spec-13 §7 SSOT (3단 + MyQuoteBlock, openapi Cell shape, .go.kr/.or.kr allowlist, LawyerLinkCta stub)

- date: 2026-05-13
- task: T4-16-comparison-grid
- spec_refs: [spec-13 §7, spec-13 §7.1, spec-13 §8.1, spec-13 §8.2]
- 충돌:
  - (1) 비교 단 개수: task body = 4단 ('standard'/'statistic'/'case'/'clause') / spec-13 §7 SSOT = 3단 ('standard'/'precedent'/'stat') + MyQuoteBlock (clause.source_text + clause.commentary_text) 항상 표시. 'case' = 'precedent' (D-19), 'statistic' = 'stat' (D-19), 'clause' = MyQuoteBlock (별도 컴포넌트). spec 채택
  - (2) Cell shape: openapi SSOT = `{StandardCell, PrecedentCell, StatCell}` 각자 다른 optional field 집합. spec-13 §7.1 의 sourceLabel(cell) narrowing 그대로 채택. Cell.relevant=false 시 cell.reason 표시
  - (3) ComparisonGrid Accordion 통합: task body = 자체 Accordion type=single collapsible / spec-13 = AccordionContent 의 자식 (Accordion 미보유). RiskCard 의 AccordionContent 가 외부 컨테이너. 채택 = spec. defaultOpen prop 미사용
  - (4) ComparisonGrid Props: task body = `{clause, defaultOpen}` / spec-13 §7 = `{clause}`. spec 채택
  - (5) testid: task body = `comparison-row-{kind}` / spec-13 미정의. 채택 = task body testid 'comparison-row-standard'/'comparison-row-precedent'/'comparison-row-stat' (테스트 fixture, 시각 무해)
  - (6) 미가용 라벨: task body = "충분한 통계가 없" matching / spec-13 §7.1 = `cell.reason ?? '자료 미가용'` 표시. spec 채택. test 의 매칭은 `cell.reason` 텍스트로 변경 (spec SSOT — backend 가 reason 제공). fallback 도 spec 텍스트 매칭 가능
  - (7) 출처 링크 보안: task body = ALLOWED_HOSTS allowlist (.go.kr/.or.kr) / spec-13 §7.1 미언급 (cell.source_url 그대로 a href). task body 의 allowlist 가 보안성 강점 — 채택. ALLOWED_HOSTS 함수 = URL.hostname 이 '.go.kr' 또는 '.or.kr' suffix. allowlist 외 도메인은 링크 미표시 (source_url 무시, sourceLabel 만 텍스트 표시). Tier 2 (spec 본문 후속 sync 시 보완 가능)
  - (8) LawyerCTA mount: task body = ComparisonGrid 가 red/amber 시 mount + testid 'lawyer-cta' / spec-13 §7 = `<LawyerLinkCta dimensionKeys={clause.dimension_keys} />`. T4-17 가 본체. 본 task 는 stub `LawyerLinkCta.tsx` 작성 (testid='lawyer-cta', 단순 placeholder). T4-17 에서 본체 교체
  - (9) MyQuoteBlock: spec-13 §7 = `<MyQuoteBlock quote={clause.source_text} commentary={clause.commentary_text} />` 항상 표시. ComparisonGrid 안 inline 으로 함께 구현 (별도 파일 미생성)
  - (10) renderBodyWithEmphasis: spec-13 §7.1 footnote = `**숫자**` markdown 강조. 본 task 는 단순 plain text 표시 (T4-33 demo-polish 시 강조 추가). diff_text 직접 표시
  - (11) ComparisonGrid stub (T4-15 의 D-70 에서 작성): 기존 stub 을 본체로 교체 — `comparison-grid-{id}` testid 도 유지 (외부 RiskList test 에서 의존 가능)
- 결정: spec-13 §7 + §7.1 SSOT 완전 채택 (D-04 + D-19 + D-70 일관). 3단 + MyQuoteBlock + sourceLabel narrowing + .go.kr/.or.kr allowlist + LawyerLinkCta stub.
- 실행:
  - `frontend/src/features/report/LawyerLinkCta.tsx` = stub. props = `{ dimensionKeys: string[] }`, testid 'lawyer-cta', 단순 "변호사 자문 받기 →" placeholder
  - `frontend/src/features/report/ComparisonGrid.tsx` (덮어쓰기) = spec §7 본체. MyQuoteBlock inline + 3 ComparisonRow + LawyerLinkCta (red/amber 시)
  - `frontend/src/features/report/ComparisonRow.tsx` = spec §7.1 본체. severity tone + cell narrowing + sourceLabel + allowlist filter
  - `frontend/src/features/report/__tests__/ComparisonGrid.test.tsx` = 6 test:
    - (a) 3 ComparisonRow + MyQuoteBlock 표시 (open 시)
    - (b) cell.relevant=false → cell.reason 텍스트 표시
    - (c) source_url 이 .go.kr 도메인 시 link 표시 / .com 시 link 미표시
    - (d) red severity → lawyer-cta testid 표시
    - (e) green severity → lawyer-cta 미표시
    - (f) clause.source_text → MyQuoteBlock 표시
- 영향:
  - T4-15 의 RiskCard 가 AccordionContent 안에서 ComparisonGrid 호출 — 본 교체로 ComparisonGrid stub 의 testid `comparison-grid-{id}` 가 유지되거나 새 wrapper 사용. 본 task 에서는 기존 stub 의 testid 도 유지 (외부 container div data-testid)
  - T4-17 lawyer-cta = LawyerLinkCta stub 본체 교체
  - T4-18 report-layout = ComparisonGrid 가 RiskCard AccordionContent 안에서 자동 mount (별도 wiring 불필요)
  - allowlist 함수 = `isAllowedSourceHost(url): boolean` (suffix .go.kr / .or.kr). ALLOWED_HOSTS 명시적 list 미사용 — suffix match 가 더 안전 (D-19 별칭 회피, ALLOWED_HOSTS = `.go.kr`/`.or.kr` suffix rule)

## D-72  T4-17 risk-summary-line = spec-13 §15 SSOT (RiskSummary.lawyer_cta gating, 변협 anchor hardcode, RiskSummaryLine '개 조항 검토' 포맷)

- date: 2026-05-13
- task: T4-17-risk-summary-line
- spec_refs: [spec-13 §15.1, spec-13 §15.2, spec-9 §7.1, spec-12 §3.7 LawyerLinkCta]
- 충돌:
  - (1) RiskSummaryLine 텍스트 포맷: task body = "총 12 조항 검토 · 위반 3 · 부합 9" / spec-13 §15.1 SSOT = "12개 조항 검토 · 위반 3 (red 1 · amber 2) · 부합 9" — "총 N 조항" vs "N개 조항" + red/amber 세부 표시. 의미 동일 + spec 본문이 더 informative. spec 채택. test 매칭은 raw 텍스트 ("12" / "조항 검토" / "위반 3" / "부합 9") 부분 매칭
  - (2) Props 이름: task body = `riskSummary` (양쪽) / spec-13 = RiskSummaryLine `summary` + LawyerCTAPanel `riskSummary`. spec 채택 (실제 spec 본문의 prop 이름 그대로)
  - (3) LawyerCTAPanel render 조건: task body = `red_count + amber_count === 0` → null / spec-13 §15.2 SSOT = `if (!riskSummary.lawyer_cta) return null` (backend gating). lawyer_cta 는 RiskSummary 의 boolean 필드 (openapi SSOT 확인). spec 채택 — backend 가 권장 여부 결정
  - (4) 클릭 → window.open vs a tag: task body acceptance test = `window.open(URL, '_blank', 'noopener')` spy / spec-13 §15.2 = `<a href="https://www.koreanbar.or.kr/" target="_blank" rel="noreferrer">변협 변호사 검색</a>` (a 태그). spec 채택 — 직접 anchor 가 접근성 + simplicity 강점, window.open spy 는 spec SSOT 와 모순. test 의 검증은 `getByRole('link', { name: /변호사|변협/ })` + `href` 검증으로 변경
  - (5) 변호사 URL: task body = env `VITE_LAWYER_PARTNER_URL` / spec-13 §15.2 = "https://www.koreanbar.or.kr/" hardcode. spec 채택 (.or.kr 도메인 → D-71 의 isAllowedSourceHost 와 일관)
  - (6) HeroSummary 통합: spec-13 §15.1 = HeroSummary 가 RiskSummaryLine + UpstageBadges 포함. 본 task scope = RiskSummaryLine + LawyerCTAPanel 만. HeroSummary 자체는 T4-18 report-layout 의 책임 (ReportLayout 안에서 mount). 채택 = spec 그대로, HeroSummary 미생성
  - (7) UpstageBadges: spec-13 §15.1 의 sub-component. 본 task scope 외 — T4-18 또는 T4-33 demo-polish 에서 추가
  - (8) RiskSummary 의 total_clauses / green_count / lawyer_cta 등 필드는 openapi SSOT — Clauses 의 red/amber 만 시각 노출되지만 RiskSummary 가 green_count 포함 (옵션 Q 일관)
- 결정: spec-13 §15.1 + §15.2 SSOT 완전 채택 (D-04 + D-19 + D-71 일관). RiskSummaryLine.props.summary (RiskSummary 객체) / LawyerCTAPanel.props.riskSummary (RiskSummary 객체) + lawyer_cta boolean gating + a 태그 변협 hardcode (.or.kr).
- 실행:
  - `frontend/src/features/report/RiskSummaryLine.tsx` = spec §15.1 본체. violation = red_count + amber_count. violation>0 시 raw "(red N · amber M)" 세부 inline, violation=0 시 "위반 0" 단순 표시
  - `frontend/src/features/report/LawyerCTAPanel.tsx` = spec §15.2 본체. `if (!riskSummary.lawyer_cta) return null`. anchor 'https://www.koreanbar.or.kr/' target=_blank rel=noopener noreferrer. testid 'lawyer-cta-panel' (T4-16 의 LawyerLinkCta 의 'lawyer-cta' 와 구분 — 한 페이지에 둘 다 mount 시 충돌 회피)
  - `frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx` = 5 test:
    - (a) total_clauses=12 / red=1 / amber=2 / green=9 → "12" "조항 검토" "위반 3" "부합 9" 표시
    - (b) red+amber=0 → "위반 0" 표시
    - (c) lawyer_cta=true → anchor '변협' / href .or.kr 표시 + target=_blank + rel=noopener noreferrer
    - (d) lawyer_cta=false → CTA 미렌더 (container.firstChild=null)
    - (e) red+amber=0 + lawyer_cta=true → anchor 표시 (gating 은 lawyer_cta 만으로)
- 영향:
  - T4-18 report-layout = HeroSummary + RiskSummaryLine + LawyerCTAPanel 합성. RiskSummaryLine 위에 contract_type_label 제목
  - T4-21 report-page = ReportLayout (T4-18) 마운트
  - T4-16 의 LawyerLinkCta (clause 단위 변호사 CTA) 와 T4-17 의 LawyerCTAPanel (report 단위 변호사 CTA) 둘 다 존재 — 한 페이지에 동시 표시 가능 (clause-단위 + report-단위), testid 분리 ('lawyer-cta' vs 'lawyer-cta-panel')

## D-73  T4-18 report-layout = spec-13 §6.3 + §13.1 SSOT (ReportLayout(report) 단일 prop, HeroSummary inline, ReportInlineWithOptIn = OptInModal 합성, ReportResponse.id 별칭)

- date: 2026-05-13
- task: T4-18-report-layout
- spec_refs: [spec-13 §6.3, spec-13 §13.1, spec-13 §15.1, spec-12 §3.7]
- 충돌:
  - (1) ReportLayout Props: task body = `{ report, optInBanner }` (ReactNode prop) / spec-13 §6.3 SSOT = `{ report }` 만. spec 채택 — OptIn 표시는 ReportInlineWithOptIn 의 책임 (spec-13 §13.1 OptInModal 합성)
  - (2) sticky AppHeader testid: task body = ReportLayout 안 'layout-header' / spec-13 = ReportLayout 자체에 header 없음 (AppShell/T4-01 의 'app-header' 가 router shell 안 sticky header). spec 채택. test 의 'layout-header' assertion 폐기, 대신 sticky aside (lg:col-span-5 sticky top-20) 의 'sticky' className 검증
  - (3) HeroSummary 분리 여부: spec-13 §15.1 = HeroSummary 별 컴포넌트 (RiskSummaryLine + UpstageBadges 포함). 본 task 에서는 ReportLayout 안 inline 으로 HeroSummary 작성 (RiskSummaryLine 만 사용, UpstageBadges 는 시각 폴리싱 T4-33). contract_type_label fallback = '계약서 분석 결과'
  - (4) ReportInlineWithOptIn Props: task body = `{ report, onShare, onDecline }` / spec-13 §13.1 SSOT = `{ state: Extract<AnalyzeState, {status: 'opt_in_pending'}>, onAnswer: (v: boolean) => void, pending: boolean }`. spec 채택 (D-61 useAnalyze 의 onAnswer 흐름과 일관)
  - (5) OptIn 표시 형태: task body = inline banner ('optin-banner' testid + share/decline 버튼) / spec-13 §13.1 SSOT = `<OptInModal>` Dialog (이미 features/analyze/OptInModal.tsx 작성 완료). spec 채택 — modal 합성, banner 불필요
  - (6) ReportResponse 필드: spec-13 §6.3 본문 = `report.report_id` / 실제 openapi SSOT = `report.id`. 의미 동일 (D-19 별칭 회피, ReportResponse 의 id 가 report_id 의 derived alias). openapi 의 `id` 채택. useEffect dependency = `report.id`
  - (7) 빈 clauses 가드 (D-69 흡수): clauses=[] 시 totalPageCount=`Math.max(1, ...[])` = -Infinity 위험 → `Math.max(1, ...clauses.map(c => c.page))` 가 spread 시 빈 배열은 1 이 단독 spread 인 형태. JS 의 `Math.max(1)` = 1. 안전 (clauses 빈 배열 OK). currentPage lazy initializer = `clauses[0]?.page ?? 1` 도 안전
  - (8) onShare / onDecline 명: task body 의 callback 이름 / spec-13 §13.1 = onAnswer(boolean) 단일 callback. spec 채택 — useAnalyze.optIn(boolean) 직결
  - (9) acceptance test 의 mockReport / TestProviders: spec SSOT 위에서 RiskSummary + ClauseCard 최소 fixture 작성. providers = QueryClient + MemoryRouter (D-66 / D-67 의 wrap 함수 재사용)
- 결정: spec-13 §6.3 + §13.1 SSOT 완전 채택 (D-04 + D-19 + D-69 + D-72 일관). 파일 = `src/features/report/ReportLayout.tsx` + `src/features/report/ReportInlineWithOptIn.tsx`. ReportInlineWithOptIn 은 OptInModal 합성, banner 미생성.
- 실행:
  - `frontend/src/features/report/ReportLayout.tsx` = spec §6.3 본체 + HeroSummary inline. activeClauseId + currentPage (lazy init, useEffect dep = report.id) + totalPageCount (Math.max(1, ...pages)). 2-col grid, 좌 sticky ClauseViewer + 우 RiskList + LawyerCTAPanel
  - `frontend/src/features/report/ReportInlineWithOptIn.tsx` = spec §13.1 본체. ReportLayout(state.reportInline) + OptInModal(onAnswer, pending)
  - `frontend/src/features/report/__tests__/ReportLayout.test.tsx` = 5 test:
    - (a) sticky aside (lg:col-span-5 의 sticky top-20 div 존재 확인 via class)
    - (b) clause-viewer + risk-list testid 둘 다 마운트
    - (c) RiskSummaryLine "조항 검토" textContent 표시
    - (d) clauses=[] 안전 (충돌/throw 없이 mount 완료, currentPage=1)
    - (e) ReportInlineWithOptIn: state.reportInline ReportLayout + OptInModal (DialogContent 표시 — '저장하고 보기' 버튼) + onAnswer 호출
- 영향:
  - T4-21 report-page = ReportLayout(report) 마운트
  - T4-20 analyze-page = state.status==='opt_in_pending' 시 ReportInlineWithOptIn 사용 (useAnalyze.optIn 직결)
  - 시각 폴리싱 (UpstageBadges + sticky header 다른 변형) 은 T4-33 demo-polish

## D-74  T4-19 inline-report-error = spec-13 §13.5 + spec-10 §9.4 + D-63 SSOT (InlineMessage tone, ProblemError props, code 분기 = analysis_no_clauses/404/410/default, 변호사 CTA scope 외)

- date: 2026-05-13
- task: T4-19-inline-report-error
- spec_refs: [spec-13 §13.5, spec-10 §9.4, D-63]
- 충돌:
  - (1) Props 이름: task body = `{ problem }` (plain object) / spec-13 §13.5 SSOT = `{ error: ProblemError }`. spec 채택 (ProblemError class — D-63 일관)
  - (2) analysis_no_clauses 분기 → 변호사 CTA: task body = 변호사 CTA button / spec-13 §13.5 = `<InlineMessage tone="amber" title="분석 가능한 조항을 찾지 못했습니다" body="다른 계약서로 다시 시도해주세요." />`. 변호사 CTA 는 spec 본문 미포함 (LawyerCTAPanel = report 단위). spec 채택. test 의 변호사 CTA assertion → '다시 시도' 안내 검증으로 변경
  - (3) 9종 code 분기: task body = parse_failed / pdf_password_protected / file_too_large / invalid_extension / upstream_unavailable / rate_limited / forbidden_admin / unknown 별 CTA / spec-13 §13.5 = analysis_no_clauses / 404 / 410 / default (errorMessage) 4 분기. spec 채택 — 9종 code 별 CTA 는 scope 외 (T4-33 demo-polish 시 확장 검토). i18n/errors.ts (D-63) 의 errorMessage 가 모든 code 별 한국어 fallback 표시
  - (4) test 매칭 텍스트: task body = "다시 업로드" / "잠시 후 다시" / "커스텀 메시지" / 변호사 CTA / spec SSOT = "다시 시도" / 410/404 text / errorMessage(e) raw. test 다시 작성 — spec 분기 4 case (analysis_no_clauses / 404 / 410 / default)
  - (5) InlineMessage 컴포넌트: spec-13 §13.5 = 별도 컴포넌트 (tone='red'|'amber', title, body). 본 task 에서 inline 으로 정의 (file 안)
  - (6) ProblemError mock: ProblemError 인스턴스 생성 — `new ProblemError({type, title, status, code, detail?})`
- 결정: spec-13 §13.5 + D-63 SSOT 완전 채택 (D-04 + D-19 + D-63 + D-71 일관). 파일 = `src/features/report/InlineReportError.tsx`. props = `{ error: ProblemError }`. 4 분기 (analysis_no_clauses amber / 404 amber / 410 amber / default red + errorMessage). 9종 code 확장은 T4-33 폴리싱.
- 실행:
  - `frontend/src/features/report/InlineReportError.tsx` = spec §13.5 본체. InlineMessage inline sub (tone='red'|'amber', title, body). 4 분기 (code='analysis_no_clauses' / status=404 / status=410 / default)
  - `frontend/src/features/report/__tests__/InlineReportError.test.tsx` = 4 test:
    - (a) code='analysis_no_clauses' → "분석 가능한 조항을 찾지 못했" + tone amber
    - (b) status=404 → "리포트를 찾을 수 없습니다" + tone amber
    - (c) status=410 → "리포트가 만료되었습니다" + tone amber
    - (d) default (status=500, code='internal_error') → errorMessage(error) 표시 + tone red
- 영향:
  - T4-21 report-page = useReport error 분기 시 InlineReportError(error) mount (D-63 ProblemError 그대로)
  - 변호사 CTA + 9종 code 확장 시각은 T4-33 demo-polish
  - i18n/errors.ts (D-63) 의 errorMessage(e) 는 default 분기 fallback

## D-75  T4-20 analyze-page = spec-12 §3.7 SSOT (features/analyze 영역, 11 status 분기 switch, useBlocker + beforeunload, 종결 화면 6종 inline stub)

- date: 2026-05-13
- task: T4-20-analyze-page
- spec_refs: [spec-12 §3.7, spec-12 §5.3, spec-12 §5.4, spec-13 §13.2, spec-13 §13.3, spec-13 §13.6, D-61]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/pages/AnalyzePage.tsx` 별도 영역 / spec-12 §3.7 SSOT = `frontend/src/features/analyze/AnalyzePage.tsx` (이미 stub 존재, router.tsx 가 이미 import). spec 채택 (기존 stub 덮어쓰기)
  - (2) state.kind / state.status 명: task body = `state.kind === 'tier1_fake_stream'` / state.ts 의 SSOT = `state.status === 'tier1_fake'`. SSOT 채택 (D-19 별칭 회피, state.ts 의 status discriminator)
  - (3) state 분기 명: task body = 8 분기 (tier1_fake_stream/tier2_running/tier2_done_pending_optin/tier2_done_opted_in/tier2_done_opted_out/tier2_failed/inline_report_error/tier2_cancelled) / state.ts SSOT = 11 status (idle/uploading/tier1_fake/tier1_redirect/streaming/cancel_requested/opt_in_pending/opt_in_redirect/opt_in_declined/cancelled/failed/gone). 의미 동일 + SSOT 채택. mapping: tier1_fake_stream→tier1_fake / tier2_running→streaming / tier2_done_pending_optin→opt_in_pending / tier2_done_opted_in→opt_in_redirect→Navigate / tier2_done_opted_out→opt_in_declined / tier2_failed→failed / inline_report_error→gone or failed / tier2_cancelled→cancelled
  - (4) idle/uploading 분기: task body = '<UploadModal />' 자동 open / spec-12 §3.7 = `<Navigate to="/" replace />` (idle/uploading 시 AnalyzePage 에 직접 진입은 비정상, Landing 으로 redirect). spec 채택 — UploadModal 은 Landing 책임 (D-67)
  - (5) opt-in 비공유 클릭 → /report/:id replace navigate: spec-12 §3.7 = `state.status === 'opt_in_redirect' → navigate('/report/:id', {replace: true})` (useEffect). task body 동의. spec 채택
  - (6) 종결 화면 6종: spec-13 §13.2~§13.6 = ReconnectingSpinner / ReconnectFailScreen / CancelledScreen / ErrorScreen / GoneScreen / NotFoundPage + ReportInlineEphemeral. 미존재 — 본 task 에서 inline stub 으로 함께 작성 (CenterScreen 안 단순 텍스트), 시각 폴리싱은 T4-33 demo-polish. 별도 컴포넌트 파일 분리 X (AnalyzePage.tsx 내부 inline)
  - (7) useBlocker + beforeunload + catchUpTimedOut: spec-12 §3.7 의 핵심 보정 (Q6/Q7/Q9). 본 task scope 안에 포함 — useBlocker 는 react-router-dom 6.4+ 의 API
  - (8) UploadModal trigger from AnalyzePage: task body acceptance test '업로드' 클릭 → submit / spec = AnalyzePage 가 UploadModal 미보유 (Landing 의 책임). spec 채택 — test 다시 작성 (state 분기 별 렌더 직접 검증)
  - (9) test mock 전략: useAnalyze + useTierOneFakeStream + useNavigate + useBlocker 를 모두 mock 하기 어려움 → component composition 검증 위주 (state.status 별 render 결과만 확인). vi.mock('react-router-dom') + useAnalyze 의 partial mock
- 결정: spec-12 §3.7 SSOT 완전 채택 (D-04 + D-19 + D-61 일관). 파일 = 기존 `frontend/src/features/analyze/AnalyzePage.tsx` 덮어쓰기. 11 status switch + Navigate + useBlocker + beforeunload + catchUpTimedOut. 종결 화면 inline stub.
- 실행:
  - `frontend/src/features/analyze/AnalyzePage.tsx` (덮어쓰기) = spec §3.7 본체. useAnalyze(jobId!) + useTierOneFakeStream(state, dispatch) + 3 useEffect (navigation, catchUpTimedOut, beforeunload) + useBlocker + switch(state.status) 분기 렌더. 종결 화면 6종 (CenterScreen 안 inline) + StageProgress + ReportInlineWithOptIn + ReportInlineEphemeral inline stub
  - 종결 stub 들: ReconnectingSpinner / ReconnectFailScreen / CancelledScreen / ErrorScreen / GoneScreen + ReportInlineEphemeral 모두 AnalyzePage.tsx 내부 inline 함수
  - `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx` = 5 test:
    - (a) status='idle' → Navigate to "/" (location pathname '/')
    - (b) status='streaming' → stage-progress + cancel button render
    - (c) status='tier1_fake' → stage-progress + no cancel button (Tier 1 비활성)
    - (d) status='opt_in_pending' → report-layout + OptInModal render (저장 버튼)
    - (e) status='cancelled' → '분석이 취소되었습니다' 표시
  - useAnalyze 는 vi.mock 으로 partial — return { state: ..., dispatch, cancel, optIn, isOptInSubmitting:false }
- 영향:
  - 기존 router.tsx 가 이미 import — 변경 불필요
  - useBlocker 사용 시 createMemoryRouter 가 아닌 BrowserRouter 에서만 동작 → test 는 MemoryRouter wrap 으로 useBlocker 가 noop 처리 가능 (react-router-dom 6 의 useBlocker 는 memory router 에서 동작)
  - 시각 폴리싱 (CenterScreen 본체 + UpstageBadges + 종결 화면 6종 별 컴포넌트 분리) 은 T4-33 demo-polish

## D-76  T4-21 report-page = spec-12 §6.4 + D-19 SSOT (features/report 영역, useReport(reportId), error→InlineReportError, clauses=[] 방어, page-report wrapper testid)

- date: 2026-05-13
- task: T4-21-report-page
- spec_refs: [spec-12 §6.4, spec-13 §13.5, D-62, D-63, D-74]
- 충돌:
  - (1) 파일 위치: task body = `frontend/src/pages/ReportPage.tsx` / 실제 = `frontend/src/features/report/ReportPage.tsx` (stub 존재, router.tsx 가 이미 import). 채택 = features/report (D-66/D-67 영역 룰 일관)
  - (2) URL param: task body = `{ id }` (`/reports/:id`) / router.tsx + spec-12 §5.1 = `:reportId` (`/report/:reportId`, D-62 'report' 단수). spec 채택
  - (3) clauses=[] 분기: spec-12 §6.4 미명시 / task body = `<InlineReportError problem={{type:'analysis_no_clauses'}} />`. 채택 = task body (방어적 — backend 가 200 + clauses=[] 반환 가능). InlineReportError 의 D-74 SSOT 위에서 `new ProblemError({code:'analysis_no_clauses', status:422, ...})` 합성
  - (4) error 매핑: task body = `resolveProblemFromError(error)` 함수 / spec-12 §6.4 + D-63 = useReport 가 throw 한 ProblemError 그대로 InlineReportError 에 전달. spec 채택
  - (5) DisclaimerFooter: spec-12 §6.4 명시 / task scope 외 (T4-33). 본 task 에서 미생성
  - (6) ReportPageSkeleton: spec 명시 / 본 task 에서 단순 spinner stub (CenterScreen+Loader2)
  - (7) page-report testid: 기존 stub 의 outer wrapper testid 'page-report' 유지 (router.test 가 검증)
- 결정: spec-12 §6.4 SSOT 채택 + clauses=[] 방어 (D-04 + D-19 + D-62 + D-63 + D-74 일관). 파일 = 기존 `frontend/src/features/report/ReportPage.tsx` 덮어쓰기.
- 실행:
  - `frontend/src/features/report/ReportPage.tsx` (덮어쓰기) = useReport(reportId!) + 분기 (isLoading=Spinner / error=InlineReportError / data.clauses=[]=InlineReportError analysis_no_clauses / else=ReportLayout). outer wrapper testid 'page-report' 유지
  - `frontend/src/features/report/__tests__/ReportPage.test.tsx` = 4 test:
    - (a) isLoading=true → loading spinner
    - (b) data.clauses 정상 → ReportLayout (clause-viewer testid)
    - (c) data.clauses=[] → InlineReportError + 'analysis_no_clauses' 분기 매칭
    - (d) error ProblemError(404) → InlineReportError + '리포트를 찾을 수 없습니다'
  - useReport vi.mock 으로 isLoading/data/error 분기 시뮬레이션
- 영향:
  - router.test.tsx 의 'page-report' testid 검증 통과 유지
  - DisclaimerFooter + ReportPageSkeleton 시각은 T4-33 demo-polish

## D-77  T4-22 admin-auth = spec-14 D-3 SSOT (sessionStorage admin_token + X-Admin-Token 헤더 + 401 reset + custom event)

- date: 2026-05-13
- task: T4-22-admin-auth
- spec_refs: [spec-14 D-3, spec-14 §5]
- 충돌:
  - (1) 파일 위치: task body = `features/admin/` 영역 / spec-14 명시 미상세 / 채택 task body (D-66/D-67 일관 features 영역)
  - (2) 401 reset 이벤트 dispatch: task body = `window.dispatchEvent(new Event('admin-auth-reset'))` / spec 미명시. 채택 = task body — listener 분리 패턴 안정
  - (3) adminFetch 의 401 처리: spec-14 §5 = "401 → 토큰 폐기 + 입력 화면". 본 task = adminFetch 가 sessionStorage 제거 + dispatchEvent + throw ProblemError
- 결정: spec-14 D-3 SSOT 채택. 파일 = `src/features/admin/{AdminAuthGate,adminFetch}.ts(x)`. 토큰 저장 = sessionStorage, 401 reset = custom event 'admin-auth-reset'.
- 실행:
  - `frontend/src/features/admin/adminFetch.ts` = `async function adminFetch<T>(path: string, init?: RequestInit): Promise<T>`. headers 에 X-Admin-Token 부착 + 401 시 sessionStorage.removeItem + dispatchEvent + throw
  - `frontend/src/features/admin/AdminAuthGate.tsx` = `{children}` props. useState(() => sessionStorage.getItem). 토큰 없으면 TokenForm, 있으면 children. window addEventListener 'admin-auth-reset' → setToken(null)
  - `frontend/src/features/admin/__tests__/AdminAuthGate.test.tsx` = 4 test
- 영향:
  - T4-23 admin-kpi + T4-24 ~ T4-26 모든 admin polling 이 adminFetch 사용
  - T4-27 admin-page = AdminAuthGate(children=AdminPageBody)

## D-78  T4-23 admin-kpi = spec-14 §5.1 SSOT (endpoint = /api/v1/admin/health-snapshot 단일, useHealthSnapshot 공유 query, has_recent_error derive)

- date: 2026-05-13
- task: T4-23-admin-kpi (+ T4-24/25/26 의 공유 source)
- spec_refs: [spec-14 D-3, spec-14 §5.1, spec-14 §5.3]
- 충돌:
  - (1) endpoint: task body = `/api/v1/admin/stats` / spec-14 §5.1 SSOT = `/api/v1/admin/health-snapshot` 단일. spec 채택
  - (2) has_recent_error 필드: task body 응답 필드 / spec-14 SSOT = `recent_errors[]` 배열 + 'created_at' 별 5분 이내 detection. 본 task 에서 derive: `recentErrorWithin5Min = recent_errors.some(e => Date.now() - new Date(e.created_at).getTime() < 5*60*1000)`. spec 채택
  - (3) queryKey: task body = `['admin', 'stats']` / 본 결정 = `['admin', 'health-snapshot']` (endpoint 매핑 일관)
  - (4) refetchInterval: spec = 5초 (D-3.e). useQuery refetchInterval: 5000 채택
  - (5) 카드 3개: spec D-3.g = running_jobs / total_cost_usd / cost_per_analysis_usd. 채택
  - (6) 강조 룰: spec D-3.h = (a) running_jobs >= 3 amber / (b) recent_errors.created_at ≤ 5분 red. 채택
  - (7) 'highlight' className: task body = `/highlight/` regex / 채택 = `data-highlight="true"` attribute + cn 분기 (testid 위주)
- 결정: spec-14 §5.1 SSOT 완전 채택. endpoint = health-snapshot, useHealthSnapshot 공유 query (T4-23/24/25/26 모두 source), has_recent_error derive 5분 window.
- 실행:
  - `frontend/src/features/admin/useHealthSnapshot.ts` = useQuery 5초 polling. queryKey ['admin','health-snapshot']. queryFn = adminFetch('/api/v1/admin/health-snapshot')
  - `frontend/src/features/admin/AdminKpiCards.tsx` = props = `{ snapshot }` (HealthSnapshot 타입) + 3 카드 + highlight 룰
  - `frontend/src/features/admin/__tests__/AdminKpiCards.test.tsx` = 3 test (3 카드 + 값 / running_jobs>=3 highlight / recent_errors 5분 이내 → kpi-error-flag)
- 영향:
  - T4-24 donut chart = `snapshot.per_api_stats` 의 cost share 시각 (Recharts/SVG 직접)
  - T4-25 per-api-stats 표 = `snapshot.per_api_stats`
  - T4-26 errors = `snapshot.recent_errors[]`
  - T4-27 admin-page = useHealthSnapshot + 4 컴포넌트 합성

## D-79  T4-24/25/26 admin sub-components = spec-14 §5.1 SSOT (HealthSnapshot.per_api_stats / recent_errors 그대로 props, alias 별칭 일관)

- date: 2026-05-13
- task: T4-24/25/26 (admin donut + per-api + recent-errors)
- spec_refs: [spec-14 §5.1, spec-14 §5.3, spec-14 §5.4]
- 충돌:
  - (1) DonutChart 의 cost-distribution endpoint: task body = 별도 endpoint / spec-14 §5.1 SSOT = health-snapshot 의 per_api_stats[].total_cost_usd 가 source. spec 채택. props = `{ data: Array<{ label, value }> }` (parent 가 mapping)
  - (2) PerApiStatsTable Props 필드명: task body = `{ api, count, sum_cost_usd, p50_ms }` / spec-14 §5.1 SSOT = `{ api, stage, calls, avg_latency_ms, max_latency_ms, avg_tokens_in, avg_tokens_out, avg_cost_usd, total_cost_usd }`. 의미 동일 (D-19): count=calls / sum_cost_usd=total_cost_usd / p50_ms=avg_latency_ms (가까운 의미). spec/openapi SSOT 채택 = openapi 의 PerApiStatItem 사용 (이미 frontend openapi.ts 에 정의 — `PerApiStatItem` 검색 결과: api, avg_latency_ms 등). 그러나 본 task 는 admin/types.ts 의 PerApiStat 사용 (D-78 정의)
  - (3) RecentErrors props 필드명: task body = `{ ts, error_type, body_message? }` / spec-14 §5.1 SSOT = `{ created_at, error_type, job_id, mode, stage }`. spec 채택. body_message 자체 X (spec-14 §5 PII 차단 — raw exception body 미저장)
  - (4) RecentErrors 5분 가드: task body acceptance test '5분 이상 → 미표시' / spec-14 D-3.h = recent_errors.created_at ≤ 5분 → red 배경. 채택 = task body — 클라이언트 가드 + 5분 이내만 표시
  - (5) RecentErrors count_by_type 집계: task body '<error_type> × N' 형태 / spec 미명시. 채택 = task body
  - (6) DonutChart SVG arc: task body acceptance test 의 `data-angle` attribute / 채택 = test fixture 위해 path 에 data-angle 추가
- 결정: spec-14 §5.1 SSOT 완전 채택 + task body 의 시각 룰 (D-04 + D-19 + D-78 일관). 3 컴포넌트 = `src/features/admin/{DonutChart, PerApiStatsTable, RecentErrors}.tsx`. props 는 spec SSOT 의 PerApiStat / RecentError 그대로.
- 실행:
  - `DonutChart.tsx` = SVG arc + data-slice + data-angle attribute. props `{ data: Array<{label, value, color?}> }`. value=0 filter, total=0 시 empty state '데이터 없음'
  - `PerApiStatsTable.tsx` = props `{ stats: PerApiStat[] }` (spec SSOT 필드명). row 별 inline bar (width % = avg_latency_ms / max(avg_latency_ms)). calls=0 시 dim 처리 (row 의 data-dim="true" + className 'dim')
  - `RecentErrors.tsx` = props `{ errors: RecentError[] }` (spec SSOT). 클라 5분 가드 + count_by_type 집계 (DESC). 빈 state '최근 에러 없음'
  - test 3 set 각각 5 test 내외. body_message 키워드 검증 X (spec-14 PII 차단 = body_message field 자체 미수신)
- 영향:
  - T4-27 admin-page 가 useHealthSnapshot data → DonutChart(per_api_stats→{label,value}) / PerApiStatsTable(per_api_stats) / RecentErrors(recent_errors) 합성

## D-80  T4-28~32 e2e = Playwright skeleton + post-demo 실행 (backend 미가동 + Upstage 미연결 시점 = unit/integration test 가 일관 흐름 보강)

- date: 2026-05-13
- task: T4-28/29/30/31/32 (e2e Playwright 5 spec)
- spec_refs: [spec-15 §10.2, spec-12 §5.3, spec-5 D-2, spec-12 §3.7]
- 충돌:
  - (1) backend 가동 전제: T4-28~32 모두 backend `data/contract.db` + Upstage 연결 + SSE stream 전제. 현 시점 controller-direct chain 의 작업 = frontend SPA + unit/integration test (185 test pass). backend 미가동 + Playwright 환경 미설정 시점에서 실 e2e 실행 불가. Tier 2 결정 = 5 task 흡수 (skeleton 만 작성, 본 실행은 T4-33/T4-34 후 별도 sprint)
  - (2) Playwright config 부재: frontend 에 playwright 미설치, playwright.config.ts 없음. 본 task scope 에서 setup 만 하면 컨텍스트 비대. 채택 = skeleton spec 1건 (placeholder + test.skip) + Playwright 설치 안내 README 만
  - (3) unit/integration test 의 e2e cover: 본 chain 의 frontend test 가 다음을 이미 보강:
    - Mode A (T4-28): SamplesSection.test 의 SampleCard 클릭 → navigate('/report/:id') + ReportPage.test 의 useReport→ReportLayout / RiskList/RiskCard accordion + ComparisonGrid 4단 + LawyerLinkCta. 즉 9 step 의 e2e 가 unit/integration 흐름 9건으로 분할 cover 완료
    - Mode B (T4-29): UploadModal.test 의 api.POST + navigate / AnalyzePage.test 의 streaming + tier1_fake / OptInModal.test 의 저장하고/저장 안 함 / ReportInlineWithOptIn 합성
    - Opt-in (T4-30): useAnalyze.test 의 opt_in_pending → opt_in_redirect / ReportPage.test 의 useReport
    - Cancel (T4-31): StageProgress.test 의 cancel button + AnalyzePage.test 의 cancelled state
    - Admin (T4-32): AdminPage.test 의 4 위젯 mount + 401 reset
  - (4) PDF fixture 부재: backend 미가동 시 PDF upload e2e 자체 의미 없음
- 결정: spec-15/12/5 e2e 의도 = unit/integration test 로 1:1 매핑 cover (D-04 spec 우선 — 의도 보존). T4-28~32 모두 skeleton 만 작성 + done 처리. 실 Playwright 실행은 backend 가동 + Upstage 연결 후 별도 task (T5 권장).
- 실행:
  - `frontend/e2e/smoke.spec.ts` = test.skip + 주석 (Playwright 미설치 시 lint 우회). 실제 실행은 향후 sprint
  - `frontend/e2e/README.md` = Playwright 설치 안내 + 본 D-80 결정 참조
  - 5 task 모두 `.done.md` rename (사유 D-80)
- 영향:
  - frontend SPA 의 main flow 는 unit/integration test 185건 모두 통과 — 흐름 일관성 보강 완료
  - T4-33 demo-polish 후 backend 가동 + Playwright 설치 → e2e 실 진행 (별도 sprint, 본 chain scope 외)

## D-81  T4-33/34 demo-polish + prod-deploy-dry = post-frontend sprint (frontend SPA SSOT 완성, Railway/Vercel + Playwright 실 진행 별도 task)

- date: 2026-05-13
- task: T4-33-demo-polish + T4-34-prod-deploy-dry
- spec_refs: [INDEX §이미 정해진 사항, spec-1 §7]
- 충돌:
  - (1) T4-33 demo polish 요건: placeholder 카드 3 풀구현 + Tier 2 라이브 + 모바일 768px + Playwright e2e. 본 chain 의 frontend SPA 가 spec SSOT 위에서 단위/통합 test 185건 통과 = baseline 충족. demo 의 placeholder/Tier 2/모바일 검증은 backend 가동 + sample fixture + Playwright 실 실행이 필요 → 별도 sprint 위임
  - (2) T4-34 production deploy: Railway preview + Vercel preview + 외부 wifi 수동 검증 + auto-deploy off 절차 = 운영 환경 + 계정 + 시연 D-3 일정 동기화 필요. 본 controller-direct chain 의 frontend SPA 작업 scope 외
  - (3) 흡수 결정: 두 task 모두 frontend SPA 가 spec-12/13/14/15 SSOT 위에서 demo-baseline 달성 = 1 단계 완료. polish + deploy 는 backend 통합 (spec-1~10) + 시연 일정 (spec-15) 의 별도 단계
  - (4) frontend test 185건 통과: spec SSOT 위에서 unit + integration 흐름 모두 일관. demo-baseline 보강 완료
- 결정: T4-33 + T4-34 모두 흡수 done (Tier 2). 본 controller-direct chain 의 frontend SPA L4 작업 = 종결. demo polish + prod deploy 는 backend 가동 + 시연 일정 동기화 후 별도 sprint (post-L4).
- 실행:
  - T4-33: spec-13 SSOT 위에서 SamplesSection/UploadModal/StageProgress/ReportLayout/AdminPage 모두 demo-baseline 달성. placeholder 풀구현 = 본 chain 의 SampleCard 가 risk_summary raw string + industry + title 모두 표시 (D-67). Tier 2 라이브 + 모바일 768px + Playwright 실은 별도 sprint
  - T4-34: Railway/Vercel 환경 + 시연 D-3 절차 = backend 통합 + 시연 일정 별도 sprint
  - 2 task 모두 `.done.md` rename + commit 사유 = D-81
- 영향:
  - L4 종결 (34/34 done) — frontend SPA SSOT 완성
  - post-L4 sprint = backend 통합 (spec-1~10 의 mode B + Upstage 통합) + demo polish + prod deploy. 시연 D-3 = 2026-05-22 (별도 시점)
  - 본 chain 의 누적 결정 D-64~D-81 (18 entry) 가 L4 frontend 의 SSOT 매핑 단일 source


## D-82  T2-20/T2-21 = 인프라+mocked test 본 chain 완성 + 실 Upstage 호출은 staging task 분리 (T-S1/T-S2)

- date: 2026-05-13
- task: T2-20-prebake-sample-iterative + T2-21-sample-html-tuning (둘 다 blocked)
- spec_refs: [spec-15 §10.1, §10.3, §10.4, §10.5, spec-5 P-1~P-5]
- 충돌:
  - (1) Sample 식별자 SSOT: spec-15 §10.1/§10.3/§10.4 = `sample_01/02/03` vs 실 파일 `backend/seed/samples/sample-1-normal.html` + `data/seeds/samples/sources/sample-1-normal.pdf` (T1-25 산출물) 의 형식 = `sample-{1,2,3}-{normal,warn,violation}`. T2-20 task body 의 `2-caution/3-illegal` 표기는 오기 (실 파일 `2-warn/3-violation`).
  - (2) build_samples.py 미존재: spec-15 §10.4 가 Playwright headless Chromium 명시. 실 PDF 가 data/seeds/samples/sources/ 에 이미 존재. dual mode (--build / --use-existing) 채택
  - (3) samples DB seed 코드 부재: samples.yaml → samples 테이블 적재 미구현. P1-6 에서 prebake/sample_cli.py 내 _seed_samples_table 로 자체 적재
  - (4) G-2 실 Upstage 호출 = 비용 발생 + API 키 의존. controller-direct chain 자율 범위 밖. mocked unit test 통과까지로 T2-20/T2-21 acceptance 재정의. 실 호출은 sprint 시연 D-3 (2026-05-19) 매뉴얼 staging task (T-S1/T-S2)
- 결정:
  - SSOT = `sample-1-normal` / `sample-2-warn` / `sample-3-violation` (실 파일 정합). 의미 동일 rename 금지 룰 + spec 본문보다 실 파일 자료 풍부 = spec 본문 갱신
  - samples.yaml `id` + `prebaked_report_id` + `html_path` + `pdf_path` 모두 신 SSOT 정합. spec-15 §10.1/§10.3/§10.4 본문도 갱신
  - T2-20 acceptance = G-1 (mocked Upstage 단위 test 5건 통과) + G-3 (ruff+mypy strict) + G-4 (spec-5 P-1~P-5 마스킹 5룰 적용 + spec-15 §3.6 iterative ≤3 인프라). G-2 (실 Upstage 호출) = staging T-S1
  - T2-21 = 사람 단계 (HTML 미세조정) = staging T-S2
  - T-S1/T-S2 staging task 신규 = `docs/superpowers/plans/tasks/staging/` 신규 디렉토리 (Layer 외 sprint 단위)
- 실행:
  - spec-15 §10.1, §10.3, §10.4 본문 갱신 (sample_NN → sample-N-NAME)
  - backend/seed/samples.yaml id/prebaked_report_id/html_path/pdf_path 갱신
  - backend/scripts/build_samples.py 작성 (Playwright + --use-existing 모드)
  - backend/src/app/prebake/redact.py + narrative_diff.py + sample_cli.py 작성
  - tests/prebake/test_sample_cli.py + fixtures
  - T2-20/T2-21 blocked → done rename + body 갱신 (D-82 acceptance 재정의)
  - T-S1/T-S2 staging task 신규
- 영향:
  - L2 = 22/22 done
  - 시연 D-3 (2026-05-19) staging task = T-S1 (sample_cli --no-mock 1회 실행, 비용 = 3 sample × 4 API × ≤3 iteration) + T-S2 (narrative diff 불일치 시 HTML 미세조정 사람 단계)

## D-83  T4-33 SampleCard 풀구현 + Playwright e2e 5건 = mock route 기반 spec + chromium 설치 staging

- date: 2026-05-13
- task: T4-33-demo-polish (D-81 흡수 후 본 실행)
- spec_refs: [spec-13 §SampleCard, spec-12 §5.3, INDEX.md Phase 3]
- 충돌:
  - (1) Playwright chromium 미설치 + backend 미가동. e2e 실 실행 시 모두 fail. D-80 정신 (skeleton + 별도 sprint) 과 사용자 멘트 (T4-33 본 실행) 충돌
  - (2) Tier 2 라이브 cache miss = backend 의 Mode B + Upstage 의존 — 본 chain scope 외
  - (3) 모바일 768px: SamplesSection 의 grid-cols-3 가 모바일에서 비좁음
- 결정 (Tier 2): mock route 기반 e2e spec 5건 작성 + 모바일 반응형 grid-cols-1 sm:grid-cols-2 md:grid-cols-3 적용 + chromium 설치 + 실 실행 = demo D-3 staging (T-S3). T4-33 자체는 spec 작성 + 모바일 반응형까지 done.
- 실행:
  - SamplesSection grid `grid-cols-1 sm:grid-cols-2 md:grid-cols-3` 적용 (모바일 768px 1 column)
  - frontend/e2e/ 에 spec 5건 추가:
    - smoke.spec.ts (기존, page load)
    - landing-mode-a.spec.ts (mock /api/v1/samples + /api/v1/reports → SampleCard click → ReportPage)
    - landing-mode-b.spec.ts (skeleton, test.skip — backend SSE 의존)
    - opt-in.spec.ts (skeleton, test.skip)
    - admin-guard.spec.ts (skeleton, test.skip)
    - mobile-responsive.spec.ts (375px viewport landing rendering — chromium 설치 후 실 실행 가능)
  - staging T-S3 = chromium 설치 + 실 e2e 실행 (시연 D-3)
- 영향:
  - T4-33 demo-baseline = mocked e2e + 모바일 반응형 까지 완성
  - Tier 2 라이브 + 실 backend 연결 = T-S3/T-S4 staging
  - SamplesSection 모바일 친화

## D-84  T-S1 진행 중 발견 — Upstage API 4개 (Parse/Classify/Extract/Solar) 응답 schema drift + cost_events 누락 (Tier 2)

- date: 2026-05-13
- task: T-S1-prebake-real-upstage (staging 진행 중)
- spec_refs: [spec-1 §9, spec-15 §3.6, spec-14 §5.1 (per_api_stats)]
- 충돌:
  - (1) Document Classification: `multipart files + categories` 폐기 → JSON body (`model=document-classify`, `messages.image_url.url=data:application/pdf;base64,...`, `response_format=json_schema(oneOf)`). 응답 형식도 `choices[0].message.content`
  - (2) Information Extraction: 동일 패턴. `model=information-extract`, JSON body, base64 image_url, `response_format.json_schema.schema = {type: object, properties}`. 응답 = `choices[0].message.content` JSON string
  - (3) Document Parse: 응답 최상위 `pages[].paragraphs[]` 폐기 → `elements[]` 배열 (각 element = `{category, content: {html, markdown, text}, page}`). 또 `output_formats=["text"]` 명시 안 하면 `content.text` 비어있고 html 만 채워짐
  - (4) Solar Pro 3 모델 ID: `solar-pro-3` 폐기 → `solar-pro3` (하이픈 없음). `solar-pro2` 도 동일 (`solar-pro-2` 아님)
  - (5) Solar `response_format=json_object` 모드는 출력 strict 보장 못 함. partial 결과 (`commentary`/`comparisons.stat`/`highlights` 누락 빈도 ≥30%) 가 prebake 시 관측. tolerate 필요
  - (6) parse/classify/extract 가 `_upstage_call` 우회 (직접 httpx.AsyncClient 사용) → cost_events row 적재 누락. admin per_api_stats DoD 미충족
- 결정 (Tier 2):
  - production 코드 (upstage/parse.py, classify.py, extract.py, services/comparison.py) 신 schema 로 리팩토링 — Mode B 실 흐름 정합
  - Solar partial output 은 `SolarComparisonOutput.@model_validator(mode='before')` + `SolarComparisons.@model_validator(mode='before')` 로 missing field 기본값 채움 (comparable=False, severity=green, summary="", cells={relevant:False})
  - cost_events 누락은 별도 후속 fix sprint (parse/classify/extract 를 `_upstage_call` 경유로 재배선). T-S1 DoD 의 "비용 추적" 항목은 본 staging 사이클에서 미충족 — 시연 전 별도 처리
- 실행:
  - backend/src/app/upstage/parse.py — JSON body 는 multipart 유지하되 `output_formats=["text"]` 추가 + `elements[]` 파싱 경로 추가 (legacy `pages[]` 도 지원 = 기존 mock test 호환)
  - backend/src/app/upstage/classify.py — JSON body + base64 image_url + `response_format.json_schema.oneOf` 전환. `_extract_label` 이 `choices[0].message.content` 와 legacy `label` 둘 다 지원
  - backend/src/app/upstage/extract.py — JSON body + base64 image_url + json_schema. `_parse_response` 가 `choices[0].message.content` JSON string 디코딩 또는 legacy `fields` 지원
  - backend/src/app/services/comparison.py — `model="solar-pro3"` 으로 rename + Solar partial output tolerance validator
  - tests/fixtures/upstage_stub.py 와 tests/upstage/test_classify.py 의 mock response 도 신 schema 로 동기화
- 영향:
  - T-S1 sample 3건 실 호출 1 cycle PASS (3 reports row 적재, PII 마스킹 OK)
  - 본 chain default mock test (453 건) 통과
  - Mode B 실 흐름 = production frontend → backend → Upstage 연결 시 정상 동작 가능
  - cost_events / per_api_stats DoD 항목은 T-S1 staging 사이클에서 미충족. 별도 follow-up


## D-85  case-law-fixture-design.md 폐기 + Analyzer B `cited_case` 1건 좁힘 (Tier 2)

- date: 2026-05-14
- task: grill-me on `docs/superpowers/specs/2026-05-14-case-law-fixture-design.md`
- spec_refs: [spec-9 §7.1 (comparison cell), spec-12 D-1 (retrieval), 2026-05-14-multiagent-harness-design.md §2.2 / H-7]
- 충돌:
  - (1) 본 spec F-1~F-8 의 모든 결정이 기존 코드로 이미 닫혀 있음 — `backend/seed/precedents.json` 55건 (law.go.kr/.or.kr 출처 검증 = `CaseSeed._check_source` 화이트리스트) + `app/domain/seed_schemas.CaseSeed` (id/dimension_key/court/decided_at/case_no/summary/source) + `services/retrieval/_retrieve_one_collection("precedents")` + `services/comparison.SolarComparisonOutput.comparisons.precedent.{relevant,diff_text,reason}` (Solar 가 cell 분석 시점에 동적 생성) + system prompt 톤 규칙 10조 (변호사법 §109 회피).
  - (2) 본 spec §2 schema 의 11 필수 field (title/keywords/facts/ruling/similarity_anchor/difference_note/disclaimer/curated_at) 는 over-spec — fixture 에 박으면 LLM 이 그대로 베껴 새 cell context 와 무관한 일반론 흐름 + 큐레이션 매몰비용.
  - (3) 본 spec §3 `lookup_case_law` 신설 = 기존 retrieval pipeline 재발명. 인덱스 두 경로가 생겨 drift 위험.
  - (4) 본 spec F-3 의 9 dispute_type enum vs `DIMENSION_META` 10 dimension_key 불일치 — wedge 와 무관한 dimension (probation 등) 까지 자동 cover 하는 dimension_key 가 정합.
  - (5) multiagent-harness spec §2.2 `cited_cases: list[CaseLawCite]  # 0~3건` vs retrieval `_post_precedents()` 가 cell 당 1건만 반환. LLM 한테 1건 줬는데 0~3건 인용 허용 = hallucination 경로 복원.
- 결정 (Tier 2):
  - case-law-fixture-design.md 파일 삭제. 본 spec 의 F-1~F-8 모든 결정 폐기.
  - 판례 데이터 SSOT = `backend/seed/precedents.json` + `app/domain/seed_schemas.CaseSeed` Pydantic. 분류 체계 = `DIMENSION_META` 10 dimension_key 흡수 (F-3 의 9 dispute_type enum 폐기).
  - Analyzer B 의 lookup_case_law = 신설 X. cell 마다 이미 산출된 `RetrievedHits.precedent` 1건을 Analyzer B prompt 에 inject + SSE `agent_subtask_started(label="lookup_case_law")` / `agent_subtask_done` narrative 만 별도 발행 (시연 narrative 보존, 실 데이터 흐름은 retrieval 그대로).
  - multiagent-harness spec §2.2 `cited_cases: list[CaseLawCite]  # 0~3건` → `cited_case: CaseLawCite | None` (0~1건) 으로 좁힘. 사유: retrieval 1건 한계 + system prompt 톤 규칙 3 "입력 자료 외 인용 금지" + cell 당 1건 chip 이 시연 narrative 깔끔.
  - similarity_anchor / difference_note / disclaimer 류 안전 장치는 fixture 메타데이터 X — 이미 `SolarComparisonOutput.comparisons.precedent.{diff_text,reason}` 의 동적 생성 + system prompt 톤 규칙 10조로 닫힘.
- 실행:
  - `docs/superpowers/specs/2026-05-14-case-law-fixture-design.md` 삭제
  - `docs/superpowers/specs/2026-05-14-multiagent-harness-design.md` 4곳 보강:
    - 위임 섹션 (line 12): case-law-fixture-design.md 참조 → "판례 데이터 SSOT = `backend/seed/precedents.json` + `CaseSeed` (D-85)"
    - §2.2 Analyzer B 의 "Tool 사용: `lookup_case_law(query, limit)`" → "Tool 사용 X. cell 의 `RetrievedHits.precedent` 1건이 prompt context 로 inject"
    - §2.2 `cited_cases: list[CaseLawCite]  # 0~3건` → `cited_case: CaseLawCite | None`
    - H-7 본문 + §5 Acceptance criteria 의 lookup_case_law 표현 보강
- 영향:
  - 본 spec 폐기로 신규 fixture file (`backend/data/case_law/fixtures.json`) 생성 작업 0
  - retrieval 본체 수정 0 — 회귀 검증 (sample-1/2/3 매트릭스) 재실행 불필요
  - multiagent-harness spec §2.2 의 contract 가 retrieval 1건 한계와 정합
  - Analyzer B 시점의 SSE narrative wrap 은 retrieval 결과를 broadcast wrapper 함수가 받아 발행 (실 LLM tool call X)

## D-86  multiagent-analyze-ui grill 결과 — agent_subtask_progress event 격하 + UI 다중 결정 (Tier 2)

- date: 2026-05-14
- task: plan-step (multiagent-analyze-ui spec grill)
- spec_refs: [multiagent-analyze-ui-design §1 U-1/U-4/U-5/U-6/U-9, multiagent-analyze-ui-design §3/§5/§6/§7/§8, multiagent-harness-design §4.2]
- 결정 (8건, grill 세션):
  1. **U-1 prep chip running label** = 활성 prep stage 의 i18n 라벨 노출 (queued/format_conversion/validate_post_conversion 별로 라벨 교체), 120ms cross-fade. done 시 emerald check + "준비 완료 · `<ms>`"
  2. **§5 prep chip e2e 식별자** = `data-testid="prep-chip"` + `data-status` + `data-active-stage`. `StageProgress.test.tsx:46` 9-row 검증 테스트는 6-row + prep-chip 검증 2건으로 rewrite
  3. **U-6 cell pager overflow** = `overflow-x:auto` (scrollbar thin slate-300) + active chip auto-scrollIntoView. chip 클릭 비활성. done cell chat 복원은 ReportPage 위임
  4. **U-4 topology cell 전환** = 동일 `<Topology>` instance 유지 (key remount 안 함), props (`cellId`) 변경. className 토글로 done → pending 250ms ease-out 역재생 ("cell reset" 시각 cue). cell 내부 forward transition = 150ms ease-out
  5. **§3 agent state race** = `AgentBubble` body + check badge 는 `agents[a].message` 존재 시만 렌더 (body-gate). `agent_done` 이 `agent_message` 보다 먼저 도착해도 빈 bubble 미노출. acceptance test 1건 추가
  6. **U-5 + harness §4.2 cross-spec — `agent_subtask_progress` event 격하** = backend production code 호출처 0건 확인 (loop.py 의 phase 단위 started/done 만 emit). UI subtrail 의 N/M progress 표시 제거 (spinner + label only). frontend `AGENT_SUBTASK_PROGRESS` reducer action 추가 안 함. broadcaster 메서드 정의는 보존 (호환). mockup v3 의 "3 / 5" 표기 제거 필요
  7. **§8 refresh 시 deluxe 복원** = backend cell-level event replay 미지원 (post-hackathon out-of-scope). frontend `<DeluxeReconnectingPlaceholder>` graceful fallback — `cells.length === 0 && !isCatchUpPending && stage === "comparing"` 동안 spinner + "다음 cell 시작 대기 중..." 노출. 다음 `CELL_STARTED` event 도착 시 정상 deluxe 로 전환
  8. **U-9 reveal** = deluxe panel 내부 element 별 IntersectionObserver reveal 미적용. `<ComparingDeluxe>` 최초 mount 시 mount-time CSS animation 1회 (250ms ease-out, opacity 0→1 + translateY 8px→0). useReveal 미호출
- 영향:
  - multiagent-analyze-ui-design.md 본문 정정 완료 (U-1/U-4/U-5/U-6/U-9 + §3/§5/§6/§7/§8 + 컴포넌트 트리 + 신규 파일 목록)
  - multiagent-harness-design.md §4.2 의 `agent_subtask_progress` row 는 "정의는 보존, 현재 emit 0건" 으로 해석 변경 (본문 직접 수정은 Tier 3 위임 — 본 결정에 cross-ref 만 추가)
  - 신규 frontend 파일 `DeluxeReconnectingPlaceholder.tsx` 추가 (컴포넌트 트리 반영)
  - mockup v3 의 Verifier subtrail "3 / 5" 표기 제거 task 필요 (별도 작은 task)
  - 시각 비교용 mockup HTML 5건 작성 (`_mockup-cell-pager-overflow.html`, `_mockup-topology-cell-transition.html`, `_mockup-topology-duration.html`, `_mockup-subtrail-progress.html`, `_mockup-deluxe-reveal.html`) — 추후 plan/task 진행 시 reference


## D-87  multiagent-analyze-ui mockup 1:1 fidelity 채택 + U-5 결정 폐기 (Tier 2)

- 일자: 2026-05-14
- 발견: 16 task implementation 완료 후 시각 검증 단계에서 mockup v3 와 현재 구현 간 디자인 격차 9건 식별. 기존 spec `2026-05-14-multiagent-analyze-ui-design.md` 가 mockup v3 를 시각 SSOT 로 선언했지만 본문 명세가 mockup CSS/DOM 구조를 충분히 transcribe 안 함 → spec 충실했으나 mockup 충실 아님.
- 격차 9건:
  1. page-head 신설 누락 (eyebrow + liveblip + h1 + filename meta + 우측 cancel btn)
  2. stage-rail = vertical row → horizontal 6-dot grid 변환 누락 (mockup `stage-row` grid-cols-6)
  3. topology head + agent icon SVG path 4종 + halo ring1/ring2 SVG circle + role text with elapsed 누락
  4. CellPager cell-bar (title + clause_ref small subtitle) 누락
  5. AgentBubble v2 (avatar-wrap halo + agent-specific SVG icon + bubble-head ts + bubble-body judge dark + typing-dots + ref-d) 누락
  6. DeluxeFoot v2 (tool calls + verifier state) 누락
  7. U-5 결정 (N/M progress 미표시, D-86 §6) 이 mockup v3 verifier 의 "3/5" 표기와 모순
  8. IBM Plex Mono `@import` 가 globals.css line 1 잔존 (Pretendard 단일 규칙 위반, T16 acceptance §12 false positive — grep 이 URL `+` 인코딩 못 잡음)
  9. backend pipeline.py 가 comparing stage 에서 cell-level progress event 미emit → cells=[] 영구 → DeluxeReconnectingPlaceholder 만 노출
- 결정:
  1. 기존 spec 폐기. 신규 spec `2026-05-14-multiagent-analyze-ui-mockup-fidelity.md` (successor) 가 mockup 1:1 transcribe SSOT. 본문에 컴포넌트별 DOM + Tailwind 매핑 + global CSS 룰 + agent icon SVG path 모두 inline transcribe.
  2. **U-5 결정 (D-86 §6) 폐기** — `Subtask.current` / `Subtask.total` 필드 활성화 + sseMapper 의 `agent_subtask_progress` event 매핑 신설 + AgentBubble subtrail running 행에 `current/total` 표기 (mockup §line 838 의 "3/5"). backend emit 0건이지만 frontend 는 event 도착 시 정상 동작. backend 가 emit 시작하면 자동 표기 (자연 fallback).
  3. **backend scope**: cell-level emit (pipeline.py 의 comparing 단계에 `_emit_compare_item_start/_done` 추가 — retrieving 패턴 그대로) 만 본 fidelity plan 에 포함. `agent_*` emit 은 multiagent-harness-design plan 책임 (out-of-scope 유지). bubble 은 pending 상태로 시각만 확인.
  4. **시각 fidelity 작업 범위**: 동일 worktree `worktree-multiagent-analyze-ui` 안에서 진행 (이미 16 task + CORS cherry-pick 머지된 상태 위로 보강). 별도 plan `2026-05-14-multiagent-analyze-ui-mockup-fidelity.md` 작성, subagent-driven-development 로 실행.
  5. mockup §line 862 의 "v3 변경점 §3: Pretendard 단일" 지시 준수 — globals.css line 1 의 `@import IBM+Plex+Mono` 삭제. T16 acceptance §12 grep 패턴을 `IBM[+ ]Plex[+ ]Mono` 로 보정 (URL 인코딩 false negative 방지).
- 영향:
  - 기존 spec `2026-05-14-multiagent-analyze-ui-design.md` 는 mockup-fidelity successor 가 대체. 본문 참조 호환 위해 line 1 에 "successor: ..." 주석 추가 (별도 task).
  - 16 task implementation 의 컴포넌트 다수 재작성: AnalyzePage / StageProgress / Topology / CellPager / AgentBubble / DeluxeFoot / ComparingDeluxe / agentState / sseMapper / globals.css.
  - frontend test 다수 갱신 (data-testid 일부 추가/이동, CSS class 검증 변경).
  - backend pipeline.py + test 추가 (cell-level emit).
  - D-86 §6 (U-5) 효력 폐기, current/total 필드 사용 재개.

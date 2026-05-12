# Layer 4 — Frontend & Demo Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development`. 본 layer 의 UI task 는 DoD 게이트에 *Playwright 스크린샷* 추가 (M-3). worktree 동시 3, 단 페이지 단위 task 는 sequential (componentpedia → 페이지 조립).

**Goal:** spec-12 + spec-13 + spec-14 admin SPA + E2E. (1) React Router 4 페이지 (Landing / Analyze / Report / Admin) + (2) AnalyzeState reducer + useSseSubscription + (3) 분석 lifecycle (12 status discriminated union) + (4) 도메인 컴포넌트 4종 (RiskCard / ComparisonGrid / ComparisonRow / AnchoredClause) + RiskSummaryLine + (5) 4단 비교 펼침 (Radix Accordion + uni-directional sync) + (6) useTierOneFakeStream 15초 사실적 + (7) OptInModal beforeunload + useBlocker + (8) admin SPA route + 5초 polling + KPI 카드 + donut chart SVG + per_api_stats + (9) E2E Playwright Mode A + Mode B happy path + (10) 데모 polish (demo/index.html baseline 이상). 본 layer 종료 = 제출 가능 상태.

**Architecture:** React Router v6 + 페이지 4종 (Landing / Analyze / Report / Admin). 분석 lifecycle = `useReducer` 단일 + AnalyzeState 12 status discriminated union. SSE = native EventSource + `useSseSubscription` custom hook (receivedTerminal + manuallyClosed). server GET 3종 (samples / reports / config) = TanStack Query `staleTime: Infinity`. POST 3종 (jobs / cancel / opt-in) = reducer 내부 직접 fetch + AbortController. 4단 비교 펼침 = Radix Accordion `type=single collapsible` + open → ClauseViewer `useLayoutEffect` container scroll + hover → data-active anchor. ClauseViewer = 텍스트 재구성 (`<p data-clause>` + `<mark severity>`). ReportLayout 추출 (3개 페이지 공유: ReportPage / ReportInlineWithOptIn / Mode A samples).

**Tech Stack:** React 18, TypeScript strict, Vite, React Router v6, TanStack Query, openapi-fetch (Layer 3 산출), Radix Accordion/Dialog/Tabs/Tooltip (Layer 0 shadcn), Tailwind v3, cva, Playwright (E2E). 차트는 native SVG (donut/bar 직접 구현 — recharts/chart.js 미도입).

## 포함 Spec

| Spec | 적용 범위 |
|---|---|
| spec-12 (frontend-architecture) | 전체 — Router + 페이지 4종 + AnalyzeState reducer + useSseSubscription + ProblemDetails middleware + cache + 라우팅 정책 (Mode A push / Mode B replace / 종결 replace) + double-submit 방어 + beforeunload + useBlocker |
| spec-13 (ui-interactions) | 전체 — ClauseViewer + RiskCard + ComparisonGrid/Row + AnchoredClause + StageProgress + ItemDrilldown + useTierOneFakeStream + OptInModal + LandingPage Upload-first + ReportLayout 추출 + InlineReportError + RiskSummaryLine |
| spec-14 (observability) | §6 admin SPA — route /admin + Token auth (sessionStorage) + 5초 polling + KPI 3 카드 + donut SVG + per_api_stats 표 + recent_errors |
| spec-15 (domain-knowledge) | 시연 안전성 — sample HTML 3건 narrative 가 E2E happy path 의 ground truth |
| spec-16 (dev-and-test-strategy) | E2E Playwright + smoke test 패턴 |

## 산출 디렉토리 트리 (Layer 4 종료 시 신규)

```
frontend/src/
  routes.tsx                            # Router config — 4 페이지 + admin nested + NotFound
  pages/
    LandingPage.tsx                     # Upload-first + SamplesSection (skeleton 3)
    AnalyzePage.tsx                     # StageProgress + ItemDrilldown + useTierOneFakeStream + cancel CTA
    ReportPage.tsx                      # ReportLayout(ReportInlineWithOptIn=false) + InlineReportError + ClauseViewer + RiskList
    AdminPage.tsx                       # Token auth + 5초 polling + KPI + donut + per_api_stats + recent_errors
  features/
    analyze/
      AnalyzeState.ts                   # 12 status discriminated union
      reducer.ts                        # 순수 함수 reducer (AnalyzeEvent 12종 → state)
      events.ts                         # AnalyzeEvent 12종 (SSE 5 + tier1_fake 6 + user 1)
      useSseSubscription.ts             # EventSource native + receivedTerminal + manuallyClosed + isMountedRef + retry 정책
      useTierOneFakeStream.ts           # 15초 사실적 분배 (parsing 22% / retrieving 35% / 등) + clauses 자연 순서
      useAnalyze.ts                     # reducer + dispatch + POST fetch + AbortController + isSubmitting + cleanup
      tier1FakeTiming.ts                # stage 별 ms 분배 매트릭스 (single source)
    optin/
      OptInModal.tsx                    # dismiss=false + radio 제거 + 단일 source footer 버튼 2개
      OptionExplainer.tsx
      useOptInGuard.ts                  # beforeunload + useBlocker + sendBeacon
    report/
      ReportLayout.tsx                  # 3 페이지 공유 (Sticky AppHeader + 좌 ClauseViewer + 우 RiskList)
      ReportInlineWithOptIn.tsx         # AnalyzePage 종결 화면 (opt-in 결정 전)
      InlineReportError.tsx             # analysis_no_clauses 분기 + 변호사 CTA
      RiskSummaryLine.tsx               # "총 N 조항 검토 · 위반 X · 부합 Y" 1줄
      ClauseViewer.tsx                  # <p data-clause> + <mark severity> 재구성 + ClauseMetadataBadges
      PageNavBar.tsx                    # unique pages 만 prev/next jump
      RiskList.tsx                      # clauses red/amber 만, sortClauseCards
      RiskCard.tsx                      # clause prop + Accordion 1 collapsible + BADGE_LABEL
      ComparisonGrid.tsx                # clause prop + relevant=false 분기 + severity-aware empty panel + 변호사 CTA red/amber
      ComparisonRow.tsx                 # cell prop + 미가용 셀 한국어 라벨 + 출처 링크 .go.kr/.or.kr
      AnchoredClause.tsx                # hover → data-active anchor + container scrollTo + useLayoutEffect
      LawyerCTAPanel.tsx                # risk_summary prop + 외부 송출 (무료)
    stage/
      StageProgress.tsx                 # Vertical list <Task> 패턴 + 9 stage + 현재 expand + Tier 1 라벨 분기
      StageTask.tsx                     # 단일 stage 행 (label / progress / 시작시각)
      ItemDrilldown.tsx                 # retrieving stage 내 prev done + current running
      STAGE_LABEL_FALLBACK.ts           # 9 stage 한국어 hardcoded (server fail-safe)
    upload/
      UploadModal.tsx                   # multipart + double-submit 방어 (isSubmitting + AbortController + unmount cleanup)
    samples/
      SamplesSection.tsx                # 3 카드 + Skeleton 로딩
      SampleCard.tsx                    # title / industry / risk_summary / prebaked_report_id 라우팅
    admin/
      AdminAuthGate.tsx                 # 토큰 입력 + sessionStorage + X-Admin-Token 부착
      AdminDashboard.tsx                # 5초 polling + KPI 카드 + donut + per_api_stats + recent_errors
      AdminKpiCards.tsx                 # 3 카드 (running_jobs / total_cost_usd / cost_per_analysis_usd) + 시각 강조 룰 2개
      DonutChart.tsx                    # SVG path 직접 (api 별 비용 분포)
      PerApiStatsTable.tsx              # inline CSS bar (행별 latency 시각)
      RecentErrors.tsx                  # 5분 이내 + error_type 만
  hooks/
    useConfig.ts                        # placeholderData + retry 2 + hardcoded fallback (30MB/100p/5 ext)
    useSamples.ts                       # TanStack Query staleTime Infinity
    useReport.ts                        # TanStack Query staleTime Infinity, setQueryData hook
  layout/
    AppHeader.tsx                       # 로고 (push to /) + admin link gated
    AppShell.tsx
  lib/
    routing.ts                          # navigate 정책 (Mode A push / Mode B replace / 종결 replace)
    error-fallbacks.ts                  # 9종 FALLBACK 메시지
  e2e/
    mode-a-happy.spec.ts                # sample 1 → report 표시 → 4단 비교 펼침 → 변호사 CTA
    mode-b-happy.spec.ts                # PDF 업로드 → 9 stage 진행 → opt-in 모달 → 비공유 → report 표시
    optin-share.spec.ts                 # opt-in 공유 분기 + 새로고침 후 reports 영속
    cancel.spec.ts                      # cancel 버튼 → cancelled state
    admin.spec.ts                       # token 입력 → KPI 5초 갱신
```

## Task 목록

각 task 의 코드 + acceptance test + Playwright 스크린샷 baseline 은 `tasks/layer-4/T4-*.todo.md`.

| Task | 1줄 설명 | spec_refs | depends_on |
|---|---|---|---|
| T4-01-router-shell | `routes.tsx` + Router v6 + AppShell + 4 페이지 placeholder + NotFound + Mode A push / Mode B replace 정책 | spec-12 D-3, §5 | T3-21 |
| T4-02-analyze-state | `features/analyze/AnalyzeState.ts` 12 status discriminated union + `events.ts` AnalyzeEvent 12종 + `reducer.ts` 순수 함수 + reducer unit test (12 transition matrix) | spec-12 D-1 | — |
| T4-03-sse-hook | `useSseSubscription.ts` EventSource + receivedTerminal + manuallyClosed + isMountedRef + 5초 isCatchUpPending timeout + retry 정책 | spec-12 §4 | T4-02 |
| T4-04-tier1-fake | `useTierOneFakeStream.ts` + `tier1FakeTiming.ts` 15초 사실적 분배 (parsing 22% / extracting 8% / classifying 12% / retrieving 35% / comparing 18% / finalizing 5%) + clauses 자연 순서 + early return on empty | spec-13 D-4-ε | T4-02 |
| T4-05-optin-guard | `OptInModal.tsx` + `useOptInGuard.ts` beforeunload + useBlocker + sendBeacon + radio 제거 + 단일 source footer 버튼 2개 + 사전 경고 | spec-12 §3.6, spec-13 §7.5 | T4-02 |
| T4-06-useanalyze | `useAnalyze.ts` reducer + dispatch + POST fetch + AbortController + isSubmitting 방어 + cleanup + setQueryData hook (Tier 1 inline report → fake stream reveal source) | spec-12 D-1, D-2 | T4-02, T4-03, T4-04 |
| T4-07-useconfig-samples-report | `useConfig.ts` + `useSamples.ts` + `useReport.ts` TanStack Query staleTime Infinity + useConfig placeholderData + retry 2 + hardcoded fallback | spec-12 D-2 | T3-21 |
| T4-08-error-fallbacks | `lib/error-fallbacks.ts` 9종 FALLBACK 메시지 (server `title` 우선, fallback 매핑) | spec-12 D-4 | T3-01 |
| T4-09-stage-progress | `StageProgress.tsx` Vertical `<Task>` 패턴 + 9 stage + 현재 stage 만 expand + STAGE_LABEL_FALLBACK + Tier 1 분기 ("이미 분석된 결과 확인 중") + cancel 비활성 | spec-13 D-4 | T4-02, T4-04 |
| T4-10-item-drilldown | `ItemDrilldown.tsx` retrieving stage 의 prev done + current running 동시 표시 + 빈 상태 + totalItems guard | spec-13 D-4-ε | T4-09 |
| T4-11-upload-modal | `UploadModal.tsx` multipart + double-submit (isSubmitting + AbortController + cleanup 3중) + 30MB/100p/5 ext client-side 검증 + ProblemDetails 분기 표시 | spec-12 §3.7, spec-13 §15.4 | T4-06, T4-08 |
| T4-12-landing | `LandingPage.tsx` Upload-first + hero + SamplesSection Skeleton 3 + SampleCard (risk_summary 라벨) | spec-13 D-5, D-4-ε | T4-11, T4-07 |
| T4-13-clause-viewer | `ClauseViewer.tsx` 텍스트 재구성 (`<p data-clause>` + `<mark severity>`) + ClauseMetadataBadges + AnchoredClause sync (useLayoutEffect container scrollTo) | spec-13 D-1, D-3 | T4-01 |
| T4-14-page-nav | `PageNavBar.tsx` clauses 의 unique page 만 prev/next jump + currentPage useState lazy initializer | spec-13 §13.5 Q7 | T4-13 |
| T4-15-risk-list | `RiskList.tsx` + `RiskCard.tsx` clauses red/amber 만 + sortClauseCards (severity / clause_order) + BADGE_LABEL + 빈 리스트 안내 | spec-13 §6.2 | T4-13, T4-08 |
| T4-16-comparison-grid | `ComparisonGrid.tsx` + `ComparisonRow.tsx` clause prop + cell relevant=false 분기 (미가용 한국어 라벨) + severity-aware empty panel + 변호사 CTA red/amber + 출처 링크 .go.kr/.or.kr | spec-13 §7, §7.1 | T4-15 |
| T4-17-risk-summary-line | `RiskSummaryLine.tsx` "총 N 조항 검토 · 위반 X (red+amber) · 부합 Y" 1줄 + LawyerCTAPanel risk_summary prop | spec-13 §15, §15.2 | T4-15 |
| T4-18-report-layout | `ReportLayout.tsx` 3 페이지 공유 추출 (sticky AppHeader + 좌 ClauseViewer + 우 RiskList) + `ReportInlineWithOptIn.tsx` (AnalyzePage 종결 화면) | spec-13 §15 Q11 | T4-13, T4-15, T4-16, T4-17 |
| T4-19-inline-report-error | `InlineReportError.tsx` analysis_no_clauses + 변호사 CTA + 다른 RFC 7807 code 분기 9종 | spec-13 §13.5, spec-10 §9.4 | T4-18 |
| T4-20-analyze-page | `AnalyzePage.tsx` 조립 — UploadModal trigger 결과 → useAnalyze + StageProgress + Tier 1 fake 분기 + 종결 ReportInlineWithOptIn + OptInModal 표시 | spec-12 §5.3 | T4-06, T4-09, T4-10, T4-11, T4-18, T4-05 |
| T4-21-report-page | `ReportPage.tsx` URL `/reports/:id` → useReport → ReportLayout + InlineReportError 분기 | spec-12 §5.4 | T4-18, T4-19 |
| T4-22-admin-auth | `AdminAuthGate.tsx` 토큰 입력 + sessionStorage + X-Admin-Token 부착 + 401 → 게이트 reset | spec-14 D-3 | T4-07 |
| T4-23-admin-kpi | `AdminKpiCards.tsx` 5초 polling + 3 카드 + 시각 강조 룰 2개 (running_jobs ≥ 3 → 강조 / recent_errors ≤ 5분 → 강조) | spec-14 §5 | T4-22 |
| T4-24-admin-donut | `DonutChart.tsx` SVG path 직접 + api 별 비용 분포 (cost-distribution 응답) | spec-14 §5.2 | T4-22 |
| T4-25-admin-per-api | `PerApiStatsTable.tsx` inline CSS bar 행별 latency 시각 + count + sum_cost_usd | spec-14 §5.3 | T4-22 |
| T4-26-admin-errors | `RecentErrors.tsx` since_5min + error_type 만 (PII 미노출) | spec-14 §5.4 | T4-22 |
| T4-27-admin-page | `AdminPage.tsx` 조립 + 5초 polling cleanup + 첫 진입 시 token gate | spec-14 §6 | T4-23, T4-24, T4-25, T4-26 |
| T4-28-e2e-mode-a | `e2e/mode-a-happy.spec.ts` Playwright — sample 1 → /reports/:id → ClauseViewer 텍스트 표시 → RiskCard 클릭 → ComparisonGrid 펼침 → AnchoredClause hover sync → 변호사 CTA 클릭 (window.open mock) | spec-15 §10.2 sample 1 | T4-21, T4-20 |
| T4-29-e2e-mode-b | `e2e/mode-b-happy.spec.ts` Playwright — PDF 업로드 (sample-1-normal.pdf, sha256 unmatch 가공) → 9 stage event 순차 (stub Upstage 또는 실 backend) → done event → OptInModal → 비공유 선택 → ReportInlineWithOptIn 표시 | spec-12 §5.3 | T4-20, T4-28 |
| T4-30-e2e-optin-share | `e2e/optin-share.spec.ts` Mode B 의 opt-in=true 분기 → reports 영속 → 새로고침 후 GET /reports/:id 200 | spec-5 D-2, spec-12 Q6 | T4-29 |
| T4-31-e2e-cancel | `e2e/cancel.spec.ts` running 상태에서 cancel 버튼 → cancelled state + ProblemDetails 없음 | spec-12 §5.3, spec-8 §4.3 | T4-20 |
| T4-32-e2e-admin | `e2e/admin.spec.ts` token 입력 → KPI 5초 후 자동 갱신 (network intercept count) | spec-14 §6 | T4-27 |
| T4-33-demo-polish | `demo/index.html` baseline 이상 검증 — 시연 단축 placeholder 카드 3건 풀구현 + Tier 2 라이브 분석 흐름 추가 + 풍문 단계별 메세지 정렬 + 모바일 width 768px 검증 | INDEX §이미 정해진 사항 | T4-21, T4-20, T4-12 |
| T4-34-prod-deploy-dry | Railway preview deploy + Vercel preview deploy 가 실 endpoint hit + Mode A 시연 가능 + 시연 D-3 부터 auto-deploy off (Railway/Vercel 설정 변경) | spec-1 §7 | T4-33 |

총 34 task. batch:

- batch A (state + hooks): T4-02, T4-03, T4-04, T4-07, T4-08 (cap 3 동시)
- batch B (page primitives): T4-01, T4-06, T4-09, T4-10, T4-11
- batch C (clause + report 도식): T4-13, T4-14, T4-15, T4-16, T4-17
- batch D (page 조립): T4-05, T4-12, T4-18, T4-19, T4-20, T4-21
- batch E (admin): T4-22 → T4-23/T4-24/T4-25/T4-26 (parallel) → T4-27
- batch F (E2E): T4-28 → T4-29 → T4-30, T4-31, T4-32 (parallel)
- batch G (polish + deploy): T4-33 → T4-34

## Layer 4 DoD (멀티 게이트, UI 추가 = Playwright 스크린샷)

- [ ] **G-1 acceptance**: 모든 T4-* task acceptance test 통과 — 특히
  - reducer 12 transition matrix 단위 검증
  - useSseSubscription 정상 close vs network error 구분 (receivedTerminal + manuallyClosed)
  - useTierOneFakeStream timing 매트릭스 검증 (clauses=N 일 때 각 stage ms 합 = 15s)
  - OptInModal beforeunload + useBlocker + sendBeacon 동작
  - admin 5초 polling cleanup (unmount 시 interval 해제)
- [ ] **G-2 unit (frontend)**: `cd frontend && pnpm test` 통과 — vitest + React Testing Library + msw (server 측 stub)
- [ ] **G-3 lint/type**:
  - `pnpm lint && pnpm typecheck && pnpm format:check` clean
  - mypy/ruff (backend 미변경, 회귀 검사) clean
- [ ] **G-4 spec-checklist**:
  - spec-12 §5 의 4 페이지 ↔ Router config 1:1
  - spec-13 D-2 의 도메인 컴포넌트 4종 (RiskCard / ComparisonGrid / ComparisonRow / AnchoredClause) 실재
  - spec-13 §6 RiskCard clause prop + red/amber 만 + BADGE_LABEL
  - spec-13 §13.5 InlineReportError analysis_no_clauses 분기
  - spec-13 §15 HeroSummary 폐기 + RiskSummaryLine 1줄 신설 검증
  - spec-14 §5-§6 admin 4 컴포넌트 + 시각 강조 룰 2개
- [ ] **Playwright E2E**:
  - `pnpm exec playwright test` 5 spec 모두 통과 (mode-a / mode-b / opt-in-share / cancel / admin)
  - 스크린샷 baseline: LandingPage / AnalyzePage stage 3 / AnalyzePage stage 7 / ReportPage 4단 비교 펼침 / OptInModal / AdminDashboard 6 baseline 저장 + diff 0
- [ ] **demo polish**: `demo/index.html` baseline 과 실 frontend 가 시각 비교 시 동등 이상 (사람 검증 / 스크린샷 diff 50% 이내 acceptable)
- [ ] **시연 환경 검증**:
  - Railway production deploy 의 `/healthz` 200 + `/api/v1/config` 200 + `data/contract.db` + Chroma 정상 마운트
  - Vercel production deploy 의 SPA 라우팅 (deep link `/reports/sample-1`) 정상 + Pretendard 로드
  - Mode A 시나리오 (sample 클릭 → report) 외부 wifi 환경에서 통과
  - Mode B 시나리오 (PDF 업로드 → 분석) 외부 wifi 환경에서 30초 이내 분석 완료 (Upstage 정상 시)

## 제출 직전 체크리스트 (D-1 ~ D-0)

- [ ] 모든 Layer 0-4 DoD [x]
- [ ] auto-deploy off (D-3 부터, spec-1 grill 6 결정)
- [ ] `.env` production = 모든 필수 env (UPSTAGE_API_KEY / ADMIN_TOKEN / LIBREOFFICE_PATH) 영속
- [ ] `data/contract.db` 영속 디스크 mount (`/data/contract.db`) + prebake 산출물 (sample reports 3 + standard ≥18 + case ≥10 + stat ≥5) 영속
- [ ] Chroma 영속 (`/data/chroma/`) + 3 collection
- [ ] healthcheck PASS (Railway 자동 + Vercel 빌드 통과)
- [ ] 시연 reset 절차: cache_entries 의 sample 3 외 row + jobs/reports/cost_events 의 prebake 외 row 비우는 정리 SQL (`scripts/demo-reset.sh`)
- [ ] 시연 시나리오 리허설 (Mode A 1회 + Mode B 1회 + admin 1회) 외부 네트워크에서 통과

## 주요 의존 spec 인용

- spec-12 D-1: `AnalyzeState` 12 status — `idle / uploading / tier1_fake_stream / tier2_queued / tier2_running / tier2_done_pending_optin / tier2_done_opted_in / tier2_done_opted_out / tier2_cancelled / tier2_failed / tier1_completed / inline_report_error`
- spec-13 D-4-ε: `useTierOneFakeStream` 의 stage 별 ms 분배 = parsing 22% / extracting 8% / classifying 12% / retrieving 35% / comparing 18% / finalizing 5% (합 100%) × 15초. clauses.length=0 일 때 early return + StageProgress 가 직접 stage 비율로 fallback
- spec-13 §13.5 Q7: PageNavBar 의 unique pages = `Array.from(new Set(clauses.map(c => c.page))).sort((a,b)=>a-b)` — sparse 빈 페이지 통과 회피. currentPage useState lazy initializer = `() => unique[0]`
- spec-12 §4 Q5: SSE onerror 분기 — server 정상 close (EOF sentinel 수신 → receivedTerminal=true → manuallyClosed=true) vs 진짜 network error (둘 다 false 이면 retry 시도)
- spec-14 §6: admin SPA route 는 frontend Router v6 의 `/admin` (top-level route). NotFound 보다 우선. AppHeader 의 admin link 는 `import.meta.env.DEV` 또는 sessionStorage 토큰 존재 시만 표시
- spec-15 §10.2: sample-1 narrative ground truth — E2E (T4-28) 가 검증해야 할 risk_summary.total_clauses / red_count / amber_count / green_count 값이 일치

## 산출물 검증 명령

```bash
cd frontend
pnpm install
pnpm gen
pnpm typecheck
pnpm lint
pnpm test
pnpm exec playwright install --with-deps chromium
pnpm exec playwright test
pnpm build

# 프리뷰
pnpm preview --port 5173 &
# 다른 터미널에서 backend 가동
cd ../backend
uv run uvicorn app.main:app --workers 1 --port 8000 &
sleep 3

# 시연 시나리오 수동 검증
open http://localhost:5173/
# 1. Mode A: sample 1 클릭 → report 표시 → 4단 비교 펼침
# 2. Mode B: PDF 업로드 → 분석 → opt-in 모달 → 비공유 → report
# 3. Admin: /admin → 토큰 입력 → KPI

pkill -f uvicorn
pkill -f vite

# 최종 layer DoD
../scripts/verify-task.sh layer-4
echo "Layer 4 done — 제출 준비 완료"
```

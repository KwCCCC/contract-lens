# Spec 12 — Frontend Architecture

계약돋보기 frontend 의 *런타임 모델* + *모듈 boundary* 의 단일 진실 공급원. spec-1 §3 의 "Vite SPA + React + TS + shadcn + Tailwind + openapi-fetch" 스택을 기반으로, spec-10 (API contract) 과 spec-11 (design system) 이 닫은 결정을 *조립* 한다. spec-4 D-3 의 "Tier 1 hit 시 클라 fake 애니" 의 *위치·내용* 을 본 spec 가 닫는다.

본 spec 가 닫는 범위:
- 분석 lifecycle 의 client state machine 표현 (POST /jobs → SSE → done / opt-in / cancel)
- Tier 1 hit 의 fake 진행 흐름 (AnalyzePage 의 `tier1_fake` status + report.clauses 기반 reveal)
- server state 와 lifecycle state 의 boundary (TanStack Query vs useReducer 분리)
- 라우팅 + 페이지 4종 (`/`, `/analyze/:jobId`, `/report/:reportId`, NotFound) + push / replace 정책
- API 클라이언트 (openapi-fetch) + SSE 클라이언트 (EventSource native + Zod safeParse + terminal/manual close 구분)
- 타입 동기화 파이프라인 (`pnpm gen` + predev / prebuild)
- ProblemDetails 통합 에러 처리 + error_code → 한국어 메시지 lookup
- 폴더 구조 (feature folder + 공유 layer) + Vite plugin + env 변수 노출 룰
- double-submit / unmount race / opt_in_declined leave guard 의 client-side 안전 패턴

위임 (본 spec 가 닫지 않는 범위):
- 디자인 토큰 / primitive 컴포넌트 12종 / Pretendard subset → spec-11
- API 표면 (endpoint / Pydantic 모델 / SSE event payload / ProblemDetails namespace) → spec-10
- 도메인 패턴 컴포넌트 (RiskCard / ComparisonGrid / DistributionBar / AnchoredClause) / micro-interaction (호버 동기화 / accordion sync scroll) / `<Task>` 기반 SSE 진행률 UI 의 *위치·내용* → spec-13
- `useTierOneFakeStream` 의 timing curve / fake item 시퀀스의 *내용* (stage 별 weight / item 별 reveal 속도) → spec-13
- pipeline 본체 / SSE event 발송 시점 / OptInStore 의미 / `restore_report_for_live` walker → spec-8
- PII 마스킹 본체 / `redact_report` → spec-5
- test runner / lint / format / CI script → spec-16
- backend 의 OpenAPI / SSE schema export 의 pre-commit hook → spec-1 §7.bis + spec-10 §5.4

선행 spec 보정 필요 (본 spec 가 trigger):
- spec-4 §10.2 위임 표: spec-12 행에 "Tier 1 fake 진행의 위치·흐름" 1행 추가 (LandingPage `setQueryData` + router state → AnalyzePage `tier1_fake` 흐름이 spec-4 D-3 의 fake 애니 결정을 구체화)

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | 분석 처리 모델 | **단일 `useReducer` + 커스텀 SSE hook** + `AnalyzeState` discriminated union (12 status). POST /jobs 응답 (200 inline / 202 + job_id) → reducer dispatch. Tier 1 hit 은 `tier1_fake` status 로 9-12초 fake 진행 (spec-4 D-3 의 fake 애니 구체화). Tier 2 의 `streaming` 일 때만 `useSseSubscription` 이 EventSource open + 5종 event → dispatch. POST /cancel / /opt-in 도 reducer 내부에서 fetch 후 dispatch. reducer 는 순수 함수, navigation 모름. XState · TanStack Query 전면 모두 기각 |
| D-2 | server state 관리 | **TanStack Query (samples / reports/{id} / config 의 GET 3종만)**. POST 3종 (jobs / cancel / opt-in) 은 D-1 reducer 안 직접 fetch — useMutation 미도입. 전역 store (Redux / Zustand) 미도입. consent / opt-in 흐름 의 client state 는 reducer 와 sessionStorage. Tier 1 hit 의 inline report 는 `queryClient.setQueryData` 로 prefetch (fake stream 의 reveal 소스 + ReportPage cache hit). 모든 query `staleTime: Infinity` (immutable 자원). `useConfig` 는 non-blocking + hardcoded fallback |
| D-3 | 라우팅 + 페이지 구조 | **React Router v6 (react-router-dom)** + 페이지 4종. URL 전환은 컴포넌트 `useEffect` 가 reducer state 관찰 후 `navigate(...)`. **Mode A (SampleCard → ReportPage) = push** (사용자 명시적 탐색, 뒤로 = `/` 복귀). **Mode B (Upload → Analyze → Report) = replace** (중간 단계 history 미보존). **종결 화면 CTA = replace** (fail 화면 history 미보존). **헤더 로고 = push** |
| D-4 | API 클라이언트 + 타입 동기화 + 에러 처리 | (1) SSE = EventSource native + `receivedTerminal` / `manuallyClosed` 플래그로 정상 종료 vs 진짜 network error 구분. (2) 타입 생성 = `pnpm gen` (`openapi-typescript` + `json-schema-to-typescript` + `json-schema-to-zod`) + `predev` / `prebuild` 자동. gen 산출물 (`openapi.ts` / `events.ts` / `events.zod.ts`) **git 커밋** + CI drift 검증. (3) runtime 검증 = Zod (SSE / ProblemDetails 만). (4) ProblemDetails = openapi-fetch middleware 가 4xx/5xx 응답을 `ProblemError` 로 단일 throw. (5) 에러 메시지 = server `detail.title` / SSE `message` 우선 + client lookup fallback (`network_error` / `sse_malformed` / `http_error`) |
| D-5 | 폴더 구조 + 빌드 도구 + env | **Feature folder + 공유 layer 분리**. `src/features/{landing,samples,analyze,report}/` 가 페이지·hook·state 를 co-locate. 공유 = `src/{api,components/ui,components/layout,i18n,lib}/`. Vite plugin = `@vitejs/plugin-react` 만 (Tailwind v3 는 PostCSS). env = `VITE_API_BASE` 1개, `VITE_` prefix 룰. `@` alias = `src/`. dev proxy 미설정 (운영 동일 cross-origin 검증). test / lint / format = spec-16 위임 |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 2. 런타임 다이어그램

```
                                  ┌─ useQuery(['samples'])  ───────────────┐
                                  │  useQuery(['config'])   ───────────────┤  (placeholderData + fallback)
                                  │  useQuery(['report', id]) ─────────────┤
                                  │                                        ▼
[Browser]  ┌─────────────────────────────────────────────────────────────────────────────┐
           │  React + Vite SPA                                                            │
           │                                                                              │
           │  ┌─ Router (createBrowserRouter) ─────────────────────────────────────────┐ │
           │  │                                                                          │ │
           │  │  /                   /analyze/:jobId                /report/:reportId   │ │
           │  │  LandingPage         AnalyzePage                    ReportPage           │ │
           │  │  ├─ SamplesGrid      ├─ useAnalyze(jobId)           └─ useQuery         │ │
           │  │  │   └─ SampleCard   │   ├─ useReducer<AnalyzeState>                     │ │
           │  │  │       (push)      │   │  (tier1_fake 시 reportInline 보유)            │ │
           │  │  └─ UploadModal      │   ├─ useSseSubscription (streaming 만)            │ │
           │  │      ├─ POST /jobs   │   │   └─ EventSource → Zod safeParse → dispatch  │ │
           │  │      │  (AbortCtl)   │   ├─ useTierOneFakeStream (tier1_fake 만, spec-13) │ │
           │  │      └─ setQueryData │   ├─ useBlocker (opt_in_declined / opt_in_pending) │ │
           │  │         + sessionStorage  ├─ submit / cancel / optIn (fetch + dispatch)   │ │
           │  │                       │                                                   │ │
           │  │                       ├─ StageProgress (isCatchUpPending: spinner)        │ │
           │  │                       ├─ OptInModal (fileName + completedAt 컨텍스트)     │ │
           │  │                       └─ CancelButton                                     │ │
           │  └──────────────────────────────────────────────────────────────────────────┘ │
           │                                                                              │
           │  api/client.ts (openapi-fetch) — middleware throws ProblemError on 4xx/5xx   │
           │  api/sse.ts (EventSource wrapper) — receivedTerminal/manuallyClosed 플래그    │
           │                                                                              │
           └──────────────────────────────────────────────────────────────────────────────┘
                                              │
                                              ▼
                                  ┌─ Railway: FastAPI ──────┐
                                  │  spec-10 API contract   │
                                  └─────────────────────────┘
```

- *왼쪽 column* = D-2 의 server state cache. `useConfig` 는 fallback 의존
- *중간 column* = D-1 의 lifecycle state machine. 라우트 segment `:jobId` 가 새로고침 후 reducer 복원의 source. `tier1_fake` 는 LandingPage 의 `setQueryData` + sessionStorage 의 fileName 운반에 의존
- *오른쪽 layer* = D-4 의 API / SSE 클라이언트 + middleware

---

## 3. 분석 처리 모델 (D-1 본체)

### 3.1 AnalyzeState — discriminated union

```typescript
// frontend/src/features/analyze/state.ts
import type { JobStage, ReportResponse, ErrorCode } from '@/api/openapi';

export type ProgressItem = {
  id: string;
  label: string;
  status: 'queued' | 'running' | 'done' | 'failed';
};

export type AnalyzeState =
  | { status: 'idle' }
  | { status: 'uploading'; controller: AbortController }
  | { status: 'tier1_fake'; jobId: string; reportId: string; reportInline: ReportResponse;
      stage: JobStage; stageLabel: string; progress: ProgressItem[];
      itemsDone: number | null; itemsTotal: number | null;
      fileName: string; completedAt: Date }
  | { status: 'tier1_redirect'; reportId: string }
  | { status: 'streaming'; jobId: string; stage: JobStage; stageLabel: string;
      progress: ProgressItem[];
      itemsDone: number | null; itemsTotal: number | null;
      isCatchUpPending: boolean }
  | { status: 'cancel_requested'; jobId: string; stage: JobStage; stageLabel: string;
      progress: ProgressItem[]; isCatchUpPending: boolean }
  | { status: 'opt_in_pending'; jobId: string; reportInline: ReportResponse;
      fileName: string; completedAt: Date }
  | { status: 'opt_in_redirect'; reportId: string }
  | { status: 'opt_in_declined'; reportInline: ReportResponse; fileName: string }
  | { status: 'cancelled' }
  | { status: 'failed'; code: ErrorCode; stage: JobStage | null; message: string }
  | { status: 'gone'; message: string };
```

### 3.2 AnalyzeEvent — reducer 입력

```typescript
export type AnalyzeEvent =
  | { type: 'SUBMIT'; file: File; consent: true }
  | { type: 'TIER1_HIT'; reportId: string; report: ReportResponse; fileName: string }
  | { type: 'TIER2_ACCEPTED'; jobId: string; fileName: string }
  | { type: 'UPLOAD_FAILED'; code: ErrorCode; message: string }
  | { type: 'TIER1_FAKE_TICK'; stage: JobStage; stageLabel: string; item?: ProgressItem;
      itemsDone?: number; itemsTotal?: number }
  | { type: 'TIER1_FAKE_DONE' }
  | { type: 'SSE_STAGE'; stage: JobStage; stageLabel: string }
  | { type: 'SSE_PROGRESS'; item: ProgressItem | null; itemsDone: number | null;
      itemsTotal: number | null }
  | { type: 'SSE_DONE_PERSISTED'; reportId: string }
  | { type: 'SSE_DONE_INLINE'; report: ReportResponse; completedAt: Date }
  | { type: 'SSE_ERROR'; code: ErrorCode; stage: JobStage | null; message: string }
  | { type: 'SSE_CANCELLED' }
  | { type: 'CANCEL_CLICKED' }
  | { type: 'OPT_IN_SUBMITTED'; reportId: string }
  | { type: 'OPT_IN_DECLINED' }
  | { type: 'GONE'; message: string };
```

### 3.3 reducer — 순수 함수 (vitest 단독 검증)

```typescript
export function analyzeReducer(state: AnalyzeState, event: AnalyzeEvent): AnalyzeState {
  switch (state.status) {
    case 'idle':
      if (event.type === 'SUBMIT') return { status: 'uploading', controller: new AbortController() };
      return state;

    case 'uploading':
      if (event.type === 'TIER1_HIT') {
        // 즉시 tier1_redirect 가 아니라 tier1_fake 진입 — fake stream 시작
        return {
          status: 'tier1_fake', jobId: '', reportId: event.reportId, reportInline: event.report,
          stage: 'queued', stageLabel: '분석 요청 접수', progress: [],
          itemsDone: null, itemsTotal: null, fileName: event.fileName, completedAt: new Date(),
        };
      }
      if (event.type === 'TIER2_ACCEPTED') {
        return {
          status: 'streaming', jobId: event.jobId, stage: 'queued', stageLabel: '재연결 중',
          progress: [], itemsDone: null, itemsTotal: null, isCatchUpPending: true,
        };
      }
      if (event.type === 'UPLOAD_FAILED') return { status: 'failed', code: event.code, stage: null, message: event.message };
      return state;

    case 'tier1_fake':
      if (event.type === 'TIER1_FAKE_TICK') {
        return {
          ...state,
          stage: event.stage,
          stageLabel: event.stageLabel,
          progress: event.item ? mergeProgress(state.progress, event.item) : state.progress,
          itemsDone: event.itemsDone ?? state.itemsDone,
          itemsTotal: event.itemsTotal ?? state.itemsTotal,
        };
      }
      if (event.type === 'TIER1_FAKE_DONE') return { status: 'tier1_redirect', reportId: state.reportId };
      return state;

    case 'streaming':
      if (event.type === 'SSE_STAGE')   return { ...state, stage: event.stage, stageLabel: event.stageLabel, isCatchUpPending: false };
      if (event.type === 'SSE_PROGRESS') {
        if (event.item) {
          return { ...state, progress: mergeProgress(state.progress, event.item),
                   itemsDone: event.itemsDone, itemsTotal: event.itemsTotal, isCatchUpPending: false };
        }
        return { ...state, itemsDone: event.itemsDone, itemsTotal: event.itemsTotal, isCatchUpPending: false };
      }
      if (event.type === 'SSE_DONE_PERSISTED') return { status: 'opt_in_redirect', reportId: event.reportId };
      if (event.type === 'SSE_DONE_INLINE') {
        const fileName = sessionStorage.getItem(`job_${state.jobId}_filename`) ?? '업로드한 파일';
        return { status: 'opt_in_pending', jobId: state.jobId, reportInline: event.report,
                 fileName, completedAt: event.completedAt };
      }
      if (event.type === 'SSE_ERROR')      return { status: 'failed', code: event.code, stage: event.stage, message: event.message };
      if (event.type === 'SSE_CANCELLED')  return { status: 'cancelled' };
      if (event.type === 'CANCEL_CLICKED') return { status: 'cancel_requested', ...state };
      if (event.type === 'GONE')           return { status: 'gone', message: event.message };
      return state;

    case 'cancel_requested':
      if (event.type === 'SSE_CANCELLED') return { status: 'cancelled' };
      if (event.type === 'SSE_ERROR')     return { status: 'failed', code: event.code, stage: event.stage, message: event.message };
      return state;

    case 'opt_in_pending':
      if (event.type === 'OPT_IN_SUBMITTED') return { status: 'opt_in_redirect', reportId: event.reportId };
      if (event.type === 'OPT_IN_DECLINED')  return { status: 'opt_in_declined', reportInline: state.reportInline, fileName: state.fileName };
      if (event.type === 'GONE')             return { status: 'gone', message: event.message };
      return state;

    case 'tier1_redirect':
    case 'opt_in_redirect':
    case 'opt_in_declined':
    case 'cancelled':
    case 'failed':
    case 'gone':
      return state;
  }
}

function mergeProgress(items: ProgressItem[], incoming: ProgressItem): ProgressItem[] {
  const idx = items.findIndex(x => x.id === incoming.id);
  if (idx === -1) return [...items, incoming];
  return items.map((x, i) => i === idx ? incoming : x);
}
```

- `tier1_fake` 의 jobId 는 `TIER1_HIT` event 단계에서 알 수 없음 (LandingPage 가 sessionStorage 또는 router state 로 운반) — initial state 구성 시점에 채워짐 (§3.4 참고)
- `SSE_DONE_INLINE` 처리 시 sessionStorage 에서 fileName 복원 — Q8 결정
- `opt_in_declined` 가 reducer 의 종결 상태 — 새 event 무시. inline report 메모리만 유지

### 3.4 useAnalyze — 조합 hook

```typescript
// frontend/src/features/analyze/useAnalyze.ts
import { useReducer, useEffect, useRef, useState, useCallback } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useLocation } from 'react-router-dom';
import { api } from '@/api/client';
import { openSseStream } from '@/api/sse';
import { mapSseEventToAction } from './sseMapper';
import { analyzeReducer, type AnalyzeState } from './state';

type TierOneNavState = { tier1: true; reportId: string; fileName: string };

export function useAnalyze(jobIdFromUrl: string) {
  const location = useLocation();
  const qc = useQueryClient();
  const navState = location.state as TierOneNavState | null;
  const tierOneReport = navState?.tier1
    ? qc.getQueryData<ReportResponse>(['report', navState.reportId]) ?? null
    : null;

  const initial: AnalyzeState = tierOneReport
    ? {
        status: 'tier1_fake', jobId: jobIdFromUrl, reportId: navState!.reportId,
        reportInline: tierOneReport, stage: 'queued', stageLabel: '분석 요청 접수',
        progress: [], itemsDone: null, itemsTotal: null,
        fileName: navState!.fileName, completedAt: new Date(),
      }
    : {
        status: 'streaming', jobId: jobIdFromUrl, stage: 'queued', stageLabel: '재연결 중',
        progress: [], itemsDone: null, itemsTotal: null, isCatchUpPending: true,
      };

  const [state, dispatch] = useReducer(analyzeReducer, initial);
  const [isOptInSubmitting, setIsOptInSubmitting] = useState(false);
  const isMountedRef = useRef(true);
  useEffect(() => () => { isMountedRef.current = false; }, []);

  // SSE 구독 — streaming / cancel_requested 일 때만
  const jobIdForSse =
    (state.status === 'streaming' || state.status === 'cancel_requested') ? state.jobId : null;

  useEffect(() => {
    if (jobIdForSse === null) return;
    const close = openSseStream(
      jobIdForSse,
      (event) => dispatch(mapSseEventToAction(event)),
      (problem) => {
        if (problem.detail.code === 'gone') dispatch({ type: 'GONE', message: problem.detail.title });
        else dispatch({ type: 'SSE_ERROR', code: problem.detail.code as ErrorCode, stage: null, message: problem.detail.title });
      },
    );
    return close;
  }, [jobIdForSse]);

  const cancel = useCallback(async () => {
    if (state.status !== 'streaming') return;
    dispatch({ type: 'CANCEL_CLICKED' });
    try {
      await api.POST('/api/v1/jobs/{job_id}/cancel', { params: { path: { job_id: state.jobId } } });
    } catch {
      // 409 / 404 — SSE 가 곧 CancelledEvent 또는 ErrorEvent 발송
    }
  }, [state]);

  const optIn = useCallback(async (value: boolean) => {
    if (state.status !== 'opt_in_pending') return;
    setIsOptInSubmitting(true);
    try {
      const { data } = await api.POST('/api/v1/jobs/{job_id}/opt-in', {
        params: { path: { job_id: state.jobId } },
        body: { opt_in: value },
      });
      if (!isMountedRef.current) return;
      if (value) dispatch({ type: 'OPT_IN_SUBMITTED', reportId: data!.report_id });
      else        dispatch({ type: 'OPT_IN_DECLINED' });
    } catch (e) {
      if (!isMountedRef.current) return;
      const p = e as ProblemError;
      if (p.detail.status === 410) dispatch({ type: 'GONE', message: p.detail.title });
      else dispatch({ type: 'SSE_ERROR', code: p.detail.code as ErrorCode, stage: null, message: p.detail.title });
    } finally {
      if (isMountedRef.current) setIsOptInSubmitting(false);
    }
  }, [state]);

  return { state, dispatch, cancel, optIn, isOptInSubmitting };
}
```

핵심 보장:
- `jobIdForSse` derived variable + unconditional deps — Q11 보정 (Hole A)
- `isMountedRef` guard — Q7 보정 (React 18 의 no-op 위에 명시적 차단)
- `cancel` / `optIn` 은 AbortController 미적용 — server-side effect 가 사용자 의도와 일치
- SSE EventSource cleanup 은 useEffect return → unmount 시 자동 `es.close()`
- `tier1_fake` initial = LandingPage 의 router state + queryClient cache 의존. 새로고침 시 둘 다 휘발 → 자연스럽게 `streaming` initial 로 떨어지고 SSE catch-up DoneEvent 가 즉시 `opt_in_redirect` 또는 `opt_in_pending` 으로 떨어뜨림

### 3.5 sseMapper — SSE event → AnalyzeEvent

```typescript
// frontend/src/features/analyze/sseMapper.ts
import type { SseEvent } from '@/api/events';
import type { AnalyzeEvent } from './state';

export function mapSseEventToAction(event: SseEvent): AnalyzeEvent {
  switch (event.type) {
    case 'stage':
      return { type: 'SSE_STAGE', stage: event.stage, stageLabel: event.stage_label };
    case 'progress':
      return {
        type: 'SSE_PROGRESS',
        item: event.item_id
          ? { id: event.item_id, label: event.item_label ?? '', status: event.item_status ?? 'running' }
          : null,
        itemsDone: event.items_done ?? null,
        itemsTotal: event.items_total ?? null,
      };
    case 'done':
      return event.report_id
        ? { type: 'SSE_DONE_PERSISTED', reportId: event.report_id }
        : { type: 'SSE_DONE_INLINE', report: event.report, completedAt: new Date() };
    case 'error':
      return event.code === 'gone'
        ? { type: 'GONE', message: event.message }
        : { type: 'SSE_ERROR', code: event.code, stage: event.stage ?? null, message: event.message };
    case 'cancelled':
      return { type: 'SSE_CANCELLED' };
  }
}
```

- `item_id` 없는 ProgressEvent 는 `item: null` + items_done/total 만 dispatch — Q11 보정 (Hole B). reducer 가 progress 배열은 그대로 두고 stage 진행률 표시만 갱신

### 3.6 useTierOneFakeStream — fake 진행 stream

```typescript
// frontend/src/features/analyze/useTierOneFakeStream.ts
import { useEffect, useRef } from 'react';
import type { Dispatch } from 'react';
import type { AnalyzeState, AnalyzeEvent } from './state';

// 본 spec 는 hook 의 signature 와 reducer 의존 boundary 만 박음.
// timing curve / stage 별 weight / item 별 reveal 속도 / 총 fake 시간 = spec-13 결정.
export function useTierOneFakeStream(state: AnalyzeState, dispatch: Dispatch<AnalyzeEvent>) {
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (state.status !== 'tier1_fake') return;
    // reportInline.clauses 를 순서대로 reveal —
    // 각 stage 마다 TIER1_FAKE_TICK dispatch, 마지막에 TIER1_FAKE_DONE
    // 구현 본체는 spec-13 가 채움
    return () => { if (timerRef.current) clearTimeout(timerRef.current); };
  }, [state.status === 'tier1_fake' ? state.reportId : null]);
}
```

- spec-13 위임 영역: 9-12초 총 시간 / 9 stage 의 가변 weight / item 별 reveal 간격 / progress bar 보간
- 본 spec 는 hook 위치 + dispatch 흐름만 박음

### 3.7 AnalyzePage — 렌더 + navigation + leave guard

```tsx
// frontend/src/features/analyze/AnalyzePage.tsx
import { useEffect, useState } from 'react';
import { useParams, useNavigate, useBlocker, Navigate } from 'react-router-dom';
import { useAnalyze } from './useAnalyze';
import { useTierOneFakeStream } from './useTierOneFakeStream';

const CATCH_UP_TIMEOUT_MS = 5000;

export function AnalyzePage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const { state, dispatch, cancel, optIn, isOptInSubmitting } = useAnalyze(jobId!);
  useTierOneFakeStream(state, dispatch);

  // navigation 트리거
  useEffect(() => {
    if (state.status === 'tier1_redirect' || state.status === 'opt_in_redirect') {
      navigate(`/report/${state.reportId}`, { replace: true });
    }
  }, [state.status, state.status === 'tier1_redirect' || state.status === 'opt_in_redirect' ? state.reportId : null, navigate]);

  // catch-up timeout fallback — 5초 spinner 후 안내
  const [catchUpTimedOut, setCatchUpTimedOut] = useState(false);
  useEffect(() => {
    if (state.status !== 'streaming' || !state.isCatchUpPending) return;
    const t = setTimeout(() => setCatchUpTimedOut(true), CATCH_UP_TIMEOUT_MS);
    return () => clearTimeout(t);
  }, [state.status, state.status === 'streaming' ? state.isCatchUpPending : false]);

  // beforeunload — opt_in_declined 새로고침 / 탭 닫기 경고
  useEffect(() => {
    if (state.status !== 'opt_in_declined') return;
    const handler = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = ''; };
    window.addEventListener('beforeunload', handler);
    return () => window.removeEventListener('beforeunload', handler);
  }, [state.status]);

  // useBlocker — SPA 내부 navigation 차단 (opt_in_pending / opt_in_declined / isOptInSubmitting)
  const shouldBlock =
    state.status === 'opt_in_pending' || state.status === 'opt_in_declined' || isOptInSubmitting;
  const blocker = useBlocker(shouldBlock);
  useEffect(() => {
    if (blocker.state !== 'blocked') return;
    const ok = window.confirm('페이지를 떠나면 분석 결과가 사라집니다. 그대로 떠나시겠습니까?');
    if (ok) blocker.proceed();
    else    blocker.reset();
  }, [blocker.state]);

  switch (state.status) {
    case 'idle':
    case 'uploading':         return <Navigate to="/" replace />;
    case 'tier1_fake':        return <StageProgress state={state} />;
    case 'streaming':
      if (state.isCatchUpPending && catchUpTimedOut) return <ReconnectFailScreen />;
      if (state.isCatchUpPending)                    return <ReconnectingSpinner />;
      return <StageProgress state={state} onCancel={cancel} />;
    case 'cancel_requested':  return <StageProgress state={state} cancelling />;
    case 'opt_in_pending':    return <ReportInlineWithOptIn state={state} onAnswer={optIn} pending={isOptInSubmitting} />;
    case 'opt_in_declined':   return <ReportInlineEphemeral state={state} />;
    case 'cancelled':         return <CancelledScreen />;
    case 'failed':            return <ErrorScreen state={state} />;
    case 'gone':              return <GoneScreen state={state} />;
    case 'tier1_redirect':
    case 'opt_in_redirect':   return <Spinner />;
  }
}
```

핵심:
- `isCatchUpPending` + 5초 timeout — Q9 보정
- `useBlocker` 확장 (`opt_in_pending` + `opt_in_declined` + `isOptInSubmitting`) — Q6/Q7 보정
- beforeunload — opt_in_declined 의 브라우저 단위 차단

LandingPage 의 UploadModal 은 reducer 미사용 — 자체 useState (`isSubmitting`) + AbortController 로 fetch 후 navigate. 자세한 코드는 §7.1 참고.

---

## 4. State 관리 (D-2 본체)

### 4.1 TanStack Query 설정

```typescript
// frontend/src/main.tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RouterProvider } from 'react-router-dom';
import { router } from './router';
import { ProblemError } from './api/problem';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: Infinity,
      gcTime: 5 * 60 * 1000,
      refetchOnWindowFocus: false,
      refetchOnReconnect: false,
      retry: (count, err) => {
        const p = err as ProblemError;
        if (p?.detail?.status && p.detail.status >= 400 && p.detail.status < 500) return false;
        return count < 1;
      },
    },
  },
});

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </React.StrictMode>
);
```

### 4.2 Query 정의 + useConfig 의 fallback

```typescript
// frontend/src/api/queries.ts
import { useQuery } from '@tanstack/react-query';
import { api } from './client';
import type { ConfigResponse, ReportResponse, SamplesListResponse } from './openapi';
import { ProblemError } from './problem';

export const useSamples = () =>
  useQuery({
    queryKey: ['samples'],
    queryFn: async () => { const { data } = await api.GET('/api/v1/samples'); return data!; },
  });

export const useReport = (reportId: string) =>
  useQuery({
    queryKey: ['report', reportId],
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/reports/{report_id}', { params: { path: { report_id: reportId } } });
      return data!;
    },
    retry: (count, err) => {
      const status = (err as ProblemError).detail.status;
      if (status === 404 || status === 410) return false;
      return count < 1;
    },
  });

export const CONFIG_FALLBACK: ConfigResponse = {
  max_upload_mb: 30,
  max_pages: 100,
  supported_extensions: ['.pdf', '.jpg', '.jpeg', '.png', '.hwp', '.hwpx'],
  supported_mime_types: ['application/pdf', 'image/jpeg', 'image/png', 'application/x-hwp', 'application/hwp+xml'],
};

export const useConfig = (): ConfigResponse => {
  const { data } = useQuery({
    queryKey: ['config'],
    queryFn: async () => { const { data } = await api.GET('/api/v1/config'); return data!; },
    placeholderData: CONFIG_FALLBACK,
    retry: 2,
  });
  return data ?? CONFIG_FALLBACK;
};
```

- `useConfig` 의 `placeholderData` + `retry: 2` + 최종 fallback — Q10 보정
- 모든 query `staleTime: Infinity` — immutable 자원

### 4.3 client state (lifecycle 외)

| 영역 | 저장소 | 비고 |
|---|---|---|
| 분석 lifecycle | D-1 reducer | URL `/analyze/:jobId` 가 새로고침 후 복원 source |
| Tier 1 hit 의 inline report | `queryClient.setQueryData(['report', id], ...)` | fake stream 의 reveal 소스 + ReportPage cache hit |
| 업로드 파일명 (opt-in modal 컨텍스트) | `sessionStorage.setItem('job_${jobId}_filename', fileName)` | 새로고침 보존, opt-in 결정 후 cleanup |
| consent 모달 dismiss | reducer 내부 — `opt_in=false` 명시 dispatch | spec-5 §9.5 — 영구 저장 불필요 |
| 분석 history (해커톤 범위 외) | 미도입 | opt-in=true 의 URL share 외 history 없음 |
| theme / locale | 미도입 | spec-11 D-7 + 한국어 단일 |

전역 store (Redux / Zustand / Jotai) 미도입.

---

## 5. 라우팅 + 페이지 (D-3 본체)

### 5.1 Router 정의

```typescript
// frontend/src/router.tsx
import { createBrowserRouter } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';
import { LandingPage } from '@/features/landing/LandingPage';
import { AnalyzePage } from '@/features/analyze/AnalyzePage';
import { ReportPage } from '@/features/report/ReportPage';
import { NotFoundPage } from '@/components/layout/NotFoundPage';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      { index: true,                element: <LandingPage /> },
      { path: 'analyze/:jobId',     element: <AnalyzePage /> },
      { path: 'report/:reportId',   element: <ReportPage /> },
      { path: '*',                  element: <NotFoundPage /> },
    ],
  },
]);
```

### 5.2 페이지별 데이터 의존

| 페이지 | Query | reducer | 추가 데이터 |
|---|---|---|---|
| LandingPage | `useSamples` / `useConfig` | — (UploadModal 자체 useState) | 없음 |
| AnalyzePage | (옵션 `useConfig`) | `useAnalyze(jobId)` | URL `:jobId` + router state + sessionStorage |
| ReportPage | `useReport(reportId)` | — | URL `:reportId` |
| NotFoundPage | — | — | — |

### 5.3 navigation 트리거 표

| 출발 | 조건 | navigate | 정책 |
|---|---|---|---|
| LandingPage 의 SampleCard (Mode A) | 사용자 클릭 | `/report/{prebaked_report_id}` | **push** |
| LandingPage 의 헤더 로고 | (현재 위치라 무동작) | — | — |
| UploadModal | POST /jobs 200 (Tier 1 hit) | `/analyze/{job_id}` (router state: `{tier1, reportId, fileName}`) | replace |
| UploadModal | POST /jobs 202 (Tier 2 miss) | `/analyze/{job_id}` | replace |
| AnalyzePage useEffect | reducer status === 'tier1_redirect' | `/report/{reportId}` | replace |
| AnalyzePage useEffect | reducer status === 'opt_in_redirect' | `/report/{reportId}` | replace |
| AnalyzePage 선언적 | reducer status === 'idle' / 'uploading' (비정상 진입) | `/` | replace (`<Navigate replace />`) |
| CancelledScreen CTA | 사용자 클릭 | `/` | replace |
| ErrorScreen CTA | 사용자 클릭 | `/` | replace |
| GoneScreen CTA | 사용자 클릭 | `/` | replace |
| ReportPage / AnalyzePage 의 헤더 로고 | 사용자 클릭 | `/` | **push** |

**Mode B (업로드 흐름) replace 의 이유**: 분석 중간 단계가 history 에 누적되면 사용자가 분석 끝난 후 뒤로가기 시 의미 없는 fake / streaming 화면을 다시 보게 됨. 흐름 시작 직전 (구글 등) 으로 직행.

**Mode A (샘플 직접 조회) push 의 이유**: 사용자가 카드 비교 위해 뒤로가기로 LandingPage 자연스럽게 복귀.

### 5.4 새로고침 / URL 직접 진입 시나리오

- `/report/{reportId}` 직접 진입: `useReport` 가 fetch → 200 표시 / 404 inline NotFound 안내 / 410 inline Gone 안내. NotFound 페이지 navigate 안 함 (사용자 컨텍스트 손실 방지)
- `/analyze/{jobId}` 직접 진입 (북마크 / 새로고침):
  - router state 휘발 → `useAnalyze` initial = `streaming` + `isCatchUpPending=true`
  - 5초 동안 ReconnectingSpinner, 그 후 ReconnectFailScreen
  - SSE 재연결 + Last-Event-ID 없음 → catch-up event 1개 수신 (spec-10 §5.3 매트릭스):
    - `status='done' + report_id IS NOT NULL` → DoneEvent → `opt_in_redirect` → navigate `/report/{id}`
    - `status='done' + report_id IS NULL + OptInStore exists` → DoneEvent + restore_report_for_live → `opt_in_pending` (fileName 은 sessionStorage 복원 또는 fallback 텍스트)
    - `status='done' + 결과 없음` → ErrorEvent(`gone`) → GoneScreen
    - `status='running'` → StageEvent → 갱신 후 streaming
    - `status='failed'` → ErrorEvent → ErrorScreen
    - `status='cancelled'` → CancelledEvent → CancelledScreen
- 사용자 SSE 진행 중 새로고침: 위와 동일. item-level progress history 손실 (spec-10 §5.3 catch-up 의도)
- `opt_in_pending` 새로고침: server 의 `restore_report_for_live` 가 OptInStore + masked report 합쳐 ReportResponse 재구성. **Upstage API 재호출 0** (spec-5 §4.2 / spec-8 §7.2 의 약속). latency ~수십 ms
- `opt_in_declined` 새로고침: 사용자 명시적 선택으로 OptInStore 즉시 폐기됨 → catch-up = ErrorEvent(`gone`) → GoneScreen. *의도된 영구 손실* (Q6 결정). modal 사전 경고 + beforeunload + useBlocker 가 사전 차단

---

## 6. API 클라이언트 + 타입 동기화 + 에러 처리 (D-4 본체)

### 6.1 openapi-fetch client

```typescript
// frontend/src/api/client.ts
import createClient from 'openapi-fetch';
import type { paths } from './openapi';
import { ProblemError, ProblemDetailsSchema } from './problem';

export const api = createClient<paths>({
  baseUrl: import.meta.env.VITE_API_BASE,
  credentials: 'omit',
});

api.use({
  async onResponse({ response }) {
    if (response.ok) return;
    const contentType = response.headers.get('content-type') ?? '';
    let detail;
    if (contentType.includes('application/problem+json') || contentType.includes('application/json')) {
      const parsed = ProblemDetailsSchema.safeParse(await response.json());
      detail = parsed.success
        ? parsed.data
        : { type: 'about:blank', title: response.statusText, status: response.status, code: 'http_error' };
    } else {
      detail = { type: 'about:blank', title: response.statusText, status: response.status, code: 'http_error' };
    }
    throw new ProblemError(detail);
  },
});
```

### 6.2 ProblemError + Schema

```typescript
// frontend/src/api/problem.ts
import { z } from 'zod';

export const ProblemDetailsSchema = z.object({
  type: z.string(),
  title: z.string(),
  status: z.number(),
  code: z.string(),
  detail: z.string().optional(),
  stage: z.string().optional(),
  item_id: z.string().optional(),
});
export type ProblemDetails = z.infer<typeof ProblemDetailsSchema>;

export class ProblemError extends Error {
  constructor(public detail: ProblemDetails) {
    super(detail.title);
    this.name = 'ProblemError';
  }
}
```

### 6.3 SSE wrapper

```typescript
// frontend/src/api/sse.ts
import { SseEventSchema } from './events.zod';
import type { SseEvent, SseEventType } from './events';
import { ProblemError } from './problem';

export function openSseStream(
  jobId: string,
  onEvent: (e: SseEvent) => void,
  onProblem: (p: ProblemError) => void,
): () => void {
  const url = `${import.meta.env.VITE_API_BASE}/api/v1/jobs/${jobId}/events`;
  const es = new EventSource(url, { withCredentials: false });

  let receivedTerminal = false;
  let manuallyClosed = false;

  const handleNamed = (name: SseEventType) => (msg: MessageEvent) => {
    try {
      const parsed = SseEventSchema.safeParse(JSON.parse(msg.data));
      if (!parsed.success) {
        onProblem(new ProblemError({ type: 'about:blank', title: 'SSE event 형식 오류', status: 502, code: 'sse_malformed' }));
        return;
      }
      if (name === 'done' || name === 'cancelled' || name === 'error') receivedTerminal = true;
      onEvent(parsed.data);
    } catch {
      onProblem(new ProblemError({ type: 'about:blank', title: 'SSE 응답 파싱 실패', status: 502, code: 'sse_malformed' }));
    }
  };

  (['stage', 'progress', 'done', 'error', 'cancelled'] as const).forEach(name => {
    es.addEventListener(name, handleNamed(name) as EventListener);
  });

  es.onerror = () => {
    if (es.readyState !== EventSource.CLOSED) return;    // native 가 자동 재연결 시도 중 — 무시
    if (manuallyClosed || receivedTerminal) return;       // 정상 종료 — 무시
    onProblem(new ProblemError({ type: 'about:blank', title: '서버와의 연결이 끊어졌습니다', status: 503, code: 'network_error' }));
  };

  return () => { manuallyClosed = true; es.close(); };
}
```

- `receivedTerminal` + `manuallyClosed` 플래그 — Q5 보정. server 가 명시적 done/cancelled/error event 보낸 후 close 한 것 = silent. unmount cleanup 의 close 도 silent

### 6.4 에러 메시지 lookup

```typescript
// frontend/src/i18n/errors.ts
import { ProblemError } from '@/api/problem';

const FALLBACK: Record<string, string> = {
  network_error:          '네트워크 연결을 확인해주세요. 잠시 후 다시 시도해 주세요.',
  sse_malformed:          '서버 응답 형식이 올바르지 않습니다. 새로고침 해주세요.',
  http_error:             '예기치 못한 오류가 발생했습니다.',
  forbidden_origin:       '허용되지 않은 접근입니다.',
  not_found:              '요청한 자원을 찾을 수 없습니다.',
  gone:                   '분석 결과가 만료되었습니다.',
  unsupported_format:     '지원하지 않는 파일 형식입니다.',
  unsupported_media_type: '파일 형식과 내용이 일치하지 않습니다.',
  payload_too_large:      '파일이 너무 큽니다.',
  validation_error:       '요청 내용을 다시 확인해주세요.',
  internal_error:         '서버 오류가 발생했습니다.',
};

export const errorMessage = (e: ProblemError): string =>
  (e.detail.title?.trim() && e.detail.title) || FALLBACK[e.detail.code] || '오류가 발생했습니다.';
```

### 6.5 타입 생성 파이프라인

```jsonc
// frontend/package.json scripts
{
  "gen:openapi": "openapi-typescript ../backend/openapi.json -o src/api/openapi.ts",
  "gen:sse:ts":  "json-schema-to-typescript ../backend/sse_schema.json src/api/events.ts",
  "gen:sse:zod": "json-schema-to-zod -i ../backend/sse_schema.json -o src/api/events.zod.ts",
  "gen":         "pnpm gen:openapi && pnpm gen:sse:ts && pnpm gen:sse:zod",
  "predev":      "pnpm gen",
  "prebuild":    "pnpm gen"
}
```

- gen 산출물 git 커밋 + CI drift 검증 (`pnpm gen && git diff --exit-code src/api/`)

---

## 7. 폴더 구조 + 빌드 + env (D-5 본체)

### 7.1 Tree

```
frontend/
├── public/
│   └── fonts/                       # Pretendard woff2 subset (spec-11 §3.5)
├── src/
│   ├── api/
│   │   ├── client.ts                # §6.1
│   │   ├── sse.ts                   # §6.3
│   │   ├── problem.ts               # §6.2
│   │   ├── queries.ts               # §4.2
│   │   ├── openapi.ts               # gen
│   │   ├── events.ts                # gen
│   │   └── events.zod.ts            # gen
│   ├── features/
│   │   ├── landing/
│   │   │   ├── LandingPage.tsx
│   │   │   └── UploadModal.tsx      # AbortController + sessionStorage + setQueryData + navigate
│   │   ├── samples/
│   │   │   ├── SamplesGrid.tsx
│   │   │   └── SampleCard.tsx       # Mode A push navigate
│   │   ├── analyze/
│   │   │   ├── state.ts             # §3.1 ~ §3.3
│   │   │   ├── sseMapper.ts         # §3.5
│   │   │   ├── useAnalyze.ts        # §3.4
│   │   │   ├── useTierOneFakeStream.ts  # §3.6 (timing/내용 = spec-13)
│   │   │   ├── AnalyzePage.tsx      # §3.7
│   │   │   ├── StageProgress.tsx
│   │   │   ├── CancelButton.tsx
│   │   │   ├── OptInModal.tsx       # spec-5 §9.5 + 사전 경고 (Q6)
│   │   │   ├── ReportInlineWithOptIn.tsx
│   │   │   ├── ReportInlineEphemeral.tsx
│   │   │   ├── ReconnectingSpinner.tsx
│   │   │   ├── ReconnectFailScreen.tsx
│   │   │   ├── CancelledScreen.tsx
│   │   │   ├── ErrorScreen.tsx
│   │   │   └── GoneScreen.tsx
│   │   └── report/
│   │       └── ReportPage.tsx       # (RiskCard / ComparisonGrid / ... → spec-13)
│   ├── components/
│   │   ├── ui/                      # shadcn primitive 12종 (spec-11 D-5)
│   │   └── layout/
│   │       ├── AppShell.tsx
│   │       ├── Header.tsx
│   │       ├── Footer.tsx           # 위탁 고지 link
│   │       └── NotFoundPage.tsx
│   ├── i18n/
│   │   └── errors.ts                # §6.4
│   ├── lib/
│   │   ├── cn.ts                    # clsx + tailwind-merge (shadcn 표준)
│   │   └── utils.ts
│   ├── router.tsx                   # §5.1
│   ├── main.tsx                     # §4.1
│   └── globals.css                  # spec-11 §2.2
├── scripts/
├── index.html
├── package.json
├── tsconfig.json
├── tailwind.config.ts               # spec-11 §2.3
├── postcss.config.js
├── vite.config.ts
├── components.json                  # shadcn cli
├── .env.development                 # VITE_API_BASE=http://localhost:8000
└── .env.production                  # VITE_API_BASE=<Railway 도메인>
```

### 7.2 UploadModal — double-submit 방어 (Q4 채택)

```typescript
// frontend/src/features/landing/UploadModal.tsx
import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '@/api/client';
import { ProblemError } from '@/api/problem';

export function UploadModal({ onClose }: { onClose: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<ProblemError | null>(null);
  const controllerRef = useRef<AbortController | null>(null);
  const navigate = useNavigate();
  const qc = useQueryClient();

  useEffect(() => () => controllerRef.current?.abort(), []);

  async function onSubmit() {
    if (isSubmitting || !file || !consent) return;
    setIsSubmitting(true);
    setError(null);
    const controller = new AbortController();
    controllerRef.current = controller;

    try {
      const { data } = await api.POST('/api/v1/jobs', {
        body: { file, consent_acknowledged: true } as any,
        signal: controller.signal,
      });
      sessionStorage.setItem(`job_${data!.job_id}_filename`, file.name);
      if (data!.status === 'done') {
        qc.setQueryData(['report', data!.report_id!], data!.report);
        navigate(`/analyze/${data!.job_id}`, {
          replace: true,
          state: { tier1: true, reportId: data!.report_id!, fileName: file.name },
        });
      } else {
        navigate(`/analyze/${data!.job_id}`, { replace: true });
      }
    } catch (e) {
      if ((e as Error).name === 'AbortError') return;
      setError(e as ProblemError);
      setIsSubmitting(false);
    }
  }

  // 렌더 — Dialog + file picker + 체크박스 + 버튼 (button.disabled = isSubmitting || !file || !consent)
  // 자세한 디자인 = spec-13
}
```

### 7.3 vite.config.ts

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  server: { port: 5173 },   // dev proxy 미설정
});
```

### 7.4 tsconfig.json (요점)

```jsonc
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "jsx": "react-jsx",
    "baseUrl": ".",
    "paths": { "@/*": ["src/*"] }
  }
}
```

### 7.5 env 변수

| 변수 | dev | prod | 비고 |
|---|---|---|---|
| `VITE_API_BASE` | `http://localhost:8000` | Railway 도메인 | 유일한 client 노출 변수 |

`.env.production` 은 Vercel project env 에서 덮어쓰기. secret 미노출.

### 7.6 package.json (요점)

```jsonc
{
  "name": "contract-magnifier-frontend",
  "private": true,
  "type": "module",
  "scripts": {
    "dev":         "vite",
    "build":       "tsc -b && vite build",
    "preview":     "vite preview",
    "gen:openapi": "openapi-typescript ../backend/openapi.json -o src/api/openapi.ts",
    "gen:sse:ts":  "json-schema-to-typescript ../backend/sse_schema.json src/api/events.ts",
    "gen:sse:zod": "json-schema-to-zod -i ../backend/sse_schema.json -o src/api/events.zod.ts",
    "gen":         "pnpm gen:openapi && pnpm gen:sse:ts && pnpm gen:sse:zod",
    "predev":      "pnpm gen",
    "prebuild":    "pnpm gen",
    "typecheck":   "tsc --noEmit"
  },
  "dependencies": {
    "react": "^18",
    "react-dom": "^18",
    "react-router-dom": "^6",
    "@tanstack/react-query": "^5",
    "openapi-fetch": "^0.13",
    "zod": "^3",
    "clsx": "^2",
    "tailwind-merge": "^2",
    "class-variance-authority": "^0.7",
    "lucide-react": "^0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4",
    "vite": "^5",
    "typescript": "^5",
    "openapi-typescript": "^7",
    "json-schema-to-typescript": "^15",
    "json-schema-to-zod": "^2",
    "tailwindcss": "^3",
    "postcss": "^8",
    "autoprefixer": "^10"
  }
}
```

---

## 8. lifecycle 매트릭스 — URL × reducer state × server state

| URL | reducer state | server | 사용자 화면 |
|---|---|---|---|
| `/` | — | useSamples / useConfig (fallback 즉시) | LandingPage |
| `/analyze/{jobId}` (Tier 1, mount 직후 router state 살아있음) | `tier1_fake` (reportInline 보유) | (SSE 미구독) | StageProgress (fake reveal) |
| `/analyze/{jobId}` (Tier 1 fake 끝) | `tier1_redirect` | — | Spinner → `/report/{reportId}` |
| `/analyze/{jobId}` (Tier 1, 새로고침 → router state 휘발) | `streaming` (isCatchUpPending=true) | SSE 재연결 | ReconnectingSpinner → catch-up DoneEvent → opt_in_redirect → `/report/{reportId}` |
| `/analyze/{jobId}` (Tier 2, mount 직후) | `streaming` (isCatchUpPending=true) | SSE open, Last-Event-ID 없음 | ReconnectingSpinner (5초 timeout 후 ReconnectFailScreen) |
| `/analyze/{jobId}` (Tier 2, catch-up StageEvent 도착) | `streaming` (isCatchUpPending=false) | SSE 받는 중 | StageProgress |
| `/analyze/{jobId}` (Tier 2, DoneEvent.report_id !== null) | `opt_in_redirect` | (useEffect navigate) | Spinner → `/report/{reportId}` |
| `/analyze/{jobId}` (Tier 2, DoneEvent.report_id === null + OptInStore exists) | `opt_in_pending` | SSE closed (server terminal) | ReportInlineWithOptIn (fileName + 시각 + 사전 경고) |
| `/analyze/{jobId}` (opt_in_pending 새로고침) | `opt_in_pending` (sessionStorage fileName 복원) | server `restore_report_for_live` (Upstage 재호출 0, spec-5/8 약속) | ReportInlineWithOptIn |
| `/analyze/{jobId}` (POST /opt-in true 응답) | `opt_in_redirect` | reports/cache_entries 영속 | Spinner → `/report/{reportId}` |
| `/analyze/{jobId}` (POST /opt-in false 응답) | `opt_in_declined` | OptInStore 즉시 폐기 | ReportInlineEphemeral (beforeunload + useBlocker 활성) |
| `/analyze/{jobId}` (opt_in_declined 새로고침) | `streaming` → catch-up ErrorEvent(`gone`) → `gone` | OptInStore 없음 | GoneScreen — *의도된 영구 손실* |
| `/analyze/{jobId}` (cancel 클릭) | `cancel_requested` | EventSource 유지 | StageProgress (cancelling) |
| `/analyze/{jobId}` (CancelledEvent 도착) | `cancelled` | SSE closed | CancelledScreen |
| `/analyze/{jobId}` (ErrorEvent / 410 / network) | `failed` 또는 `gone` | SSE closed | ErrorScreen / GoneScreen |
| `/report/{reportId}` (cache hit, Tier 1 직후) | — | useReport cache hit | ReportPage (즉시) |
| `/report/{reportId}` (cache miss, 직접 진입) | — | useReport fetch / 200 | ReportPage |
| `/report/{reportId}` | — | useReport 404 | inline NotFound 안내 (페이지 유지) |
| `/report/{reportId}` | — | useReport 410 | inline Gone 안내 |
| `*` | — | — | NotFoundPage |

---

## 9. 위임 / 향후 확장

| 위임 대상 | 본 spec 에서 박은 boundary | 닫는 spec |
|---|---|---|
| 디자인 토큰 / primitive 12종 | `src/components/ui/*`, `globals.css`, `tailwind.config.ts` | spec-11 |
| 도메인 패턴 컴포넌트 / micro-interaction | `src/features/report/{RiskCard,ComparisonGrid,DistributionBar,AnchoredClause}.tsx` | spec-13 |
| `<Task>` 기반 SSE 진행률 UI 의 위치·내용 | `src/features/analyze/StageProgress.tsx` 의 *내부* | spec-13 |
| `useTierOneFakeStream` 의 timing curve / fake item 시퀀스 내용 | `src/features/analyze/useTierOneFakeStream.ts` 의 *내부* (signature + dispatch boundary 만 본 spec) | spec-13 |
| OptInModal / Spinner / *Screen 컴포넌트의 시각 디자인 | `src/features/analyze/*.tsx` | spec-13 |
| API endpoint / SSE event payload / ProblemDetails namespace | `src/api/{openapi,events,events.zod}.ts` (gen) | spec-10 |
| pipeline 본체 / OptInStore 의미 / `restore_report_for_live` walker | server | spec-8 |
| PII restore_for_live / redact_report | server | spec-5 |
| test runner / lint / format / CI script | `package.json` 의 추가 scripts | spec-16 |
| pre-commit hook (openapi.json / sse_schema.json export) | backend | spec-1 §7.bis + spec-10 §5.4 |

향후 확장 (해커톤 범위 밖):
- 분석 history (로그인 + DB persist)
- 다국어 (i18n/errors.ts → react-i18next)
- 다크모드 (`globals.css` `.dark` 블록 + Tailwind `dark:` variant)
- PDF export
- e2e 테스트 (Playwright) — spec-16 확장

---

## 10. 확정 사항 (한 줄씩)

- **D-1**: 분석 lifecycle = `useReducer` + `useSseSubscription` 커스텀 hook + `AnalyzeState` discriminated union 12 status (idle / uploading / tier1_fake / tier1_redirect / streaming / cancel_requested / opt_in_pending / opt_in_redirect / opt_in_declined / cancelled / failed / gone). Tier 1 hit 은 AnalyzePage 의 `tier1_fake` 로 9-12초 fake 진행 (spec-4 D-3 의 fake 애니 구체화, timing/내용은 spec-13). reducer 순수 함수. SSE event 5종 → AnalyzeEvent 12종 매핑 (`sseMapper`). `item_id` 없는 ProgressEvent 는 progress 배열 무시 + stage 진행률만 갱신. XState · useMutation 미도입. `isCatchUpPending` flag + 5초 timeout 으로 새로고침 시 잘못된 stage 표시 회피. `isMountedRef` guard + `useBlocker` 확장 (opt_in_declined / opt_in_pending / isOptInSubmitting) 으로 unmount race 와 SPA navigation 차단.
- **D-2**: server GET 3종만 TanStack Query (`useSamples` / `useReport` / `useConfig`), `staleTime: Infinity`. POST 3종은 reducer 내부 직접 fetch. useMutation · 전역 store 미도입. **Tier 1 hit 의 inline report 는 `queryClient.setQueryData(['report', id], report)`** — fake stream 의 reveal 소스 + ReportPage cache hit 양쪽 목적. **업로드 fileName 은 sessionStorage** (opt-in modal 컨텍스트 + 새로고침 보존). **`useConfig` 는 `placeholderData: CONFIG_FALLBACK` + `retry: 2` + 최종 fallback** (non-blocking, hardcoded 30MB/100p/5 ext).
- **D-3**: React Router v6 + 페이지 4종. URL 전환은 컴포넌트 useEffect 가 reducer state 관찰. **Mode A (SampleCard, 헤더 로고) = push**. **Mode B (Upload → Analyze → Report) = replace**. **종결 화면 CTA (Cancel / Error / Gone) = replace**. ReportPage 404 / 410 은 inline 안내 (navigate 안 함).
- **D-4**: SSE = EventSource native + `receivedTerminal` / `manuallyClosed` 플래그로 server 정상 close 와 진짜 network error 구분. heartbeat timeout 별도 감지 미도입 (native 자동 재연결 의존). 타입 생성 = `openapi-typescript` + `json-schema-to-typescript` + `json-schema-to-zod` 의 `pnpm gen` + predev/prebuild 자동. gen 산출물 (`openapi.ts` / `events.ts` / `events.zod.ts`) git 커밋 + CI drift 검증. ProblemDetails = openapi-fetch middleware 가 4xx/5xx 시 `ProblemError` 단일 throw. 에러 메시지 = server `title` 우선 + client FALLBACK (network_error / sse_malformed / http_error / 9 종).
- **D-5**: Feature folder (`src/features/{landing,samples,analyze,report}/`) + 공유 layer (`src/{api,components/ui,components/layout,i18n,lib}/`). Vite plugin = `@vitejs/plugin-react` 만. `@` alias = `src/`. dev proxy 미설정. env = `VITE_API_BASE` 1개. UploadModal 의 double-submit 방어 = `isSubmitting` state + 버튼 `disabled` + `AbortController` + unmount cleanup 3중. opt_in_declined 의 `beforeunload` + `useBlocker` + OptInModal 사전 경고. test/lint = spec-16 위임.

---

## 11. 본 spec 가 trigger 하는 선행 spec 보정

- **spec-4 §10.2 위임 표**: spec-12 행에 "Tier 1 hit 의 fake 진행 흐름 위치·구체화" 1행 추가 — spec-4 D-3 의 fake 애니 결정을 본 spec §3.7 / §7.2 가 닫음 (LandingPage 의 `setQueryData` + router state → AnalyzePage 의 `tier1_fake` reducer status → `useTierOneFakeStream` hook → tier1_redirect → navigate)

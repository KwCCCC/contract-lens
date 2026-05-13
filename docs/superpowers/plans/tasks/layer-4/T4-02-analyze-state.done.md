---
name: T4-02-analyze-state
layer: 4
spec_refs: [spec-12 D-1]
depends_on: []
status: todo
---

# T4-02 — AnalyzeState discriminated union + AnalyzeEvent + reducer

**Goal:** `features/analyze/AnalyzeState.ts` 의 12 status discriminated union + `events.ts` 의 AnalyzeEvent 12종 + `reducer.ts` 순수 함수 + 12 transition matrix unit test.

## Files

- Create: `frontend/src/features/analyze/AnalyzeState.ts`, `frontend/src/features/analyze/events.ts`, `frontend/src/features/analyze/reducer.ts`, `frontend/src/features/analyze/__tests__/reducer.test.ts`

## Acceptance test

```ts
import { reducer, initialState } from '../reducer'
import type { AnalyzeState, AnalyzeEvent } from '../AnalyzeState'

test('idle -> uploading on submit', () => {
  const next = reducer({ kind: 'idle' }, { type: 'submit' })
  expect(next.kind).toBe('uploading')
})

test('uploading -> tier1_fake_stream on tier1_hit', () => {
  const next = reducer({ kind: 'uploading' }, { type: 'tier1_hit', report: {/*...*/} as any })
  expect(next.kind).toBe('tier1_fake_stream')
})

test('tier2_running -> tier2_done_pending_optin on done', () => {
  const next = reducer({ kind: 'tier2_running', jobId: 'j', stage: 'finalizing' }, { type: 'sse_done', reportId: 'r' })
  expect(next.kind).toBe('tier2_done_pending_optin')
})

test('full 12 transition matrix snapshot', () => {
  // 12 status × 모든 유효 event → 다음 status. 표 매트릭스 snapshot.
  expect(buildTransitionMatrix(reducer)).toMatchSnapshot()
})

test('unreachable event leaves state intact', () => {
  const s: AnalyzeState = { kind: 'tier2_done_opted_out', reportId: 'r' }
  expect(reducer(s, { type: 'submit' })).toEqual(s)
})
```

## DoD

- [ ] G-1: reducer test 통과 + transition matrix snapshot 안정
- [ ] G-2: pure function (외부 부수효과 없음) 단위 test
- [ ] G-3: typecheck/lint clean. discriminated union exhaustive switch
- [ ] G-4: spec-12 D-1 의 12 status 그대로 (`idle`, `uploading`, `tier1_fake_stream`, `tier2_queued`, `tier2_running`, `tier2_done_pending_optin`, `tier2_done_opted_in`, `tier2_done_opted_out`, `tier2_cancelled`, `tier2_failed`, `tier1_completed`, `inline_report_error`)

## Implementation pointer

- `AnalyzeState`: 12개 `{ kind: '...'; ...추가필드 }` union. 12 종 명시
- `AnalyzeEvent`: SSE 5종 (`sse_stage`, `sse_clause`, `sse_progress`, `sse_done`, `sse_error`) + tier1_fake 6종 (`fake_stage`, `fake_clause`, `fake_progress`, `fake_done`, `fake_start`, `tier1_hit`) + user 1종 (`submit`, `cancel`, `optin_share`, `optin_decline`)
- reducer 는 exhaustive switch (TS `never` 체크). 미정의 transition 은 state 그대로 반환

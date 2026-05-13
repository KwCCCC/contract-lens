---
name: T4-06-useanalyze
layer: 4
spec_refs: [spec-12 D-1, spec-12 D-2]
depends_on: [T4-02, T4-03, T4-04]
status: todo
---

# T4-06 — useAnalyze (reducer + POST + AbortController + setQueryData)

**Goal:** `features/analyze/useAnalyze.ts` — reducer + dispatch + POST fetch + AbortController + isSubmitting 방어 + cleanup + Tier 1 inline report 를 react-query cache 에 setQueryData 로 주입.

## Files

- Create: `frontend/src/features/analyze/useAnalyze.ts`, `frontend/src/features/analyze/__tests__/useAnalyze.test.tsx`

## Acceptance test

```ts
import { renderHook, act } from '@testing-library/react'
import { useAnalyze } from '../useAnalyze'

test('submit 중복 호출 시 두 번째는 noop', async () => {
  const { result } = renderHook(() => useAnalyze(), { wrapper: TestProviders })
  const p1 = act(() => result.current.submit(new File([''], 'a.pdf')))
  const p2 = act(() => result.current.submit(new File([''], 'b.pdf')))
  await Promise.all([p1, p2])
  expect(fetchSpy).toHaveBeenCalledTimes(1)
})

test('Tier 1 hit (200) → setQueryData(reports, id, report) + state=tier1_fake_stream', async () => {
  fetchSpy.mockResolvedValueOnce({ status: 200, json: async () => ({ kind: 'tier1', report: { id: 'r1', /*...*/ } }) })
  const { result } = renderHook(() => useAnalyze(), { wrapper: TestProviders })
  await act(() => result.current.submit(new File([''], 'a.pdf')))
  expect(queryClient.getQueryData(['reports', 'r1'])).toBeDefined()
  expect(result.current.state.kind).toBe('tier1_fake_stream')
})

test('unmount 시 AbortController abort', async () => {
  const { result, unmount } = renderHook(() => useAnalyze(), { wrapper: TestProviders })
  act(() => { result.current.submit(new File([''], 'a.pdf')) })
  unmount()
  expect(abortSpy).toHaveBeenCalled()
})

test('cancel action → DELETE /jobs/:id + state=tier2_cancelled', async () => {
  // tier2_running 상태에서 cancel
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: msw 또는 fetch mock 으로 happy + abort
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 D-1/D-2 의 isSubmitting + AbortController + setQueryData hook

## Implementation pointer

- `useAnalyze()`: `useReducer(reducer, initialState)` + `useQueryClient()` + `isSubmittingRef` + `abortRef`
- `submit(file)`: if `isSubmittingRef.current` return. set true → `new AbortController()` → `fetch('/api/v1/jobs', { method: POST, body: form, signal })` → 응답 kind 분기 (`tier1` / `tier2`)
- Tier 1: `queryClient.setQueryData(['reports', resp.report.id], resp.report)` → `dispatch({type: 'tier1_hit', report})`
- Tier 2: `dispatch({type: 'tier2_queued', jobId})` → caller 에서 SSE 시작
- cleanup: `useEffect(() => () => abortRef.current?.abort(), [])`

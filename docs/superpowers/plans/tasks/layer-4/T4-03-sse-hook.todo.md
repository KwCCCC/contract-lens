---
name: T4-03-sse-hook
layer: 4
spec_refs: [spec-12 §4]
depends_on: [T4-02]
status: todo
---

# T4-03 — useSseSubscription (EventSource + terminal/manuallyClosed + retry)

**Goal:** `features/analyze/useSseSubscription.ts` 의 EventSource hook + receivedTerminal + manuallyClosed + isMountedRef + 5초 isCatchUpPending timeout + retry 정책.

## Files

- Create: `frontend/src/features/analyze/useSseSubscription.ts`, `frontend/src/features/analyze/__tests__/useSseSubscription.test.tsx`

## Acceptance test

```ts
import { renderHook, act } from '@testing-library/react'
import { useSseSubscription } from '../useSseSubscription'

test('terminal event (done) → close without retry', async () => {
  const events: any[] = []
  const { unmount } = renderHook(() => useSseSubscription({ url: '/api/v1/jobs/j/events', onEvent: (e) => events.push(e) }))
  // mock EventSource emits 'done' then closes
  await act(async () => mockES.emit('done', { reportId: 'r' }))
  await act(async () => mockES.emit('error'))
  expect(retrySpy).not.toHaveBeenCalled()
  unmount()
})

test('network error without terminal → retry', async () => {
  renderHook(() => useSseSubscription({ url: '/x', onEvent: () => {} }))
  await act(async () => mockES.emit('error'))
  expect(retrySpy).toHaveBeenCalledTimes(1)
})

test('catchUpPending 5초 후 timeout 이벤트 emit', async () => {
  vi.useFakeTimers()
  const onTimeout = vi.fn()
  renderHook(() => useSseSubscription({ url: '/x', onEvent: () => {}, onCatchUpTimeout: onTimeout }))
  await act(async () => vi.advanceTimersByTime(5001))
  expect(onTimeout).toHaveBeenCalled()
})

test('unmount before terminal → manuallyClosed=true, no retry', () => {
  const { unmount } = renderHook(() => useSseSubscription({ url: '/x', onEvent: () => {} }))
  unmount()
  mockES.emit('error') // unmount 이후
  expect(retrySpy).not.toHaveBeenCalled()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: EventSource 는 vitest mock 으로 (vi.stubGlobal)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §4 Q5 — receivedTerminal=true → manuallyClosed=true → onerror 무시. 둘 다 false 면 retry

## Implementation pointer

- `useSseSubscription({ url, onEvent, onCatchUpTimeout?, maxRetries=3 })`
- 내부 refs: `esRef`, `receivedTerminalRef`, `manuallyClosedRef`, `isMountedRef`, `retryCountRef`
- 핸들러 `done` / `error` 이벤트 수신 시 receivedTerminal=true → manuallyClosed=true → close
- onerror 콜백: `if (!receivedTerminal && !manuallyClosed && isMounted) scheduleRetry()`
- catchUp pending 타이머: `setTimeout(onCatchUpTimeout, 5000)` — `progress` 이벤트 수신 시 clear

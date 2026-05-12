---
name: T4-05-optin-guard
layer: 4
spec_refs: [spec-12 §3.6, spec-13 §7.5]
depends_on: [T4-02]
status: todo
---

# T4-05 — OptInModal + useOptInGuard (beforeunload + useBlocker + sendBeacon)

**Goal:** `features/optin/OptInModal.tsx` + `OptionExplainer.tsx` + `useOptInGuard.ts` — radio 제거 + 단일 source footer 버튼 2개 + dismiss=false + beforeunload + useBlocker + sendBeacon 사전 경고.

## Files

- Create: `frontend/src/features/optin/OptInModal.tsx`, `frontend/src/features/optin/OptionExplainer.tsx`, `frontend/src/features/optin/useOptInGuard.ts`, `frontend/src/features/optin/__tests__/OptInModal.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { OptInModal } from '../OptInModal'

test('open 상태에서 dismiss(esc/overlay) 불가', () => {
  const onClose = vi.fn()
  render(<OptInModal open={true} onShare={() => {}} onDecline={() => {}} />)
  fireEvent.keyDown(document, { key: 'Escape' })
  expect(onClose).not.toHaveBeenCalled()
})

test('단일 source footer 버튼 2개만 (radio 없음)', () => {
  render(<OptInModal open={true} onShare={() => {}} onDecline={() => {}} />)
  expect(screen.queryAllByRole('radio').length).toBe(0)
  expect(screen.getByRole('button', { name: /공유/ })).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /비공유/ })).toBeInTheDocument()
})

test('beforeunload + useBlocker on pending', () => {
  const { result } = renderHook(() => useOptInGuard({ pending: true }))
  const evt = new Event('beforeunload') as BeforeUnloadEvent
  window.dispatchEvent(evt)
  expect(evt.returnValue).toBeTruthy()
})

test('sendBeacon called on pagehide while pending', () => {
  const spy = vi.spyOn(navigator, 'sendBeacon').mockReturnValue(true)
  renderHook(() => useOptInGuard({ pending: true, jobId: 'j' }))
  window.dispatchEvent(new Event('pagehide'))
  expect(spy).toHaveBeenCalled()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: Radix Dialog `modal={true}` + `onInteractOutside.preventDefault` + `onEscapeKeyDown.preventDefault`
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §3.6 의 사전 경고 + spec-13 §7.5 의 radio 제거 단일 source

## Implementation pointer

- `OptInModal` Radix Dialog: footer 에 `<Button onClick={onShare}>공유</Button>` + `<Button variant="ghost" onClick={onDecline}>비공유</Button>`
- `OptionExplainer`: 공유/비공유 각각 설명 카드 — 익명 통계 기여 vs 즉시 폐기
- `useOptInGuard({ pending, jobId })`: pending 일 때 `window.addEventListener('beforeunload', ...)` + `useBlocker((tx) => pending)` + pagehide 시 `navigator.sendBeacon('/api/v1/optin/decline', JSON.stringify({jobId}))`

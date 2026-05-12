---
name: T4-27-admin-page
layer: 4
spec_refs: [spec-14 §6]
depends_on: [T4-23, T4-24, T4-25, T4-26]
status: todo
---

# T4-27 — AdminPage 조립 (token gate + 5초 polling + 4 위젯)

**Goal:** `pages/AdminPage.tsx` — AdminAuthGate + 5초 polling cleanup + KPI / donut / per-api / errors 4 위젯 조립.

## Files

- Create: `frontend/src/pages/AdminPage.tsx`, `frontend/src/pages/__tests__/AdminPage.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { AdminPage } from '../AdminPage'

test('첫 진입 시 토큰 게이트', () => {
  sessionStorage.clear()
  render(<AdminPage />, { wrapper: TestProviders })
  expect(screen.getByLabelText(/토큰/)).toBeInTheDocument()
})

test('토큰 입력 후 4 위젯 모두 mount', async () => {
  sessionStorage.setItem('admin_token', 'tk')
  render(<AdminPage />, { wrapper: TestProviders })
  await waitFor(() => {
    expect(screen.getByTestId('kpi-running')).toBeInTheDocument()
    expect(screen.getByTestId('donut-chart')).toBeInTheDocument()
    expect(screen.getByTestId('per-api-table')).toBeInTheDocument()
    expect(screen.getByTestId('recent-errors')).toBeInTheDocument()
  })
})

test('unmount 시 polling interval cleanup', async () => {
  sessionStorage.setItem('admin_token', 'tk')
  const { unmount } = render(<AdminPage />, { wrapper: TestProviders })
  await waitFor(() => expect(fetchSpy).toHaveBeenCalled())
  fetchSpy.mockClear()
  unmount()
  vi.advanceTimersByTime(6000)
  expect(fetchSpy).not.toHaveBeenCalled()
})

test('401 응답 → 토큰 게이트로 복귀', async () => {
  sessionStorage.setItem('admin_token', 'bad')
  fetchSpy.mockResolvedValue({ status: 401 })
  render(<AdminPage />, { wrapper: TestProviders })
  await waitFor(() => expect(screen.getByLabelText(/토큰/)).toBeInTheDocument())
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: cleanup 검증 (interval 해제)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 §6 의 admin 조립

## Implementation pointer

- `AdminPage`: `<AdminAuthGate><AdminDashboard /></AdminAuthGate>`
- `AdminDashboard`: `useAdminStats` (5s polling) → grid layout: 좌상 KPI / 좌하 PerApiStatsTable / 우상 DonutChart / 우하 RecentErrors
- TanStack Query 의 `refetchInterval` 은 unmount 시 자동 cleanup. 별도 setInterval 사용 안 함
- `admin-auth-reset` 이벤트는 T4-22 의 adminFetch 가 401 시 dispatch

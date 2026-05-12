---
name: T4-23-admin-kpi
layer: 4
spec_refs: [spec-14 §5]
depends_on: [T4-22]
status: todo
---

# T4-23 — AdminKpiCards (5초 polling + 3 카드 + 강조 룰 2)

**Goal:** `features/admin/AdminKpiCards.tsx` — 5초 polling + 3 카드 (running_jobs / total_cost_usd / cost_per_analysis_usd) + 시각 강조 룰 (running_jobs ≥ 3 / recent_errors ≤ 5분).

## Files

- Create: `frontend/src/features/admin/AdminKpiCards.tsx`, `frontend/src/features/admin/__tests__/AdminKpiCards.test.tsx`

## Acceptance test

```tsx
import { render, screen, waitFor } from '@testing-library/react'
import { AdminKpiCards } from '../AdminKpiCards'

test('3 KPI 카드 + 값 표시', () => {
  queryClient.setQueryData(['admin', 'stats'], { running_jobs: 1, total_cost_usd: 0.42, cost_per_analysis_usd: 0.07, has_recent_error: false })
  render(<AdminKpiCards />, { wrapper: TestProviders })
  expect(screen.getByText('1')).toBeInTheDocument()
  expect(screen.getByText('$0.42')).toBeInTheDocument()
  expect(screen.getByText('$0.07')).toBeInTheDocument()
})

test('running_jobs >= 3 → 강조 클래스', () => {
  queryClient.setQueryData(['admin', 'stats'], { running_jobs: 4, total_cost_usd: 0, cost_per_analysis_usd: 0, has_recent_error: false })
  render(<AdminKpiCards />, { wrapper: TestProviders })
  expect(screen.getByTestId('kpi-running')).toHaveClass(/highlight/)
})

test('has_recent_error → cost 카드 강조', () => {
  queryClient.setQueryData(['admin', 'stats'], { running_jobs: 0, total_cost_usd: 0, cost_per_analysis_usd: 0, has_recent_error: true })
  render(<AdminKpiCards />, { wrapper: TestProviders })
  expect(screen.getByTestId('kpi-error-flag')).toBeInTheDocument()
})

test('5초마다 refetch', async () => {
  vi.useFakeTimers()
  render(<AdminKpiCards />, { wrapper: TestProviders })
  expect(fetchSpy).toHaveBeenCalledTimes(1)
  vi.advanceTimersByTime(5001)
  await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(2))
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: TanStack Query `refetchInterval: 5000`
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 §5 의 KPI 3 + 강조 룰 2

## Implementation pointer

- `useAdminStats`: `useQuery({ queryKey: ['admin', 'stats'], queryFn: () => adminFetch('/api/v1/admin/stats').then(r => r.json()), refetchInterval: 5000 })`
- `AdminKpiCards`: 3 카드 (`Card`) — 값 + 라벨 + 시각 강조 클래스
- 강조 룰: `running_jobs >= 3` → kpi-running 카드 highlight. `has_recent_error` → kpi-error-flag (5분 이내 에러 = backend 가 stats 응답에 plain flag 포함)

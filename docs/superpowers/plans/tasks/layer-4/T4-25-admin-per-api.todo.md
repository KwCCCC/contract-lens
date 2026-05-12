---
name: T4-25-admin-per-api
layer: 4
spec_refs: [spec-14 §5.3]
depends_on: [T4-22]
status: todo
---

# T4-25 — PerApiStatsTable (inline CSS bar + count + sum_cost_usd)

**Goal:** `features/admin/PerApiStatsTable.tsx` — 행별 inline CSS bar (p50 latency 시각) + count + sum_cost_usd.

## Files

- Create: `frontend/src/features/admin/PerApiStatsTable.tsx`, `frontend/src/features/admin/__tests__/PerApiStatsTable.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { PerApiStatsTable } from '../PerApiStatsTable'

test('per_api_stats row 매핑', () => {
  const stats = [
    { api: 'parse', count: 12, sum_cost_usd: 0.20, p50_ms: 1500 },
    { api: 'chat', count: 25, sum_cost_usd: 0.50, p50_ms: 800 },
  ]
  render(<PerApiStatsTable stats={stats} />)
  expect(screen.getByText('parse')).toBeInTheDocument()
  expect(screen.getByText('12')).toBeInTheDocument()
  expect(screen.getByText('$0.20')).toBeInTheDocument()
})

test('bar width 비율 = p50_ms / maxP50', () => {
  const stats = [{api:'a', count:1, sum_cost_usd:0, p50_ms:500},{api:'b', count:1, sum_cost_usd:0, p50_ms:1000}]
  const { container } = render(<PerApiStatsTable stats={stats} />)
  const bars = container.querySelectorAll('[data-latency-bar]')
  expect(bars[0].getAttribute('style')).toContain('width: 50%')
  expect(bars[1].getAttribute('style')).toContain('width: 100%')
})

test('빈 stats → empty state', () => {
  render(<PerApiStatsTable stats={[]} />)
  expect(screen.getByText(/통계 없음/)).toBeInTheDocument()
})

test('count=0 은 회색 처리 또는 dim 표시', () => {
  const stats = [{api:'embed', count:0, sum_cost_usd:0, p50_ms:0}]
  render(<PerApiStatsTable stats={stats} />)
  expect(screen.getByTestId('row-embed')).toHaveClass(/dim/)
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: bar inline CSS (Tailwind arbitrary 또는 style 객체)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 §5.3 의 PerApiStatsTable

## Implementation pointer

- `PerApiStatsTable({stats})`: `const maxP50 = Math.max(...stats.map(s => s.p50_ms), 1)`
- row: `<td>{api}</td><td>{count}</td><td>$\{sum.toFixed(2)\}</td><td><div data-latency-bar style={{width: \`\${(p50/maxP50)*100}%\`}} /></td>`
- count=0 dim 처리 (CSS class)

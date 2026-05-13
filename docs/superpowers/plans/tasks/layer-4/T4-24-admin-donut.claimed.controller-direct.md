---
name: T4-24-admin-donut
layer: 4
spec_refs: [spec-14 §5.2]
depends_on: [T4-22]
status: todo
---

# T4-24 — DonutChart SVG (api 별 비용 분포)

**Goal:** `features/admin/DonutChart.tsx` — native SVG path 직접 (recharts/chart.js 미도입) + cost-distribution 응답 매핑.

## Files

- Create: `frontend/src/features/admin/DonutChart.tsx`, `frontend/src/features/admin/__tests__/DonutChart.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { DonutChart } from '../DonutChart'

test('slice 개수 = data 개수', () => {
  const data = [{label:'parse', value: 0.20}, {label:'extract', value: 0.10}, {label:'chat', value: 0.50}, {label:'embed', value: 0.20}]
  const { container } = render(<DonutChart data={data} />)
  expect(container.querySelectorAll('path[data-slice]')).toHaveLength(4)
})

test('각 slice 의 startAngle/endAngle 합 = 360', () => {
  const data = [{label:'a', value:1}, {label:'b', value:2}, {label:'c', value:1}]
  const { container } = render(<DonutChart data={data} />)
  const slices = Array.from(container.querySelectorAll('path[data-slice]'))
  const total = slices.reduce((sum, s) => sum + Number(s.getAttribute('data-angle') || 0), 0)
  expect(total).toBeCloseTo(360, 1)
})

test('value=0 인 slice 는 렌더 안 함', () => {
  const data = [{label:'a', value:1}, {label:'b', value:0}]
  const { container } = render(<DonutChart data={data} />)
  expect(container.querySelectorAll('path[data-slice]')).toHaveLength(1)
})

test('빈 data → empty state', () => {
  render(<DonutChart data={[]} />)
  expect(screen.getByText(/데이터 없음/)).toBeInTheDocument()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: SVG path 수학 정확 (Math.cos/sin)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 §5.2 의 donut + api 별 비용

## Implementation pointer

- arc path: 표준 SVG arc — `M cx cy L x1 y1 A r r 0 largeArc 1 x2 y2 Z`
- color palette: api 별 고정 (`parse: #...`, `extract: ...`, etc.)
- `value=0` filter 후 angle 누적 계산
- empty: `data.length === 0 || total === 0` → "데이터 없음"

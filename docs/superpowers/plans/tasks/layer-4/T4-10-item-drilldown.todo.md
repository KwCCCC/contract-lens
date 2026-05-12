---
name: T4-10-item-drilldown
layer: 4
spec_refs: [spec-13 D-4-ε]
depends_on: [T4-09]
status: todo
---

# T4-10 — ItemDrilldown (retrieving 의 prev done + current running)

**Goal:** `features/stage/ItemDrilldown.tsx` — retrieving stage 내 prev clause done + current clause running 동시 표시 + 빈 상태 + totalItems guard.

## Files

- Create: `frontend/src/features/stage/ItemDrilldown.tsx`, `frontend/src/features/stage/__tests__/ItemDrilldown.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { ItemDrilldown } from '../ItemDrilldown'

test('prev 3 done + current 1 running 표시', () => {
  const clauses = [{id:'a',done:true},{id:'b',done:true},{id:'c',done:true},{id:'d',done:false}]
  render(<ItemDrilldown clauses={clauses} totalItems={5} />)
  expect(screen.getAllByTestId('item-done')).toHaveLength(3)
  expect(screen.getByTestId('item-running')).toBeInTheDocument()
})

test('빈 상태 (clauses=[]) → placeholder', () => {
  render(<ItemDrilldown clauses={[]} totalItems={5} />)
  expect(screen.getByText(/검색 준비/)).toBeInTheDocument()
})

test('totalItems=0 guard (NaN 방지)', () => {
  render(<ItemDrilldown clauses={[]} totalItems={0} />)
  expect(screen.queryByText('NaN')).not.toBeInTheDocument()
})

test('done > totalItems 일 때도 안전 (overflow 방어)', () => {
  const clauses = Array(7).fill({done:true})
  render(<ItemDrilldown clauses={clauses} totalItems={5} />)
  expect(screen.getAllByTestId('item-done').length).toBeLessThanOrEqual(5)
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 빈 상태 + overflow guard
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 D-4-ε 의 prev done + current running 동시 가시

## Implementation pointer

- props: `{ clauses: Array<{id, done}>, totalItems: number }`
- 표시: 이미 done 인 clause 중 최근 3건 (label 만) + 현재 running 1건 (spinner + label)
- guard: `if (totalItems === 0) return <Placeholder />`
- 사람 인지 모드: 한 번에 너무 많은 정보 X — 직전 3건 done + 현재 1건 만

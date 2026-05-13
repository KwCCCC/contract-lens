---
name: T4-15-risk-list
layer: 4
spec_refs: [spec-13 §6.2]
depends_on: [T4-13, T4-08]
status: todo
---

# T4-15 — RiskList + RiskCard (red/amber 만 + sortClauseCards + BADGE_LABEL)

**Goal:** `features/report/RiskList.tsx` + `RiskCard.tsx` — clauses 의 red/amber 만 + sortClauseCards (severity → clause_order) + BADGE_LABEL + 빈 리스트 안내.

## Files

- Create: `frontend/src/features/report/RiskList.tsx`, `frontend/src/features/report/RiskCard.tsx`, `frontend/src/features/report/sortClauseCards.ts`, `frontend/src/features/report/__tests__/RiskList.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { RiskList } from '../RiskList'
import { sortClauseCards } from '../sortClauseCards'

test('green clause 는 렌더 안 됨', () => {
  const clauses = [{id:'a', severity:'green'}, {id:'b', severity:'red'}, {id:'c', severity:'amber'}]
  render(<RiskList clauses={clauses as any} />)
  expect(screen.queryByTestId('risk-card-a')).toBeNull()
  expect(screen.getByTestId('risk-card-b')).toBeInTheDocument()
  expect(screen.getByTestId('risk-card-c')).toBeInTheDocument()
})

test('sortClauseCards: red 먼저, 같은 severity 내 clause_order asc', () => {
  const cs = [{id:'a',severity:'amber',clause_order:1},{id:'b',severity:'red',clause_order:3},{id:'c',severity:'red',clause_order:1}]
  expect(sortClauseCards(cs as any).map(c => c.id)).toEqual(['c','b','a'])
})

test('BADGE_LABEL — red=위반 / amber=주의', () => {
  render(<RiskList clauses={[{id:'b',severity:'red'},{id:'c',severity:'amber'}] as any} />)
  expect(screen.getByText('위반')).toBeInTheDocument()
  expect(screen.getByText('주의')).toBeInTheDocument()
})

test('clauses 모두 green → 빈 안내', () => {
  render(<RiskList clauses={[{id:'a',severity:'green'}] as any} />)
  expect(screen.getByText(/우려되는 조항이 없/)).toBeInTheDocument()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: sortClauseCards 안정 (snapshot)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 §6.2 의 red/amber + BADGE_LABEL + sort

## Implementation pointer

- `sortClauseCards`: `severityRank = { red: 0, amber: 1, green: 2, none: 3 }` → `(a,b) => severityRank[a.severity] - severityRank[b.severity] || a.clause_order - b.clause_order`
- `BADGE_LABEL: Record<Severity, string> = { red: '위반', amber: '주의', green: '부합', none: '미평가' }`
- `RiskList`: filter `red|amber` → sort → map `<RiskCard>`. 빈 결과 → 안내 텍스트
- `RiskCard({clause})`: severity badge + 조항 번호 + 1줄 요약 + Accordion (1 collapsible) — Accordion 본체는 T4-16 ComparisonGrid 가 채움

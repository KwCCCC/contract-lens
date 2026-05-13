---
name: T4-14-page-nav
layer: 4
spec_refs: [spec-13 §13.5 Q7]
depends_on: [T4-13]
status: todo
---

# T4-14 — PageNavBar (unique pages 만 prev/next jump)

**Goal:** `features/report/PageNavBar.tsx` — clauses 의 unique page 만 prev/next jump + currentPage useState lazy initializer.

## Files

- Create: `frontend/src/features/report/PageNavBar.tsx`, `frontend/src/features/report/__tests__/PageNavBar.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { PageNavBar } from '../PageNavBar'

test('clauses pages = [1,3,3,5,7,7] → unique [1,3,5,7], prev/next 4 jump', () => {
  const clauses = [{page:1},{page:3},{page:3},{page:5},{page:7},{page:7}]
  render(<PageNavBar clauses={clauses as any} />)
  expect(screen.getByText('1 / 4')).toBeInTheDocument() // 첫 페이지 표시 (unique 4)
  fireEvent.click(screen.getByLabelText('next'))
  expect(screen.getByText('2 / 4')).toBeInTheDocument()
})

test('lazy initializer — clauses 첫 page 로 시작', () => {
  const clauses = [{page:5}, {page:7}]
  render(<PageNavBar clauses={clauses as any} />)
  expect(screen.getByText(/5/)).toBeInTheDocument()
})

test('clauses=[] → null 렌더 (안전)', () => {
  const { container } = render(<PageNavBar clauses={[]} />)
  expect(container.firstChild).toBeNull()
})

test('next at last page → no-op', () => {
  const clauses = [{page:1}, {page:2}]
  render(<PageNavBar clauses={clauses as any} />)
  fireEvent.click(screen.getByLabelText('next'))
  fireEvent.click(screen.getByLabelText('next')) // last 에서 또
  expect(screen.getByText('2 / 2')).toBeInTheDocument()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: sparse page (1,3,5,7) 안전
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 §13.5 Q7 의 unique pages + lazy initializer

## Implementation pointer

- `uniquePages = useMemo(() => Array.from(new Set(clauses.map(c => c.page))).sort((a,b)=>a-b), [clauses])`
- `const [currentPage, setCurrentPage] = useState(() => uniquePages[0])`
- 클릭 시 onJumpToPage(page) → 부모가 `document.querySelector('[data-page="..."]')?.scrollIntoView()`
- `clauses.length === 0` → `return null`

---
name: T4-13-clause-viewer
layer: 4
spec_refs: [spec-13 D-1, spec-13 D-3]
depends_on: [T4-01]
status: todo
---

# T4-13 — ClauseViewer + AnchoredClause sync

**Goal:** `features/report/ClauseViewer.tsx` — 텍스트 재구성 (`<p data-clause>` + `<mark severity>`) + `ClauseMetadataBadges` + `AnchoredClause.tsx` (hover → data-active anchor + container scrollTo + useLayoutEffect).

## Files

- Create: `frontend/src/features/report/ClauseViewer.tsx`, `frontend/src/features/report/AnchoredClause.tsx`, `frontend/src/features/report/ClauseMetadataBadges.tsx`, `frontend/src/features/report/__tests__/ClauseViewer.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { ClauseViewer } from '../ClauseViewer'

test('각 clause → <p data-clause=id> 렌더', () => {
  const clauses = [{ id: 'c1', text: '제1조', severity: 'red' }, { id: 'c2', text: '제2조', severity: 'green' }]
  render(<ClauseViewer clauses={clauses} />)
  expect(document.querySelector('[data-clause="c1"]')).toBeTruthy()
  expect(document.querySelector('[data-clause="c2"]')).toBeTruthy()
})

test('red/amber → <mark severity> 감싸기', () => {
  const clauses = [{ id: 'c1', text: '본문', severity: 'red' }]
  render(<ClauseViewer clauses={clauses} />)
  expect(document.querySelector('mark[data-severity="red"]')).toBeTruthy()
})

test('AnchoredClause hover → data-active 토글', () => {
  render(<AnchoredClause clauseId="c1">hover-me</AnchoredClause>)
  const el = screen.getByText('hover-me')
  fireEvent.mouseEnter(el)
  expect(document.querySelector('[data-clause="c1"]')).toHaveAttribute('data-active', 'true')
})

test('hover → containerRef scrollTo 호출 (useLayoutEffect)', () => {
  const scrollSpy = vi.fn()
  // setup: containerRef.current = { scrollTo: scrollSpy }
  // ...
  expect(scrollSpy).toHaveBeenCalled()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 텍스트 재구성 안정 (XSS 방지 — 일반 텍스트만, dangerouslySetInnerHTML 금지)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 D-1/D-3 의 ClauseViewer + AnchoredClause sync

## Implementation pointer

- `ClauseViewer({clauses})`: `clauses.map(c => <p data-clause={c.id} data-severity={c.severity}>{wrapMark(c.text, c.severity)}</p>)`
- red/amber 일 때 본문을 `<mark data-severity={c.severity}>` 감싸기. green/none 은 plain text
- `AnchoredClause({clauseId, children})`: `onMouseEnter` → `document.querySelector(\`[data-clause="${clauseId}"]\`)?.setAttribute('data-active', 'true')` + container `scrollTo`. `onMouseLeave` 역
- `useLayoutEffect` 로 anchor 위치 계산 (paint 전 동기)
- `ClauseMetadataBadges`: 조항 번호 + 페이지 + 신뢰도 badge

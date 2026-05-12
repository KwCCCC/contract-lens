---
name: T4-16-comparison-grid
layer: 4
spec_refs: [spec-13 §7, spec-13 §7.1]
depends_on: [T4-15]
status: todo
---

# T4-16 — ComparisonGrid + ComparisonRow (4단 비교 + 미가용 라벨 + 변호사 CTA)

**Goal:** `features/report/ComparisonGrid.tsx` + `ComparisonRow.tsx` — Radix Accordion `type=single collapsible` + relevant=false 분기 (미가용 한국어 라벨) + severity-aware empty panel + 변호사 CTA red/amber + 출처 링크 .go.kr/.or.kr.

## Files

- Create: `frontend/src/features/report/ComparisonGrid.tsx`, `frontend/src/features/report/ComparisonRow.tsx`, `frontend/src/features/report/__tests__/ComparisonGrid.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { ComparisonGrid } from '../ComparisonGrid'

test('4단 row (standard/statistic/case/clause) — open 시 모두 표시', () => {
  const clause = { id: 'c', severity: 'red', comparisons: { standard: { relevant: true, content: '...', source: 'https://www.law.go.kr/x' }, statistic: { relevant: true, content: '5%' }, case: { relevant: true, content: '판례 X' }, clause: { relevant: true, content: '본문' } } }
  render(<ComparisonGrid clause={clause as any} defaultOpen={true} />)
  expect(screen.getAllByTestId(/comparison-row-/)).toHaveLength(4)
})

test('relevant=false → 미가용 한국어 라벨', () => {
  const clause = { id:'c', severity:'amber', comparisons: { statistic: { relevant: false } } } as any
  render(<ComparisonGrid clause={clause} defaultOpen={true} />)
  expect(screen.getByTestId('comparison-row-statistic')).toHaveTextContent(/충분한 통계가 없/)
})

test('출처 링크 .go.kr/.or.kr 만 외부 노출', () => {
  // .com 출처는 안전한 도메인 확인 후 표기 (rel="noopener" 등)
  const clause = { id:'c', comparisons: { standard: { relevant: true, source: 'https://www.law.go.kr/x' }, case: { relevant: true, source: 'https://malicious.com' } } } as any
  render(<ComparisonGrid clause={clause} defaultOpen={true} />)
  expect(screen.queryByText(/malicious\.com/)).toBeNull()
})

test('red/amber → LawyerCTA panel 표시', () => {
  render(<ComparisonGrid clause={{ id:'c', severity: 'red', comparisons: {} } as any} defaultOpen={true} />)
  expect(screen.getByTestId('lawyer-cta')).toBeInTheDocument()
})

test('green/none → CTA panel 없음', () => {
  render(<ComparisonGrid clause={{ id:'c', severity: 'green', comparisons: {} } as any} defaultOpen={true} />)
  expect(screen.queryByTestId('lawyer-cta')).toBeNull()
})
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: Radix Accordion type=single collapsible
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 §7/§7.1 의 4단 + 미가용 라벨 + CTA + .go.kr/.or.kr allowlist

## Implementation pointer

- `ComparisonGrid({clause, defaultOpen})`: Radix Accordion `type="single" collapsible value={open ? 'main' : ''}` → `<AccordionItem value="main">` 내부에 4 `<ComparisonRow>`
- `ComparisonRow({kind, cell})`: `kind in ('standard','statistic','case','clause')` 별 라벨 + cell.relevant=false 분기 한국어 라벨 매트릭스 (4 종 × 미가용 사유)
- 출처 링크 화이트리스트: `ALLOWED_HOSTS = ['law.go.kr', 'www.law.go.kr', 'casenote.kr', 'glaw.scourt.go.kr']` 또는 `.go.kr / .or.kr` 도메인. 외부 도메인은 표기 X
- LawyerCTAPanel 은 T4-17 산출, 본 task 는 ComparisonGrid 가 red/amber 시 mount

---
name: T4-18-report-layout
layer: 4
spec_refs: [spec-13 §15 Q11]
depends_on: [T4-13, T4-15, T4-16, T4-17]
status: todo
---

# T4-18 — ReportLayout (3 페이지 공유) + ReportInlineWithOptIn

**Goal:** `features/report/ReportLayout.tsx` 3 페이지 공유 (sticky AppHeader + 좌 ClauseViewer + 우 RiskList) + `ReportInlineWithOptIn.tsx` (AnalyzePage 종결 화면).

## Files

- Create: `frontend/src/features/report/ReportLayout.tsx`, `frontend/src/features/report/ReportInlineWithOptIn.tsx`, `frontend/src/features/report/__tests__/ReportLayout.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { ReportLayout } from '../ReportLayout'

test('sticky AppHeader + 좌 ClauseViewer + 우 RiskList 3 region', () => {
  render(<ReportLayout report={mockReport} optInBanner={null} />, { wrapper: TestProviders })
  expect(screen.getByTestId('layout-header')).toHaveClass(/sticky/)
  expect(screen.getByTestId('clause-viewer')).toBeInTheDocument()
  expect(screen.getByTestId('risk-list')).toBeInTheDocument()
})

test('RiskSummaryLine 표시', () => {
  render(<ReportLayout report={mockReport} optInBanner={null} />)
  expect(screen.getByText(/총 .* 조항 검토/)).toBeInTheDocument()
})

import { ReportInlineWithOptIn } from '../ReportInlineWithOptIn'

test('OptIn banner 상단 표시', () => {
  render(<ReportInlineWithOptIn report={mockReport} onShare={() => {}} onDecline={() => {}} />)
  expect(screen.getByTestId('optin-banner')).toBeInTheDocument()
})

test('share 클릭 → onShare 호출', () => {
  const onShare = vi.fn()
  render(<ReportInlineWithOptIn report={mockReport} onShare={onShare} onDecline={() => {}} />)
  fireEvent.click(screen.getByRole('button', { name: /공유/ }))
  expect(onShare).toHaveBeenCalled()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 3 페이지 (ReportPage / AnalyzePage 종결 / Mode A) 모두 본 layout 사용
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 §15 Q11 의 ReportLayout 추출 + ReportInlineWithOptIn

## Implementation pointer

- `ReportLayout({report, optInBanner})`: 
  - sticky `<AppHeader />` 
  - `<RiskSummaryLine riskSummary={report.risk_summary} />`
  - optInBanner (ReactNode) — null 이면 미표시
  - 2 column grid: 좌 `<ClauseViewer clauses={report.clauses} />` + `<PageNavBar />`, 우 `<RiskList clauses={report.clauses} />`
- `ReportInlineWithOptIn({report, onShare, onDecline})`: `<ReportLayout optInBanner={<OptInBanner ... />} />`. OptInBanner 는 본 컴포넌트 내부 sub

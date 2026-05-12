---
name: T4-17-risk-summary-line
layer: 4
spec_refs: [spec-13 §15, spec-13 §15.2]
depends_on: [T4-15]
status: todo
---

# T4-17 — RiskSummaryLine 1줄 + LawyerCTAPanel

**Goal:** `features/report/RiskSummaryLine.tsx` "총 N 조항 검토 · 위반 X (red+amber) · 부합 Y" 1줄 + `LawyerCTAPanel.tsx` (risk_summary prop + 외부 송출 무료).

## Files

- Create: `frontend/src/features/report/RiskSummaryLine.tsx`, `frontend/src/features/report/LawyerCTAPanel.tsx`, `frontend/src/features/report/__tests__/RiskSummaryLine.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { RiskSummaryLine } from '../RiskSummaryLine'

test('"총 12 조항 검토 · 위반 3 · 부합 9" 포맷', () => {
  render(<RiskSummaryLine riskSummary={{ total_clauses: 12, red_count: 1, amber_count: 2, green_count: 9 }} />)
  expect(screen.getByText(/총 12 조항 검토/)).toBeInTheDocument()
  expect(screen.getByText(/위반 3/)).toBeInTheDocument()
  expect(screen.getByText(/부합 9/)).toBeInTheDocument()
})

test('red+amber=0 → 위반 0 표시 + CTA 비활성 분위기', () => {
  render(<RiskSummaryLine riskSummary={{ total_clauses: 5, red_count: 0, amber_count: 0, green_count: 5 }} />)
  expect(screen.getByText(/위반 0/)).toBeInTheDocument()
})

import { LawyerCTAPanel } from '../LawyerCTAPanel'

test('LawyerCTAPanel — 클릭 시 외부 URL window.open', () => {
  const spy = vi.spyOn(window, 'open').mockReturnValue({} as any)
  render(<LawyerCTAPanel riskSummary={{ red_count: 1, amber_count: 2 } as any} />)
  fireEvent.click(screen.getByRole('button', { name: /변호사/ }))
  expect(spy).toHaveBeenCalledWith(expect.stringMatching(/^https:\/\//), '_blank', 'noopener')
})

test('red+amber=0 → CTA panel render 자체 X', () => {
  const { container } = render(<LawyerCTAPanel riskSummary={{ red_count: 0, amber_count: 0 } as any} />)
  expect(container.firstChild).toBeNull()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 폴백 포맷 안정
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 §15 (HeroSummary 폐기 + RiskSummaryLine 1줄) + §15.2 (LawyerCTAPanel risk_summary prop)

## Implementation pointer

- `RiskSummaryLine({riskSummary})`: `"총 ${total_clauses} 조항 검토 · 위반 ${red_count + amber_count} · 부합 ${green_count}"` 1줄 형태
- `LawyerCTAPanel({riskSummary})`: `if (red_count + amber_count === 0) return null`. 버튼 클릭 → `window.open(LAWYER_PARTNER_URL, '_blank', 'noopener')` — URL 은 env (`VITE_LAWYER_PARTNER_URL`)
- 무료 CTA (변호사법 §109 회피) — 본 panel 은 외부 송출만, 결제·상담 화면 X

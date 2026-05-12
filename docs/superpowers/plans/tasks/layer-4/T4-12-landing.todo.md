---
name: T4-12-landing
layer: 4
spec_refs: [spec-13 D-5, spec-13 D-4-ε]
depends_on: [T4-11, T4-07]
status: todo
---

# T4-12 — LandingPage (Upload-first + SamplesSection)

**Goal:** `pages/LandingPage.tsx` Upload-first + hero + `features/samples/SamplesSection.tsx` Skeleton 3 + `SampleCard.tsx` (risk_summary 라벨 + prebaked_report_id 라우팅).

## Files

- Create: `frontend/src/pages/LandingPage.tsx`, `frontend/src/features/samples/SamplesSection.tsx`, `frontend/src/features/samples/SampleCard.tsx`, `frontend/src/features/samples/__tests__/SamplesSection.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { LandingPage } from '../LandingPage'

test('Upload-first — 메인 CTA 가 업로드 버튼', () => {
  render(<LandingPage />, { wrapper: TestProviders })
  const cta = screen.getByRole('button', { name: /업로드/i })
  expect(cta).toBeInTheDocument()
  expect(cta.compareDocumentPosition(screen.getByTestId('samples-section'))).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
})

test('loading 시 Skeleton 3개', () => {
  queryClient.setQueryData(['samples'], undefined)
  render(<LandingPage />, { wrapper: TestProviders })
  expect(screen.getAllByTestId('sample-skeleton')).toHaveLength(3)
})

test('SampleCard 클릭 → /reports/:prebaked_report_id 이동', () => {
  queryClient.setQueryData(['samples'], [{ id: 's1', prebaked_report_id: 'r1', title: 't', industry: 'i', risk_summary: { total_clauses: 12, red_count: 1, amber_count: 2, green_count: 9 } }])
  render(<LandingPage />, { wrapper: TestProviders })
  fireEvent.click(screen.getByTestId('sample-card-s1'))
  expect(navigateSpy).toHaveBeenCalledWith('/reports/r1', { replace: false })
})

test('risk_summary 라벨 (total/red/amber)', () => {
  // SampleCard 가 "총 N · 위반 X · 부합 Y" 형태 텍스트 포함
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: Skeleton 3개 + 실데이터 swap
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 D-5 의 Upload-first + D-4-ε 의 SampleCard 라벨

## Implementation pointer

- `LandingPage`: `<Hero />` (제목/부제) + `<UploadCta />` (UploadModal trigger) + `<SamplesSection />`
- `SamplesSection`: `useSamples()` → loading 시 `[1,2,3].map(<Skeleton />)`, success 시 `samples.map(<SampleCard />)`
- `SampleCard`: `risk_summary` 라벨 `"총 ${total_clauses} · 위반 ${red_count + amber_count} · 부합 ${green_count}"` (RiskSummaryLine 와 동일 포맷). 클릭 → `navigateAfterMode(navigate, { mode: 'A', to: \`/reports/${prebaked_report_id}\` })`

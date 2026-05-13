---
name: T4-21-report-page
layer: 4
spec_refs: [spec-12 §5.4]
depends_on: [T4-18, T4-19]
status: todo
---

# T4-21 — ReportPage

**Goal:** `pages/ReportPage.tsx` URL `/reports/:id` → useReport → ReportLayout + InlineReportError 분기.

## Files

- Create: `frontend/src/pages/ReportPage.tsx`, `frontend/src/pages/__tests__/ReportPage.test.tsx`

## Acceptance test

```tsx
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { ReportPage } from '../ReportPage'

test('useReport success → ReportLayout 렌더', async () => {
  queryClient.setQueryData(['reports', 'r1'], mockReport)
  render(<MemoryRouter initialEntries={['/reports/r1']}><Routes><Route path="/reports/:id" element={<ReportPage />} /></Routes></MemoryRouter>, { wrapper: TestProviders })
  await waitFor(() => expect(screen.getByTestId('clause-viewer')).toBeInTheDocument())
})

test('useReport 404 → InlineReportError (unknown)', async () => {
  fetchSpy.mockResolvedValue({ status: 404, json: async () => ({ type: 'unknown', title: '리포트를 찾을 수 없음' }) })
  render(<MemoryRouter initialEntries={['/reports/nope']}><Routes><Route path="/reports/:id" element={<ReportPage />} /></Routes></MemoryRouter>, { wrapper: TestProviders })
  expect(await screen.findByText(/리포트를 찾을 수 없음/)).toBeInTheDocument()
})

test('analysis_no_clauses 응답 → 변호사 CTA 분기', async () => {
  // report 가 200 이지만 clauses=[] 인 경우 — InlineReportError 분기
})

test('loading → spinner', () => {
  // useReport isLoading 일 때
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: msw stub
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §5.4 의 ReportPage

## Implementation pointer

- `ReportPage`: `const { id } = useParams<{id: string}>()` + `useReport(id)`
- 분기: 
  - `isLoading` → spinner
  - `error` → `<InlineReportError problem={resolveProblemFromError(error)} />`
  - `data.clauses.length === 0` → `<InlineReportError problem={{type: 'analysis_no_clauses'}} />`
  - else → `<ReportLayout report={data} optInBanner={null} />`

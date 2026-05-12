---
name: T4-20-analyze-page
layer: 4
spec_refs: [spec-12 §5.3]
depends_on: [T4-06, T4-09, T4-10, T4-11, T4-18, T4-05]
status: todo
---

# T4-20 — AnalyzePage 조립

**Goal:** `pages/AnalyzePage.tsx` — UploadModal trigger 결과 → useAnalyze + StageProgress + Tier 1 fake 분기 + 종결 ReportInlineWithOptIn + OptInModal 표시.

## Files

- Create: `frontend/src/pages/AnalyzePage.tsx`, `frontend/src/pages/__tests__/AnalyzePage.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { AnalyzePage } from '../AnalyzePage'

test('초기 진입 시 StageProgress + cancel CTA', async () => {
  render(<AnalyzePage />, { wrapper: TestProviders.withSubmit(mockSubmit) })
  fireEvent.click(screen.getByRole('button', { name: /업로드/ }))
  // submit 후 tier2_running
  expect(await screen.findByTestId('stage-progress')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /취소/ })).toBeInTheDocument()
})

test('Tier 1 hit → useTierOneFakeStream 시작 → 15초 후 종결', async () => {
  vi.useFakeTimers()
  // tier1_hit 이벤트 시뮬레이션
})

test('Tier 2 done → ReportInlineWithOptIn 표시 + OptInModal open', async () => {
  // tier2_done_pending_optin state → 종결 화면 + 모달
})

test('opt-in 비공유 클릭 → tier2_done_opted_out → ReportPage 로 replace', () => {
  // 종결 화면 유지 또는 /reports/:id replace navigate
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: msw stub
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §5.3 의 AnalyzePage 조립

## Implementation pointer

- `AnalyzePage`: `const { state, submit, cancel, dispatch } = useAnalyze()` + `useSseSubscription({ url: ..., onEvent })` 조건부 + `useTierOneFakeStream` 조건부 (state.kind === 'tier1_fake_stream')
- state 분기 렌더:
  - `idle` → `<UploadModal />` (페이지 진입 시 자동 open)
  - `uploading` → spinner
  - `tier1_fake_stream` / `tier2_running` → `<StageProgress />` + cancel button (Tier 1 disabled)
  - `tier2_done_pending_optin` → `<ReportInlineWithOptIn />` + `<OptInModal open=true />`
  - `tier2_done_opted_in` / `tier2_done_opted_out` → `<ReportInlineWithOptIn optInBanner={null} />`
  - `tier2_failed` / `inline_report_error` → `<InlineReportError problem={...} />`
  - `tier2_cancelled` → "분석이 취소되었습니다" + 다시 업로드 CTA
- opt-in 결정 시 routing.ts 의 `mode: 'terminal'` 적용 (replace)

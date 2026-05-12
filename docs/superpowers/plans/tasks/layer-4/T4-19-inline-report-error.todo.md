---
name: T4-19-inline-report-error
layer: 4
spec_refs: [spec-13 §13.5, spec-10 §9.4]
depends_on: [T4-18]
status: todo
---

# T4-19 — InlineReportError (analysis_no_clauses + 9종 분기)

**Goal:** `features/report/InlineReportError.tsx` — analysis_no_clauses 분기 + 변호사 CTA + 다른 RFC 7807 code 9종 분기.

## Files

- Create: `frontend/src/features/report/InlineReportError.tsx`, `frontend/src/features/report/__tests__/InlineReportError.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { InlineReportError } from '../InlineReportError'

test('analysis_no_clauses → 변호사 CTA 표시', () => {
  render(<InlineReportError problem={{ type: 'analysis_no_clauses', title: '분석 가능한 조항이 없음' }} />)
  expect(screen.getByRole('button', { name: /변호사/ })).toBeInTheDocument()
})

test('parse_failed → 다시 업로드 안내', () => {
  render(<InlineReportError problem={{ type: 'parse_failed' }} />)
  expect(screen.getByText(/다시 업로드/)).toBeInTheDocument()
})

test('upstream_unavailable → 잠시 후 재시도 안내', () => {
  render(<InlineReportError problem={{ type: 'upstream_unavailable' }} />)
  expect(screen.getByText(/잠시 후 다시/)).toBeInTheDocument()
})

test('서버 title 우선 사용 (resolveFallback 위임)', () => {
  render(<InlineReportError problem={{ type: 'parse_failed', title: '커스텀 메시지' }} />)
  expect(screen.getByText('커스텀 메시지')).toBeInTheDocument()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 9종 code 분기 cover (resolveFallback 위임)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 §13.5 (analysis_no_clauses + 변호사 CTA) + spec-10 §9.4 (9 RFC 7807 code)

## Implementation pointer

- `InlineReportError({problem})`: `const fb = resolveFallback(problem)` → 카드 형태로 title + detail + 분기별 CTA
- 분기별 CTA: 
  - `analysis_no_clauses` → 변호사 CTA (외부 송출)
  - `parse_failed` / `pdf_password_protected` → 다시 업로드 (Landing 이동)
  - `file_too_large` / `invalid_extension` → Landing 이동
  - `upstream_unavailable` / `rate_limited` → "잠시 후 다시 시도" + 1분 후 재시도 버튼
  - `forbidden_admin` → /admin gate 이동
  - `unknown` → generic + 다시 시도

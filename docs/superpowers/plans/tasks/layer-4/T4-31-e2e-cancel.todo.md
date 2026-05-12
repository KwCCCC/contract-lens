---
name: T4-31-e2e-cancel
layer: 4
spec_refs: [spec-12 §5.3, spec-8 §4.3]
depends_on: [T4-20]
status: todo
---

# T4-31 — E2E Playwright cancel

**Goal:** `frontend/e2e/cancel.spec.ts` — running 상태에서 cancel 버튼 → cancelled state + ProblemDetails 없음.

## Files

- Create: `frontend/e2e/cancel.spec.ts`

## Acceptance test

```ts
import { test, expect } from '@playwright/test'

test('running 중 cancel 버튼 → cancelled state', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /업로드/ }).click()
  const fc = page.waitForEvent('filechooser'); await page.getByTestId('file-input').click()
  await (await fc).setFiles('e2e/fixtures/sample-pdfs/sample-1-normal-cachemiss.pdf')
  await page.getByRole('button', { name: /업로드/ }).click()

  await expect(page.getByTestId('stage-progress')).toBeVisible()

  // running 상태에서 cancel
  await page.getByRole('button', { name: /취소/ }).click()

  // cancelled state
  await expect(page.getByText(/분석이 취소/)).toBeVisible()

  // ProblemDetails / 에러 분기 표시 X
  await expect(page.getByTestId('inline-report-error')).not.toBeVisible()

  // 다시 업로드 CTA 노출
  await expect(page.getByRole('button', { name: /다시 업로드/ })).toBeVisible()
})

test('Tier 1 fake stream 중에는 cancel 버튼 비활성', async ({ page }) => {
  // sample 클릭 후 useTierOneFakeStream 진행 — cancel disabled
})
```

## DoD

- [ ] G-1: 2 test 통과
- [ ] G-2: cancelled state stable
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §5.3 의 cancel + spec-8 §4.3 의 ProblemDetails 없는 정상 cancel

## Implementation pointer

- backend `DELETE /api/v1/jobs/:id` 가 200 즉시 응답
- frontend reducer `cancel` action → state.kind = 'tier2_cancelled' + AbortController.abort()
- Tier 1 fake stream 중 cancel 버튼은 `disabled={state.kind === 'tier1_fake_stream'}`

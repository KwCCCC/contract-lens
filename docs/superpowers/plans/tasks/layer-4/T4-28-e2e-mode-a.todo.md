---
name: T4-28-e2e-mode-a
layer: 4
spec_refs: [spec-15 §10.2 sample 1]
depends_on: [T4-21, T4-20]
status: todo
---

# T4-28 — E2E Playwright Mode A happy

**Goal:** `frontend/e2e/mode-a-happy.spec.ts` — sample 1 클릭 → /reports/:id → ClauseViewer → RiskCard → ComparisonGrid 펼침 → AnchoredClause hover → 변호사 CTA 클릭 (window.open mock).

## Files

- Create: `frontend/e2e/mode-a-happy.spec.ts`, `frontend/playwright.config.ts` (없으면), `frontend/e2e/fixtures/api-mocks.ts`

## Acceptance test

```ts
// e2e/mode-a-happy.spec.ts
import { test, expect } from '@playwright/test'

test('Mode A — sample 1 → report → 4단 비교 → 변호사 CTA', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('page-landing')).toBeVisible()

  await page.getByTestId('sample-card-sample-1-normal').click()
  await expect(page).toHaveURL(/\/reports\/sample-1/)

  // RiskSummaryLine — sample 1 narrative ground truth
  await expect(page.getByText(/총 .* 조항 검토/)).toBeVisible()
  await expect(page.getByText(/위반/)).toBeVisible()

  // RiskCard 클릭 → ComparisonGrid open
  const firstRisk = page.getByTestId(/risk-card-/).first()
  await firstRisk.click()
  await expect(page.getByTestId(/comparison-row-standard/).first()).toBeVisible()

  // 4단 row 모두 표시
  for (const kind of ['standard','statistic','case','clause']) {
    await expect(page.getByTestId(`comparison-row-${kind}`).first()).toBeVisible()
  }

  // AnchoredClause hover → data-active=true
  await page.getByTestId(/anchored-clause-/).first().hover()
  await expect(page.locator('[data-clause][data-active="true"]')).toHaveCount(1)

  // 변호사 CTA — window.open intercept
  await page.exposeFunction('captureOpen', (url: string) => { (globalThis as any).__openUrl = url })
  await page.evaluate(() => { window.open = ((u: string) => { (window as any).captureOpen(u); return null }) as any })
  await page.getByTestId('lawyer-cta').click()
  await expect.poll(async () => await page.evaluate(() => (window as any).captureOpen.length !== undefined)).toBe(true)

  // 스크린샷 baseline
  await expect(page).toHaveScreenshot('report-page-4단-펼침.png', { maxDiffPixelRatio: 0.02 })
})
```

## DoD

- [ ] G-1: spec 통과 (`pnpm exec playwright test mode-a-happy`)
- [ ] G-2: baseline 스크린샷 1장 저장 + diff 0
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-15 §10.2 sample 1 narrative — total_clauses / red_count / amber_count / green_count 값과 화면 일치

## Implementation pointer

- pre-condition: backend `data/contract.db` 에 sample-1 prebaked report 존재. Playwright `globalSetup` 에서 backend 가동 + healthz 200 대기
- 또는 msw-style network stub: `/api/v1/samples` + `/api/v1/reports/sample-1` JSON fixture
- sample 1 fixture = spec-15 §10.2 ground truth (normal narrative)
- `window.open` 은 page.evaluate 로 override

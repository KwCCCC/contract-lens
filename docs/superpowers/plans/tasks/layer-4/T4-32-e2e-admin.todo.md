---
name: T4-32-e2e-admin
layer: 4
spec_refs: [spec-14 §6]
depends_on: [T4-27]
status: todo
---

# T4-32 — E2E Playwright admin

**Goal:** `frontend/e2e/admin.spec.ts` — token 입력 → KPI 5초 후 자동 갱신 (network intercept count).

## Files

- Create: `frontend/e2e/admin.spec.ts`

## Acceptance test

```ts
import { test, expect } from '@playwright/test'

test('admin token 입력 → KPI 5초 자동 갱신', async ({ page }) => {
  await page.goto('/admin')
  await expect(page.getByLabelText(/토큰/)).toBeVisible()

  let statsCallCount = 0
  await page.route('/api/v1/admin/stats', route => {
    statsCallCount++
    route.fulfill({ status: 200, body: JSON.stringify({ running_jobs: 1, total_cost_usd: 0.1, cost_per_analysis_usd: 0.05, has_recent_error: false }) })
  })

  await page.getByLabelText(/토큰/).fill('test-admin-token')
  await page.getByRole('button', { name: /확인/ }).click()

  await expect(page.getByTestId('kpi-running')).toBeVisible()

  // 첫 호출
  await expect.poll(() => statsCallCount).toBeGreaterThanOrEqual(1)

  // 5초 후 두 번째 호출
  await page.waitForTimeout(5500)
  await expect.poll(() => statsCallCount).toBeGreaterThanOrEqual(2)

  // 스크린샷 baseline
  await expect(page).toHaveScreenshot('admin-dashboard.png', { maxDiffPixelRatio: 0.02 })
})

test('잘못된 토큰 → 401 → 게이트 복귀', async ({ page }) => {
  await page.route('/api/v1/admin/**', route => route.fulfill({ status: 401 }))
  await page.goto('/admin')
  await page.getByLabelText(/토큰/).fill('wrong')
  await page.getByRole('button', { name: /확인/ }).click()
  await expect(page.getByLabelText(/토큰/)).toBeVisible({ timeout: 5_000 })
})
```

## DoD

- [ ] G-1: 2 test 통과
- [ ] G-2: 5초 polling 자동 갱신 검증
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 §6 의 admin

## Implementation pointer

- `page.route` 로 backend 응답 stub
- 5초 polling 검증: `statsCallCount` 1→2 증분 + `waitForTimeout(5500)`
- baseline: admin-dashboard 4 위젯 (KPI + donut + per-api + recent-errors)

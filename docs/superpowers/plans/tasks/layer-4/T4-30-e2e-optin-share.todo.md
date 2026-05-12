---
name: T4-30-e2e-optin-share
layer: 4
spec_refs: [spec-5 D-2, spec-12 Q6]
depends_on: [T4-29]
status: todo
---

# T4-30 — E2E Playwright opt-in 공유 분기 + 영속

**Goal:** `frontend/e2e/optin-share.spec.ts` — Mode B opt-in=true 분기 → reports 영속 → 새로고침 후 GET /reports/:id 200.

## Files

- Create: `frontend/e2e/optin-share.spec.ts`

## Acceptance test

```ts
import { test, expect } from '@playwright/test'

test('Mode B + opt-in 공유 → 새로고침 후 영속', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /업로드/ }).click()
  const fc = page.waitForEvent('filechooser'); await page.getByTestId('file-input').click()
  await (await fc).setFiles('e2e/fixtures/sample-pdfs/sample-1-normal-cachemiss.pdf')
  await page.getByRole('button', { name: /업로드/ }).click()

  // analyze → done → OptInModal
  await expect(page.getByTestId('optin-modal')).toBeVisible({ timeout: 30_000 })

  // 공유 클릭
  await page.getByRole('button', { name: /공유/ }).click()

  // URL = /reports/:id
  await expect(page).toHaveURL(/\/reports\/[a-z0-9-]+/)
  const url = page.url()

  // 새로고침 → GET /reports/:id 200 → ClauseViewer 표시
  await page.reload()
  await expect(page.getByTestId('clause-viewer')).toBeVisible()

  // 동일 URL 로 직접 진입도 가능
  const ctx = page.context()
  const page2 = await ctx.newPage()
  await page2.goto(url)
  await expect(page2.getByTestId('clause-viewer')).toBeVisible()
})
```

## DoD

- [ ] G-1: spec 통과
- [ ] G-2: reports DB row 영속 검증 (SQL 직접 조회 또는 새 page 재진입)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-5 D-2 (opt-in 공유 → 영속) + spec-12 Q6 (새로고침 후 GET 200)

## Implementation pointer

- 본 spec 은 backend 실 가동 전제 (cache 영속 검증)
- 또는 stub 시: `POST /api/v1/optin/share` 응답에 `{ report_id }` + 후속 `GET /api/v1/reports/:id` 200 mock
- 새 page 진입은 동일 sessionStorage 가 아닌 fresh context — backend 영속 검증

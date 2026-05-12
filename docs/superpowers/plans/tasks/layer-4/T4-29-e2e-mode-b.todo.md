---
name: T4-29-e2e-mode-b
layer: 4
spec_refs: [spec-12 §5.3]
depends_on: [T4-20, T4-28]
status: todo
---

# T4-29 — E2E Playwright Mode B happy

**Goal:** `frontend/e2e/mode-b-happy.spec.ts` — PDF 업로드 (sample-1-normal.pdf, sha256 unmatch 가공) → 9 stage event 순차 → done → OptInModal → 비공유 → ReportInlineWithOptIn.

## Files

- Create: `frontend/e2e/mode-b-happy.spec.ts`, `frontend/e2e/fixtures/sample-pdfs/sample-1-normal-cachemiss.pdf`

## Acceptance test

```ts
import { test, expect } from '@playwright/test'

test('Mode B — PDF 업로드 → 9 stage → opt-in 비공유 → report', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /업로드/ }).click()

  const fileChooserPromise = page.waitForEvent('filechooser')
  await page.getByTestId('file-input').click()
  const fc = await fileChooserPromise
  await fc.setFiles('e2e/fixtures/sample-pdfs/sample-1-normal-cachemiss.pdf')

  await page.getByRole('button', { name: /업로드/ }).click()

  // /analyze 로 replace
  await expect(page).toHaveURL(/\/analyze/)
  await expect(page.getByTestId('stage-progress')).toBeVisible()

  // 9 stage 순차 표시 (stub or real backend)
  for (const stage of ['queued','parsing','extracting','classifying','retrieving','comparing','finalizing','done']) {
    await expect(page.getByTestId(`stage-row-${stage}`)).toBeVisible({ timeout: 30_000 })
  }

  // done → OptInModal open
  await expect(page.getByTestId('optin-modal')).toBeVisible()

  // 비공유 클릭 → 종결 화면
  await page.getByRole('button', { name: /비공유/ }).click()
  await expect(page.getByTestId('clause-viewer')).toBeVisible()
  await expect(page.getByTestId('optin-modal')).not.toBeVisible()

  // 스크린샷 — analyze stage 3 + stage 7 + 종결 3장
  // (별도 spec 또는 본 spec 끝에)
})
```

## DoD

- [ ] G-1: spec 통과 (Upstage 정상 또는 stub)
- [ ] G-2: 30초 내 stage done 도달 (Upstage 정상 시) / stub 시 즉시
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §5.3 의 Mode B 흐름

## Implementation pointer

- backend 실 가동 시: `/api/v1/jobs` POST → tier 2 → SSE 9 stage
- stub 시: `page.route('/api/v1/jobs/**/events', ...)` SSE response 9 chunk
- PDF 가공: 기존 sample-1-normal.pdf 에서 임의 byte 추가 → sha256 mismatch → cache miss → tier 2 강제
- baseline 스크린샷: analyzing stage 3 (classifying) / stage 7 (finalizing) / 종결 ReportInline

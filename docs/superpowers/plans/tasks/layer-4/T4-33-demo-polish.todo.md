---
name: T4-33-demo-polish
layer: 4
spec_refs: [INDEX §이미 정해진 사항]
depends_on: [T4-21, T4-20, T4-12]
status: todo
---

# T4-33 — demo polish (placeholder 카드 풀구현 + Tier 2 라이브 + 모바일)

**Goal:** `demo/index.html` baseline 이상 검증 — 시연 단축 placeholder 카드 3건 풀구현 + Tier 2 라이브 분석 흐름 추가 + 풍문 단계별 메세지 정렬 + 모바일 width 768px 검증.

## Files

- Modify: `frontend/src/pages/LandingPage.tsx`, `frontend/src/features/samples/SampleCard.tsx`
- Create: `frontend/e2e/demo-polish.spec.ts`

## Acceptance test

```ts
import { test, expect } from '@playwright/test'

test('SampleCard 3건 = placeholder 아닌 실제 데이터 (title/industry/risk_summary)', async ({ page }) => {
  await page.goto('/')
  const cards = page.getByTestId(/sample-card-/)
  await expect(cards).toHaveCount(3)
  for (let i = 0; i < 3; i++) {
    const card = cards.nth(i)
    await expect(card.getByText(/조항 검토/)).toBeVisible() // risk_summary 라벨
    await expect(card.getByText(/업종|산업|.+/)).toBeVisible() // industry
  }
})

test('Tier 2 라이브 분석 흐름 — sample-cachemiss 업로드 → 9 stage 실행', async ({ page }) => {
  // sample-1-normal-cachemiss.pdf 업로드 → 9 stage 진행 → done
})

test('모바일 width 768px — layout 깨짐 없음', async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 1024 })
  await page.goto('/')
  await expect(page.getByTestId('page-landing')).toBeVisible()
  await expect(page.getByRole('button', { name: /업로드/ })).toBeVisible()
  await expect(page.getByTestId(/sample-card-/).first()).toBeVisible()
  await expect(page).toHaveScreenshot('landing-mobile-768.png', { maxDiffPixelRatio: 0.05 })
})

test('AnalyzePage stage 메세지 정렬 (9 stage 한글 라벨 fallback)', async ({ page }) => {
  // STAGE_LABEL_FALLBACK 가 backend stage 라벨 누락 시 화면 표시 검증
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: demo/index.html baseline 과 frontend 시각 비교 시 동등 이상 (수동 검증 또는 스크린샷 diff 50% 이내 허용)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: INDEX §이미 정해진 사항 (placeholder 풀구현 + Tier 2 라이브 + 모바일 768px)

## Implementation pointer

- placeholder 카드 3 → spec-15 §10.2 의 3 narrative (sample-1-normal / sample-2-caution / sample-3-illegal) 데이터로 채움
- Tier 2 라이브: cache miss 가 발생하도록 sample-cachemiss PDF 별도 fixture
- 모바일: Tailwind responsive breakpoint (`md:` 등) 적용. 좌우 grid → 모바일 stack
- 풍문 단계별 메세지: STAGE_LABEL_FALLBACK 검증 + 백엔드 stage 누락 시 fallback 매핑

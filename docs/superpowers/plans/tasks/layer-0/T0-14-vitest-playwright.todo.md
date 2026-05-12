---
name: T0-14-vitest-playwright
layer: 0
spec_refs: [spec-16 §5, spec-16 §6]
depends_on: [T0-12-shadcn-primitives]
status: todo
---

# T0-14 — vitest + Playwright config + smoke test

**Goal:** `frontend/vitest.config.ts` (jsdom + RTL setup) + `frontend/playwright.config.ts` (chromium, baseURL env) + 각각 smoke test 1개.

## Files

- Create: `frontend/vitest.config.ts`, `frontend/vitest.setup.ts` (RTL `@testing-library/jest-dom`), `frontend/playwright.config.ts`, `frontend/src/tests/smoke.test.tsx`, `frontend/e2e/smoke.spec.ts`, `frontend/.gitignore` (playwright-report, test-results)

## Acceptance test

```bash
cd frontend
pnpm test --run
# vitest smoke: App 컴포넌트 render + 'Pretendard' fontFamily 검증

pnpm exec playwright install --with-deps chromium
pnpm exec playwright test --reporter=list
# playwright smoke: localhost (vite dev preview) 접속 + index.html title 검증
```

## DoD

- [ ] G-1: 두 명령 모두 통과
- [ ] G-2: vitest coverage 보고 정상 (`pnpm test --coverage` exit 0)
- [ ] G-3: ts strict clean (test 파일도 strict)
- [ ] G-4: spec-16 §5 vitest config + §6 playwright config 의 매트릭스 (jsdom/chromium-only/baseURL env/screenshot mode) 정확히 일치

## Implementation pointer

- spec-16 §5: vitest `environment='jsdom'`, `setupFiles=['vitest.setup.ts']`, `globals=true`, `coverage.reporter=['text','html']`
- spec-16 §6: playwright `use.baseURL=process.env.PLAYWRIGHT_BASE_URL || 'http://localhost:5173'`, `projects=[chromium only]`, `webServer={command: 'pnpm preview', port: 4173, reuseExistingServer: !process.env.CI}`
- vitest.setup.ts: `import '@testing-library/jest-dom/vitest';`
- `smoke.test.tsx`:
  ```tsx
  import { render, screen } from '@testing-library/react';
  import App from '../App';
  test('renders Pretendard body', () => {
    render(<App />);
    expect(document.body).toBeInTheDocument();
  });
  ```
- `e2e/smoke.spec.ts`:
  ```ts
  import { test, expect } from '@playwright/test';
  test('home loads', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/계약돋보기/);
  });
  ```
- spec-16 §6 screenshot mode: Layer 4 의 UI task DoD 에서 baseline 저장 + diff 0

---
name: T4-01-router-shell
layer: 4
spec_refs: [spec-12 D-3, spec-12 §5]
depends_on: [T3-21]
status: todo
---

# T4-01 — Router shell + 4 페이지 placeholder + NotFound + 네비 정책

**Goal:** `frontend/src/routes.tsx` 에 React Router v6 + AppShell + 4 페이지 placeholder + NotFound + `lib/routing.ts` (Mode A push / Mode B replace / 종결 replace) 정책 함수.

## Files

- Create: `frontend/src/routes.tsx`, `frontend/src/layout/AppShell.tsx`, `frontend/src/layout/AppHeader.tsx`, `frontend/src/lib/routing.ts`, `frontend/src/pages/{LandingPage,AnalyzePage,ReportPage,AdminPage,NotFound}.tsx`, `frontend/src/__tests__/routes.test.tsx`

## Acceptance test

```ts
// __tests__/routes.test.tsx
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AppRoutes } from '../routes'

test('renders Landing at /', () => {
  render(<MemoryRouter initialEntries={['/']}><AppRoutes /></MemoryRouter>)
  expect(screen.getByTestId('page-landing')).toBeInTheDocument()
})

test('matches /analyze, /reports/:id, /admin, NotFound', () => {
  for (const [path, tid] of [['/analyze', 'page-analyze'], ['/reports/abc', 'page-report'], ['/admin', 'page-admin'], ['/no-such', 'page-notfound']]) {
    const { unmount } = render(<MemoryRouter initialEntries={[path]}><AppRoutes /></MemoryRouter>)
    expect(screen.getByTestId(tid)).toBeInTheDocument()
    unmount()
  }
})

import { navigateAfterMode } from '../lib/routing'
test('Mode A push, Mode B replace, terminal replace', () => {
  const nav = vi.fn()
  navigateAfterMode(nav, { mode: 'A', to: '/reports/x' }); expect(nav).toHaveBeenCalledWith('/reports/x', { replace: false })
  navigateAfterMode(nav, { mode: 'B', to: '/analyze' }); expect(nav).toHaveBeenCalledWith('/analyze', { replace: true })
  navigateAfterMode(nav, { mode: 'terminal', to: '/reports/y' }); expect(nav).toHaveBeenCalledWith('/reports/y', { replace: true })
})
```

## DoD

- [ ] G-1: 위 test 통과
- [ ] G-2: vitest + RTL setup OK
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §5 의 4 페이지 ↔ Router config 1:1

## Implementation pointer

- `routes.tsx`: `<Routes><Route element={<AppShell />}><Route index element={<LandingPage />} />...</Route></Routes>`
- `AppShell`: `<><AppHeader /><Outlet /></>`
- `AppHeader`: 로고 클릭 → `navigate('/')`. admin link 는 `import.meta.env.DEV || sessionStorage.getItem('admin_token')` 일 때만 표시 (T4-22 후 활성)
- `routing.ts`: `navigateAfterMode(navigate, {mode, to})` → mode A 는 push, mode B 와 terminal 은 replace

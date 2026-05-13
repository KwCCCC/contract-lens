---
name: T0-10-design-tokens
layer: 0
spec_refs: [spec-11 §1, spec-11 §2, spec-11 §7.1]
depends_on: [T0-03-frontend-pnpm]
status: todo
---

# T0-10 — globals.css CSS variable 단일 소스 + Tailwind 참조

**Goal:** `frontend/src/globals.css` 의 `:root` 가 도메인 토큰 (`--paper`, `--ink-*`, `--cta-*`, `--risk-*`) 의 raw HSL 값을 보유. shadcn semantic 변수 (`--background`, `--primary`, `--destructive`, `--border`, `--ring`) 는 도메인 토큰을 *참조*. `tailwind.config.ts` 는 `hsl(var(--...))` 함수 참조만 — drift 불가.

## Files

- Create: `frontend/src/globals.css`
- Modify: `frontend/tailwind.config.ts` (color 섹션 = `hsl(var(...))`), `frontend/src/main.tsx` (`import './globals.css'`)

## Acceptance test

```bash
cd frontend
grep -E "^\s*--paper:" src/globals.css
grep -E "^\s*--ink-500:" src/globals.css
grep -E "^\s*--cta-500:" src/globals.css
grep -E "^\s*--risk-red:" src/globals.css
grep -E "^\s*--risk-amber:" src/globals.css
grep -E "^\s*--risk-green:" src/globals.css
grep -E "^\s*--risk-bg-red:" src/globals.css
grep -E "^\s*--risk-bg-amber:" src/globals.css
grep -E "^\s*--background:" src/globals.css | grep -q 'var(--paper)'
grep -E "^\s*--ring:" src/globals.css | grep -q 'var(--cta-'

# Tailwind config 가 raw HSL 미사용 (drift 게이트)
! grep -E "'#[0-9a-fA-F]{3,}'" tailwind.config.ts
grep -E "hsl\(var\(--" tailwind.config.ts | head -1

pnpm build
test -f dist/index.html
```

## DoD

- [ ] G-1: 위 grep 명령 모두 hit + `pnpm build` 성공
- [ ] G-2: N/A (CSS 만)
- [ ] G-3: eslint clean, `tsc --noEmit` 통과
- [ ] G-4: spec-11 §2 토큰 표의 *모든* 토큰이 `globals.css` 에 존재 (paper/ink 7 단계/cta 5 단계/risk red·amber·green + risk-bg-red·risk-bg-amber). spec-11 §7.1 WCAG 보정: `--ink-500: 222 47% 31%;` (slate-600 = #475569)

## Implementation pointer

- spec-11 §1: 단일 소스 via CSS variables. 토큰의 *변수의 변수* 패턴.
- spec-11 §2 type scale 는 T0-12 에서 cva 또는 Tailwind `@layer components` 로 채움 (현재 task 는 color 토큰만)
- 값은 HSL space 만 (`222 47% 11%` 같은 hsl-args 형식). `hsl(...)` wrap 은 Tailwind config 측
- shadcn 표준 mapping:
  - `--background: var(--paper);`
  - `--foreground: var(--ink-900);`
  - `--primary: var(--cta-500);`
  - `--primary-foreground: var(--paper);`
  - `--destructive: var(--risk-red);`
  - `--border: var(--ink-100);`
  - `--ring: var(--cta-400);`
- `tailwind.config.ts` color 섹션 = `colors: { background: 'hsl(var(--background))', primary: 'hsl(var(--primary))', ... }` + 도메인 직접 노출 `paper/ink/cta/risk` shorthand 도 추가
- Dark mode 미도입 (spec-11 D-7)

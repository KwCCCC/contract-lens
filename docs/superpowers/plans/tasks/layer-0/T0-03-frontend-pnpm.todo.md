---
name: T0-03-frontend-pnpm
layer: 0
spec_refs: [spec-1 §3, spec-1 §S-2, spec-1 §S-7, spec-12 D-4, spec-12 D-5, spec-16 §5]
depends_on: [T0-01-monorepo-scaffold]
status: todo
---

# T0-03 — frontend pnpm scaffold

**Goal:** Vite + React 18 + TS strict + Tailwind v3 + 후속 layer 의존성 (TanStack Query / Router / openapi-fetch / openapi-typescript / json-schema-to-typescript / json-schema-to-zod / cva / clsx / tailwind-merge / Radix primitives via shadcn / Playwright / Vitest / RTL / msw) 셋업.

## Files

- Create: `frontend/package.json`, `frontend/pnpm-lock.yaml` (pnpm install 산출), `frontend/tsconfig.json`, `frontend/tsconfig.node.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx` (빈 + Pretendard 검증용 텍스트), `frontend/tailwind.config.ts`, `frontend/postcss.config.js`, `frontend/.eslintrc.cjs`, `frontend/.prettierrc`

## Acceptance test

```bash
cd frontend
pnpm install
pnpm typecheck
pnpm build
test -f dist/index.html
pnpm run --silent --help | grep -q "gen"   # T3-20 에서 추가될 hook 자리만 확보 (placeholder script)
```

## DoD

- [ ] G-1: 위 명령 통과
- [ ] G-2: N/A (test infra 는 T0-14)
- [ ] G-3: `pnpm lint` clean (eslint), `pnpm typecheck` (`tsc --noEmit`) clean
- [ ] G-4: spec-1 §3 의 frontend stack 표 모두 의존성 등재. spec-12 D-4 의 gen 도구 3종 (openapi-typescript, json-schema-to-typescript, json-schema-to-zod) 등재

## Implementation pointer

- spec-1 §S-2 Vite + plugin-react 만, S-7 Tailwind v3
- spec-12 §3 path alias `@` = `src/`, vite plugin = `@vitejs/plugin-react` 만
- spec-12 D-5 env = `VITE_API_BASE` 1개 (vite-env.d.ts 에 타입)
- tsconfig strict 옵션 일체 ON (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride`)
- 의존성:
  - dependencies: `react`, `react-dom`, `react-router-dom`, `@tanstack/react-query`, `openapi-fetch`, `class-variance-authority`, `clsx`, `tailwind-merge`, `lucide-react`
  - devDependencies: `vite`, `@vitejs/plugin-react`, `typescript`, `tailwindcss`, `postcss`, `autoprefixer`, `openapi-typescript`, `json-schema-to-typescript`, `json-schema-to-zod`, `eslint`, `prettier`, `vitest`, `@playwright/test`, `@testing-library/react`, `msw`
  - (shadcn primitives 의존 Radix 패키지는 T0-12 에서 cli 가 자동 추가)
- scripts: `dev`, `build`, `preview`, `typecheck`, `lint`, `format:check`, `test`, `gen` (placeholder = `echo TODO`)

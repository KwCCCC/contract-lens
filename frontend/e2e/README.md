# Playwright e2e

D-83 (2026-05-13): mock route 기반 spec 5건 작성. chromium 설치 + 실 backend 연결 = staging T-S3 (시연 D-3 = 2026-05-19).

## spec 목록

| spec | 실행 가능 (현 시점) | 의존 |
|---|---|---|
| smoke.spec.ts | yes | (page load 만) |
| landing-mode-a.spec.ts | yes (mock) | mock /api/v1/{config,samples,reports/*} |
| mobile-responsive.spec.ts | yes (mock) | 375px viewport |
| landing-mode-b.spec.ts | no (test.skip) | backend SSE + upload |
| opt-in.spec.ts | no (test.skip) | backend SSE opt_in_pending |
| admin-guard.spec.ts | yes (mock) | mock /api/v1/admin/* |

## 실행 (시연 D-3 staging T-S3)

```bash
cd frontend
pnpm exec playwright install chromium
pnpm build
pnpm exec playwright test
```

기본 webServer = `pnpm preview --host 127.0.0.1 --port 4173` (playwright.config.ts).

## 본 chain (D-83) scope

mock 기반 spec 5건 작성 + SamplesSection 모바일 반응형 (`grid-cols-1 sm:grid-cols-2 md:grid-cols-3`) 적용까지.

실 backend 연결 (Mode B SSE, opt-in, Tier 2 라이브 cache miss) = staging T-S3/T-S4.

---
name: T-S3-playwright-e2e-real
layer: staging
spec_refs: [spec-12 §5.3, spec-13 §SampleCard, INDEX.md Phase 3]
depends_on: [T4-33-demo-polish]
status: todo
sprint: demo-D-3
---

# T-S3 — Playwright chromium 설치 + 실 e2e 5건 실행 (시연 D-3)

**Goal:** D-83 결정에 따라 frontend/e2e/ 의 5 spec 을 backend 가동 + chromium 설치
환경에서 실 실행. 5건 모두 PASS.

## Acceptance test

```bash
cd frontend
pnpm exec playwright install chromium
pnpm build
# backend Railway preview 가동 + VITE_API_BASE 환경변수 설정 (또는 local dev)
pnpm exec playwright test
echo $?  # 0
```

## DoD

- [ ] smoke.spec.ts PASS
- [ ] landing-mode-a.spec.ts PASS (mock route)
- [ ] mobile-responsive.spec.ts PASS (375px viewport)
- [ ] admin-guard.spec.ts PASS (mock route, 401 → token → 200)
- [ ] landing-mode-b.spec.ts + opt-in.spec.ts: test.skip 해제 + 실 backend 가동 시 PASS

## Implementation pointer

- chromium 설치: `pnpm exec playwright install chromium` (디스크 ~150MB)
- backend 가동: `cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`
- VITE_API_BASE: frontend dev/preview 가동 시 환경변수로 backend URL 연결
- mode B/opt-in: SSE 의 9 stage emission 흐름 검증 — backend test 의 통합 흐름과 1:1 매칭
- 실패 시 dashboard / trace 첨부: `playwright-report/` 자동 생성

## Block reason — staging

D-83 결정. controller-direct chain 자율 범위 밖. 시연 D-3 (2026-05-19) 매뉴얼 실행.

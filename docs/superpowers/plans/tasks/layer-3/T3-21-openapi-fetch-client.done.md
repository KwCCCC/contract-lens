---
name: T3-21-openapi-fetch-client
layer: 3
spec_refs: [spec-12 D-4]
depends_on: [T3-20-pnpm-gen]
status: todo
---

# T3-21 — openapi-fetch client + ProblemDetails middleware

**Goal:** `frontend/src/lib/api-client.ts` 에 openapi-fetch 기반 typed client + middleware. 응답이 4xx/5xx 면 `application/problem+json` 파싱 → `ProblemDetailsError` throw. server `title` 우선, 부재 시 FALLBACK 9종 (STAGE_LABELS 와 동일 single source 가능, 또는 별도 한국어 에러 메시지 표).

## Files

- Create: `frontend/src/lib/api-client.ts`
- Create: `frontend/src/lib/problem-details.ts`
- Create: `frontend/src/lib/error-fallback.ts` (FALLBACK 9종 한국어)
- Create: `frontend/tests/lib/api-client.test.ts`

## Acceptance test

```typescript
// frontend/tests/lib/api-client.test.ts
import { describe, it, expect, vi } from "vitest";
import { client, ProblemDetailsError } from "../../src/lib/api-client";

describe("api-client", () => {
  it("throws ProblemDetailsError on 4xx with problem+json", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ title: "보류", status: 425, code: "job_running", detail: "still running" }),
      { status: 425, headers: { "content-type": "application/problem+json" } }
    ));
    await expect(client.GET("/api/v1/jobs/{job_id}/result", { params: { path: { job_id: "x" } } }))
      .rejects.toBeInstanceOf(ProblemDetailsError);
  });

  it("uses server title when present", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ title: "서버에서 온 메시지", status: 503, code: "upstage_quota" }),
      { status: 503, headers: { "content-type": "application/problem+json" } }
    ));
    try {
      await client.GET("/api/v1/admin/stats");
    } catch (e) {
      expect((e as ProblemDetailsError).message).toBe("서버에서 온 메시지");
    }
  });

  it("falls back to korean dict when title missing", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ status: 503, code: "upstage_quota" }),
      { status: 503, headers: { "content-type": "application/problem+json" } }
    ));
    try {
      await client.GET("/api/v1/admin/stats");
    } catch (e) {
      expect((e as ProblemDetailsError).message).toMatch(/Upstage|할당|쿼터/);
    }
  });

  it("plain 200 returns typed data", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ running_jobs: 1, total_cost_usd: 0.5, cost_per_analysis_usd: 0.1 }),
      { status: 200, headers: { "content-type": "application/json" } }
    ));
    const { data } = await client.GET("/api/v1/admin/stats");
    expect(data?.running_jobs).toBe(1);
  });
});
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: ProblemDetailsError 가 endpoint 호출부에서 catch 가능
- [ ] G-3: `pnpm typecheck` 통과 — paths typedef (T3-20 산출) 가 client 의 generic 으로 흐름
- [ ] G-4: spec-12 D-4 의 (server title 우선 + FALLBACK 9종) 정책 1:1

## Implementation pointer

- `openapi-fetch` 의 `createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE_URL })`
- middleware: `onResponse` 에서 `res.status >= 400 && res.headers.get('content-type')?.includes('problem+json')` → body 파싱 → throw `ProblemDetailsError(server.title ?? FALLBACK[code] ?? "알 수 없는 오류", { code, status, detail })`
- FALLBACK 9종 (예시):
  - `upstage_quota` → "Upstage 일일 할당 초과"
  - `upstage_schema_mismatch` → "Upstage 응답 구조가 변경되었습니다"
  - `upstage_network` → "Upstage 네트워크 오류"
  - `analysis_no_clauses` → "조항을 추출하지 못했습니다"
  - `job_cancelled` → "분석이 취소되었습니다"
  - `job_failed` → "분석에 실패했습니다"
  - `opt_in_expired` → "리포트 영속 기한이 만료되었습니다"
  - `admin_unauthorized` → "관리자 인증 실패"
  - `internal_error` → "내부 오류"
- `ProblemDetailsError extends Error` + 필드 `code`, `status`, `detail?`

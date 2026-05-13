import { describe, it, expect, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { ProblemError } from "@/api/problem";
import { errorMessage } from "@/i18n/errors";

function problemResponse(
  body: Record<string, unknown>,
  status: number,
  contentType = "application/problem+json",
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": contentType },
  });
}

describe("api client (D-54 spec-12 §6.1-6.4)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("throws ProblemError on 4xx problem+json response", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(
      problemResponse(
        {
          type: "about:blank",
          title: "보류",
          status: 425,
          code: "too_early",
          detail: "still running",
        },
        425,
      ),
    );
    await expect(
      api.GET("/api/v1/jobs/{job_id}/result", {
        params: { path: { job_id: "x" } },
      }),
    ).rejects.toBeInstanceOf(ProblemError);
  });

  it("preserves server title via errorMessage helper", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(
      problemResponse(
        {
          type: "about:blank",
          title: "서버에서 온 메시지",
          status: 503,
          code: "internal_error",
        },
        503,
      ),
    );
    let caught: ProblemError | undefined;
    try {
      await api.GET("/api/v1/admin/stats");
    } catch (e) {
      caught = e as ProblemError;
    }
    expect(caught).toBeInstanceOf(ProblemError);
    expect(errorMessage(caught!)).toBe("서버에서 온 메시지");
  });

  it("falls back to korean dictionary when title missing", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(
      problemResponse(
        {
          type: "about:blank",
          title: "",
          status: 410,
          code: "gone",
        },
        410,
      ),
    );
    let caught: ProblemError | undefined;
    try {
      await api.GET("/api/v1/admin/stats");
    } catch (e) {
      caught = e as ProblemError;
    }
    expect(caught).toBeInstanceOf(ProblemError);
    expect(errorMessage(caught!)).toBe("분석 결과가 만료되었습니다.");
  });

  it("returns typed data on 200", async () => {
    globalThis.fetch = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          running_jobs: 1,
          total_cost_usd: 0.5,
          cost_per_analysis_usd: 0.1,
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      ),
    );
    const { data } = await api.GET("/api/v1/admin/stats");
    expect(data?.running_jobs).toBe(1);
  });
});

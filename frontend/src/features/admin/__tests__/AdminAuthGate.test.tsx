import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { ProblemError } from "@/api/problem";

import { AdminAuthGate } from "../AdminAuthGate";
import { adminFetch, clearAdminToken } from "../adminFetch";

const STORAGE_KEY = "admin_token";

describe("AdminAuthGate", () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  test("토큰 없으면 입력 폼 표시 (children 미렌더)", () => {
    render(
      <AdminAuthGate>
        <div data-testid="protected">protected</div>
      </AdminAuthGate>,
    );
    expect(screen.getByTestId("admin-auth-gate")).toBeInTheDocument();
    expect(screen.queryByTestId("protected")).toBeNull();
  });

  test("토큰 입력 → 자식 렌더 + sessionStorage 저장", () => {
    render(
      <AdminAuthGate>
        <div data-testid="protected">protected</div>
      </AdminAuthGate>,
    );
    fireEvent.change(screen.getByTestId("admin-token-input"), {
      target: { value: "abc" },
    });
    fireEvent.click(screen.getByTestId("admin-token-submit"));
    expect(sessionStorage.getItem(STORAGE_KEY)).toBe("abc");
    expect(screen.getByTestId("protected")).toBeInTheDocument();
  });

  test("'admin-auth-reset' 이벤트 dispatch 시 게이트 reset", () => {
    sessionStorage.setItem(STORAGE_KEY, "tk");
    render(
      <AdminAuthGate>
        <div data-testid="protected">protected</div>
      </AdminAuthGate>,
    );
    expect(screen.getByTestId("protected")).toBeInTheDocument();
    act(() => {
      clearAdminToken();
    });
    expect(screen.getByTestId("admin-auth-gate")).toBeInTheDocument();
    expect(screen.queryByTestId("protected")).toBeNull();
  });
});

describe("adminFetch", () => {
  let fetchSpy: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    sessionStorage.clear();
    fetchSpy = vi.fn();
    globalThis.fetch = fetchSpy as unknown as typeof globalThis.fetch;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("X-Admin-Token 헤더 부착", async () => {
    sessionStorage.setItem(STORAGE_KEY, "tk");
    fetchSpy.mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ ok: true }),
    });
    await adminFetch("/api/v1/admin/health-snapshot");
    const callArgs = fetchSpy.mock.calls[0]!;
    const init = callArgs[1] as RequestInit;
    const headers = init.headers as Headers;
    expect(headers.get("X-Admin-Token")).toBe("tk");
  });

  test("401 → sessionStorage 제거 + ProblemError throw", async () => {
    sessionStorage.setItem(STORAGE_KEY, "bad");
    fetchSpy.mockResolvedValue({
      ok: false,
      status: 401,
      headers: new Headers(),
      json: async () => ({}),
    });
    await expect(adminFetch("/api/v1/admin/health-snapshot")).rejects.toBeInstanceOf(
      ProblemError,
    );
    expect(sessionStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  test("200 + JSON → parsed body 반환", async () => {
    sessionStorage.setItem(STORAGE_KEY, "tk");
    fetchSpy.mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ running_jobs: 3 }),
    });
    const data = await adminFetch<{ running_jobs: number }>(
      "/api/v1/admin/health-snapshot",
    );
    expect(data.running_jobs).toBe(3);
  });
});

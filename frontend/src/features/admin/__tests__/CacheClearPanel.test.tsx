import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { CacheClearPanel } from "../CacheClearPanel";

const STORAGE_KEY = "admin_token";

describe("CacheClearPanel", () => {
  let fetchSpy: ReturnType<typeof vi.fn>;
  let confirmSpy: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    sessionStorage.setItem(STORAGE_KEY, "tk");
    fetchSpy = vi.fn();
    globalThis.fetch = fetchSpy as unknown as typeof globalThis.fetch;
    confirmSpy = vi.fn();
    window.confirm = confirmSpy as unknown as typeof window.confirm;
  });

  afterEach(() => {
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  test("버튼 렌더 + 설명 문구 노출", () => {
    render(<CacheClearPanel />);
    expect(screen.getByTestId("cache-clear-button")).toBeInTheDocument();
    expect(screen.getByTestId("cache-clear-panel").textContent).toMatch(
      /응답 캐시/,
    );
  });

  test("confirm 거절 → fetch 호출 안 함", () => {
    confirmSpy.mockReturnValue(false);
    render(<CacheClearPanel />);
    fireEvent.click(screen.getByTestId("cache-clear-button"));
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("confirm 수락 → POST /admin/cache/clear + 성공 메시지", async () => {
    confirmSpy.mockReturnValue(true);
    fetchSpy.mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ deleted: 7 }),
    });

    render(<CacheClearPanel />);
    fireEvent.click(screen.getByTestId("cache-clear-button"));

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(1);
    });
    const call = fetchSpy.mock.calls[0] as [unknown, RequestInit];
    expect(String(call[0])).toMatch(/\/admin\/cache\/clear$/);
    expect(call[1].method).toBe("POST");

    await waitFor(() => {
      expect(screen.getByTestId("cache-clear-result").textContent).toMatch(
        /7/,
      );
    });
  });

  test("실패 → 에러 메시지", async () => {
    confirmSpy.mockReturnValue(true);
    fetchSpy.mockResolvedValue({
      ok: false,
      status: 500,
      statusText: "Internal Server Error",
      headers: new Headers(),
      json: async () => ({}),
    });

    render(<CacheClearPanel />);
    fireEvent.click(screen.getByTestId("cache-clear-button"));

    await waitFor(() => {
      expect(screen.getByTestId("cache-clear-error")).toBeInTheDocument();
    });
  });
});

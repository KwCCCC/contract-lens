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

  test("버튼 렌더 + 설명 문구 노출", async () => {
    fetchSpy.mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ items: [], total: 0 }),
    });
    render(<CacheClearPanel />);
    expect(screen.getByTestId("cache-clear-button")).toBeInTheDocument();
    expect(screen.getByTestId("cache-clear-panel").textContent).toMatch(
      /응답 캐시/,
    );
    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalled();
    });
  });

  test("confirm 거절 → POST 호출 안 함 (전체 초기화)", async () => {
    fetchSpy.mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ items: [], total: 0 }),
    });
    confirmSpy.mockReturnValue(false);
    render(<CacheClearPanel />);
    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(1);
    });
    fireEvent.click(screen.getByTestId("cache-clear-button"));
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("confirm 수락 → POST /admin/cache/clear + 성공 메시지", async () => {
    confirmSpy.mockReturnValue(true);
    fetchSpy
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ items: [], total: 0 }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ deleted: 7 }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ items: [], total: 0 }),
      });

    render(<CacheClearPanel />);
    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByTestId("cache-clear-button"));
    await waitFor(() => {
      expect(
        fetchSpy.mock.calls.some(
          (c) =>
            String(c[0]).match(/\/admin\/cache\/clear$/) &&
            (c[1] as RequestInit).method === "POST",
        ),
      ).toBe(true);
    });

    await waitFor(() => {
      expect(screen.getByTestId("cache-clear-result").textContent).toMatch(/7/);
    });
  });

  test("실패 → 에러 메시지", async () => {
    confirmSpy.mockReturnValue(true);
    fetchSpy
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ items: [], total: 0 }),
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 500,
        statusText: "Internal Server Error",
        headers: new Headers(),
        json: async () => ({}),
      });

    render(<CacheClearPanel />);
    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByTestId("cache-clear-button"));

    await waitFor(() => {
      expect(screen.getByTestId("cache-clear-error")).toBeInTheDocument();
    });
  });

  test("마운트 시 GET /admin/cache/entries 호출 + 행 렌더", async () => {
    fetchSpy.mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({
        items: [
          {
            sha256: "a3f9b1c4d2e8" + "0".repeat(52),
            report_id: "rpt-1",
            hit_count: 3,
            created_at: "2026-05-15T05:32:00Z",
          },
          {
            sha256: "7e21fa09b8c4" + "0".repeat(52),
            report_id: "rpt-2",
            hit_count: 12,
            created_at: "2026-05-14T02:08:00Z",
          },
        ],
        total: 2,
      }),
    });

    render(<CacheClearPanel />);

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(1);
    });
    const call = fetchSpy.mock.calls[0] as [unknown, RequestInit];
    expect(String(call[0])).toMatch(/\/admin\/cache\/entries$/);

    await waitFor(() => {
      expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(2);
    });

    const rows = screen.getAllByTestId("cache-entry-row");
    const firstRow = rows[0]!;
    expect(firstRow.textContent).toMatch(/a3f9b1c4d2e8/);
    expect(firstRow.textContent).toMatch(/3/);
    const link = firstRow.querySelector(
      "a[data-testid='cache-entry-report-link']",
    );
    expect(link).not.toBeNull();
    expect(link?.getAttribute("href")).toBe("/report/rpt-1");
    expect(link?.getAttribute("target")).toBe("_blank");
  });

  test("목록 비어있으면 안내 문구 표시", async () => {
    fetchSpy.mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ items: [], total: 0 }),
    });
    render(<CacheClearPanel />);
    await waitFor(() => {
      expect(screen.getByTestId("cache-entries-empty")).toBeInTheDocument();
    });
  });

  test("행 삭제 버튼: confirm → DELETE 호출 → 행 사라짐", async () => {
    confirmSpy.mockReturnValue(true);
    fetchSpy
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({
          items: [
            {
              sha256: "a".repeat(64),
              report_id: "r1",
              hit_count: 1,
              created_at: "2026-05-15T05:00:00Z",
            },
            {
              sha256: "b".repeat(64),
              report_id: "r2",
              hit_count: 2,
              created_at: "2026-05-14T05:00:00Z",
            },
          ],
          total: 2,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ deleted: true }),
      });

    render(<CacheClearPanel />);
    await waitFor(() => {
      expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(2);
    });

    const deleteButtons = screen.getAllByTestId("cache-entry-delete");
    fireEvent.click(deleteButtons[0]!);

    await waitFor(() => {
      const calls = fetchSpy.mock.calls;
      const deleteCall = calls.find(
        (c) =>
          String(c[0]).match(
            new RegExp(`/admin/cache/entries/${"a".repeat(64)}$`),
          ) && (c[1] as RequestInit).method === "DELETE",
      );
      expect(deleteCall).toBeDefined();
    });

    await waitFor(() => {
      expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(1);
    });
  });

  test("행 삭제 confirm 취소 → DELETE 호출 안 함", async () => {
    confirmSpy.mockReturnValue(false);
    fetchSpy.mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({
        items: [
          {
            sha256: "a".repeat(64),
            report_id: "r1",
            hit_count: 1,
            created_at: "2026-05-15T05:00:00Z",
          },
        ],
        total: 1,
      }),
    });
    render(<CacheClearPanel />);
    await waitFor(() => {
      expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(1);
    });

    const deleteBtn = screen.getByTestId("cache-entry-delete");
    fireEvent.click(deleteBtn);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("total > items.length 일 때 추가 안내 표시", async () => {
    fetchSpy.mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({
        items: [
          {
            sha256: "a".repeat(64),
            report_id: "r",
            hit_count: 0,
            created_at: "2026-05-15T05:00:00Z",
          },
        ],
        total: 247,
      }),
    });
    render(<CacheClearPanel />);
    await waitFor(() => {
      expect(screen.getByTestId("cache-entries-overflow").textContent).toMatch(
        /247/,
      );
    });
  });
});

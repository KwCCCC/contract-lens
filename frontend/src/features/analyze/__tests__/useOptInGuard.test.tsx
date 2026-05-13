import { renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { useOptInGuard } from "../useOptInGuard";

beforeEach(() => {
  vi.stubEnv("VITE_API_BASE", "http://test");
  if (typeof navigator.sendBeacon !== "function") {
    Object.defineProperty(navigator, "sendBeacon", {
      configurable: true,
      writable: true,
      value: () => true,
    });
  }
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("useOptInGuard", () => {
  test("shouldGuard=true → beforeunload sets returnValue", () => {
    renderHook(() => useOptInGuard({ shouldGuard: true, jobId: "j-1" }));
    const evt = new Event("beforeunload") as BeforeUnloadEvent;
    Object.defineProperty(evt, "returnValue", { writable: true, value: undefined });
    window.dispatchEvent(evt);
    expect(evt.returnValue).toBe("");
  });

  test("shouldGuard=false → beforeunload does NOT set returnValue", () => {
    renderHook(() => useOptInGuard({ shouldGuard: false }));
    const evt = new Event("beforeunload") as BeforeUnloadEvent;
    Object.defineProperty(evt, "returnValue", { writable: true, value: undefined });
    window.dispatchEvent(evt);
    expect(evt.returnValue).toBeUndefined();
  });

  test("pagehide with jobId → navigator.sendBeacon called with opt-in URL", () => {
    const spy = vi.spyOn(navigator, "sendBeacon").mockReturnValue(true);
    renderHook(() => useOptInGuard({ shouldGuard: true, jobId: "job-9" }));
    window.dispatchEvent(new Event("pagehide"));
    expect(spy).toHaveBeenCalledTimes(1);
    const [url, body] = spy.mock.calls[0]!;
    expect(url).toBe("http://test/api/v1/jobs/job-9/opt-in");
    expect(body).toBeInstanceOf(Blob);
  });

  test("pagehide without jobId → sendBeacon NOT called", () => {
    const spy = vi.spyOn(navigator, "sendBeacon").mockReturnValue(true);
    renderHook(() => useOptInGuard({ shouldGuard: true }));
    window.dispatchEvent(new Event("pagehide"));
    expect(spy).not.toHaveBeenCalled();
  });

  test("unmount removes listeners (no leak)", () => {
    const spy = vi.spyOn(navigator, "sendBeacon").mockReturnValue(true);
    const { unmount } = renderHook(() => useOptInGuard({ shouldGuard: true, jobId: "j" }));
    unmount();
    window.dispatchEvent(new Event("pagehide"));
    expect(spy).not.toHaveBeenCalled();
  });
});

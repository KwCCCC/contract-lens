import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useReveal } from "@/lib/useReveal";

type IOCallback = (entries: IntersectionObserverEntry[]) => void;

interface FakeObserver {
  observe: ReturnType<typeof vi.fn>;
  unobserve: ReturnType<typeof vi.fn>;
  disconnect: ReturnType<typeof vi.fn>;
  takeRecords: ReturnType<typeof vi.fn>;
  callback: IOCallback;
  options: IntersectionObserverInit | undefined;
  root: Element | null;
  rootMargin: string;
  thresholds: number[];
}

class MockIntersectionObserver implements FakeObserver {
  static last: MockIntersectionObserver | null = null;

  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
  takeRecords = vi.fn(() => [] as IntersectionObserverEntry[]);
  callback: IOCallback;
  options: IntersectionObserverInit | undefined;
  root: Element | null = null;
  rootMargin: string;
  thresholds: number[];

  constructor(cb: IOCallback, options?: IntersectionObserverInit) {
    this.callback = cb;
    this.options = options;
    this.rootMargin = options?.rootMargin ?? "";
    const t = options?.threshold;
    this.thresholds = Array.isArray(t) ? t : t !== undefined ? [t] : [0];
    MockIntersectionObserver.last = this;
  }
}

const lastObserver = () => MockIntersectionObserver.last;

function installIntersectionObserverMock() {
  MockIntersectionObserver.last = null;
  (globalThis as unknown as { IntersectionObserver: unknown }).IntersectionObserver =
    MockIntersectionObserver;
}

function uninstallIntersectionObserver() {
  delete (globalThis as unknown as { IntersectionObserver?: unknown }).IntersectionObserver;
}

function setMatchMedia(matches: boolean) {
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  }));
}

function fireIntersect(ratio: number) {
  const obs = lastObserver();
  if (!obs) throw new Error("no observer");
  const entry = {
    isIntersecting: ratio > 0,
    intersectionRatio: ratio,
    target: document.createElement("div"),
    boundingClientRect: {} as DOMRectReadOnly,
    intersectionRect: {} as DOMRectReadOnly,
    rootBounds: null,
    time: 0,
  } as IntersectionObserverEntry;
  obs.callback([entry]);
}

describe("useReveal", () => {
  beforeEach(() => {
    setMatchMedia(false);
    installIntersectionObserverMock();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns reveal className with delay style + data-reveal", () => {
    const { result } = renderHook(() => useReveal({ delay: 120, variant: "scale" }));
    expect(result.current.className).toBe("reveal");
    expect(result.current.style).toEqual({ "--reveal-delay": "120ms" });
    expect(result.current["data-reveal"]).toBe("scale");
  });

  it("creates an IntersectionObserver with threshold [0.15, 0.5]", () => {
    renderHook(() => useReveal());
    expect(lastObserver()).not.toBeNull();
    expect(lastObserver()?.thresholds).toEqual([0.15, 0.5]);
    expect(lastObserver()?.rootMargin).toBe("0px 0px -50px 0px");
  });

  it("sets is-visible (no is-instant) when ratio < 0.5", () => {
    const { result } = renderHook(() => useReveal());
    act(() => fireIntersect(0.2));
    expect(result.current.className).toBe("reveal is-visible");
    expect(lastObserver()?.disconnect).toHaveBeenCalled();
  });

  it("sets is-visible + is-instant when ratio >= 0.5 (fast scroll)", () => {
    const { result } = renderHook(() => useReveal());
    act(() => fireIntersect(0.7));
    expect(result.current.className).toBe("reveal is-visible is-instant");
    expect(lastObserver()?.disconnect).toHaveBeenCalled();
  });

  it("ignores non-intersecting entries", () => {
    const { result } = renderHook(() => useReveal());
    act(() => fireIntersect(0));
    expect(result.current.className).toBe("reveal");
  });

  it("skips IntersectionObserver and sets visible immediately when reduced-motion is on", () => {
    setMatchMedia(true);
    const { result } = renderHook(() => useReveal());
    expect(lastObserver()).toBeNull();
    expect(result.current.className).toBe("reveal is-visible");
  });

  it("sets visible immediately when IntersectionObserver is unavailable", () => {
    uninstallIntersectionObserver();
    const { result } = renderHook(() => useReveal());
    expect(result.current.className).toBe("reveal is-visible");
  });

  it("disconnects on unmount", () => {
    const { unmount } = renderHook(() => useReveal());
    const obs = lastObserver();
    expect(obs).not.toBeNull();
    unmount();
    expect(obs?.disconnect).toHaveBeenCalled();
  });
});

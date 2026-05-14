import "@testing-library/jest-dom/vitest";

if (typeof Element.prototype.scrollIntoView === "undefined") {
  Element.prototype.scrollIntoView = () => {};
}

if (typeof globalThis.EventSource === "undefined") {
  class EventSourceStub {
    onopen: ((ev: Event) => void) | null = null;
    onerror: ((ev: Event) => void) | null = null;
    onmessage: ((ev: MessageEvent) => void) | null = null;
    readyState = 0;
    url: string;
    constructor(url: string) {
      this.url = url;
    }
    addEventListener() {}
    removeEventListener() {}
    close() {}
    dispatchEvent() {
      return true;
    }
  }
  (globalThis as unknown as { EventSource: typeof EventSourceStub }).EventSource =
    EventSourceStub;
}

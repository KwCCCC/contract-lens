import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, test, vi } from "vitest";

import type { SampleMeta } from "@/api/queries";
import { CONFIG_FALLBACK } from "@/api/queries";

import { LandingPage } from "../LandingPage";

const navigateMock = vi.fn();
const useSamplesMock = vi.fn();
const useConfigMock = vi.fn();

vi.mock("react-router-dom", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock("@/api/queries", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/api/queries")>();
  return {
    ...actual,
    useConfig: () => useConfigMock(),
    useSamples: () => useSamplesMock(),
  };
});

vi.mock("@/api/client", () => ({
  api: { POST: vi.fn() },
}));

function wrap(ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return (
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

const sampleA: SampleMeta = {
  id: "s1",
  title: "표준 임대차계약서 (서울)",
  industry: "주거 임대",
  description: "표준조항 일치 샘플",
  risk_summary: "안내 1-2건",
  prebaked_report_id: "r1",
};

describe("LandingPage", () => {
  beforeEach(() => {
    navigateMock.mockReset();
    useSamplesMock.mockReset();
    useConfigMock.mockReset();
    useConfigMock.mockReturnValue(CONFIG_FALLBACK);
  });

  test("Upload-first — upload zone 이 samples-section 보다 앞", () => {
    useSamplesMock.mockReturnValue({ data: [sampleA], isLoading: false });
    render(wrap(<LandingPage />));
    const uploadZone = screen.getByTestId("upload-zone");
    const samples = screen.getByTestId("samples-section");
    expect(uploadZone.compareDocumentPosition(samples)).toBe(
      Node.DOCUMENT_POSITION_FOLLOWING,
    );
  });

  test("isLoading=true → Skeleton 3개", () => {
    useSamplesMock.mockReturnValue({ data: undefined, isLoading: true });
    render(wrap(<LandingPage />));
    expect(screen.getAllByTestId("sample-skeleton")).toHaveLength(3);
  });

  test("SampleCard 클릭 → navigate('/report/:prebaked_report_id')", () => {
    useSamplesMock.mockReturnValue({ data: [sampleA], isLoading: false });
    render(wrap(<LandingPage />));
    fireEvent.click(screen.getByTestId("sample-card-s1"));
    expect(navigateMock).toHaveBeenCalledWith("/report/r1");
  });

  test("SampleCard mockup 디자인 — badge '근로계약' + title + description + industry + 위험 pill 숫자", () => {
    useSamplesMock.mockReturnValue({ data: [sampleA], isLoading: false });
    render(wrap(<LandingPage />));
    const card = screen.getByTestId("sample-card-s1");
    // badge hardcode
    expect(card.textContent).toMatch(/근로계약/);
    // title from sampleA = "표준 임대차계약서 (서울)"
    expect(card.textContent).toMatch(/표준 임대차계약서/);
    // description
    expect(card.textContent).toMatch(/표준조항 일치 샘플/);
    // industry
    expect(card.textContent).toMatch(/주거 임대/);
    // 위험 label
    expect(card.textContent).toMatch(/위험/);
    // pill 숫자 = risk_summary "안내 1-2건" 의 첫 숫자 = 1
    expect(card.textContent).toMatch(/위험\s*1/);
  });
});

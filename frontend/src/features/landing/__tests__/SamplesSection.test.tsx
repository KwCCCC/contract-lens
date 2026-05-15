import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { api } from "@/api/client";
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
  api: { GET: vi.fn(), POST: vi.fn() },
}));

const apiGet = api.GET as unknown as ReturnType<typeof vi.fn>;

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
    apiGet.mockReset();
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

  test("SampleCard 클릭 → sse_recording 없으면 navigate('/report/:prebaked_report_id')", async () => {
    apiGet.mockResolvedValueOnce({
      data: {
        id: "s1",
        title: "표준 임대차계약서 (서울)",
        industry: "주거 임대",
        description: "표준조항 일치 샘플",
        risk_summary: "안내 1-2건",
        prebaked_report_id: "r1",
        sse_recording: null,
      },
    });
    apiGet.mockResolvedValueOnce({ data: { id: "r1" } });
    useSamplesMock.mockReturnValue({ data: [sampleA], isLoading: false });
    render(wrap(<LandingPage />));
    fireEvent.click(screen.getByTestId("sample-card-s1"));
    await waitFor(() => expect(navigateMock).toHaveBeenCalled());
    expect(navigateMock).toHaveBeenCalledWith("/report/r1");
  });

  test("SampleCard 새 디자인 — industry chip + title + description + risk tier chip + flagged 카운트", () => {
    useSamplesMock.mockReturnValue({ data: [sampleA], isLoading: false });
    render(wrap(<LandingPage />));
    const card = screen.getByTestId("sample-card-s1");
    expect(card.textContent).toMatch(/표준 임대차계약서/);
    expect(card.textContent).toMatch(/표준조항 일치 샘플/);
    expect(card.textContent).toMatch(/주거 임대/);
    // risk_summary "안내 1-2건" → low tier → "안전" chip
    const tierChip = screen.getByTestId("sample-risk-tier-s1");
    expect(tierChip.textContent).toMatch(/안전/);
    // flagged count = 첫 숫자 1
    expect(card.textContent).toMatch(/1\s*건/);
  });

  test("SampleCard risk tier 매핑 — '위반 의심 5건' → high, '주의 2건' → medium", () => {
    const high: SampleMeta = {
      ...sampleA,
      id: "s-high",
      risk_summary: "위반 의심 5건 · 33개 조항",
    };
    const med: SampleMeta = {
      ...sampleA,
      id: "s-med",
      risk_summary: "주의 2건 · 27개 조항",
    };
    useSamplesMock.mockReturnValue({ data: [high, med], isLoading: false });
    render(wrap(<LandingPage />));
    expect(screen.getByTestId("sample-risk-tier-s-high").textContent).toMatch(
      /위반 의심/,
    );
    expect(screen.getByTestId("sample-risk-tier-s-med").textContent).toMatch(
      /주의/,
    );
    // 총 조항 표시
    expect(screen.getByTestId("sample-card-s-high").textContent).toMatch(/33/);
  });
});

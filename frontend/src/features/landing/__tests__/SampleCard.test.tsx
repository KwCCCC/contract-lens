import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "@/api/client";
import type { SampleMeta } from "@/api/queries";

import { SampleCard } from "../SampleCard";

const navigateMock = vi.fn();

vi.mock("react-router-dom", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock("@/api/client", () => ({
  api: {
    GET: vi.fn(),
    POST: vi.fn(),
  },
}));

const apiGet = api.GET as unknown as ReturnType<typeof vi.fn>;

const baseSample: SampleMeta = {
  id: "s1",
  title: "표준 임대차계약서",
  industry: "주거 임대",
  description: "표준조항 일치 샘플",
  risk_summary: "안내 1-2건",
  prebaked_report_id: "r1",
};

function wrap(ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return (
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("SampleCard", () => {
  beforeEach(() => {
    navigateMock.mockReset();
    apiGet.mockReset();
  });

  it("prebaked_report_id 가 없으면 클릭해도 navigate 미호출", async () => {
    const sample: SampleMeta = { ...baseSample, prebaked_report_id: null };
    render(wrap(<SampleCard sample={sample} />));
    const card = screen.getByTestId("sample-card-s1");
    expect(card).toBeDisabled();
    fireEvent.click(card);
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it("sse_recording 이 있는 sample 은 /analyze 로 navigate 한다", async () => {
    apiGet.mockResolvedValueOnce({
      data: {
        id: "s1",
        title: "표준 임대차계약서",
        industry: "주거 임대",
        description: "표준조항 일치 샘플",
        risk_summary: "안내 1-2건",
        prebaked_report_id: "r1",
        sse_recording: {
          sample_id: "s1",
          recorded_at: "2024-01-01T00:00:00",
          events: [],
        },
      },
    });
    apiGet.mockResolvedValueOnce({ data: { id: "r1" } });

    render(wrap(<SampleCard sample={baseSample} />));
    fireEvent.click(screen.getByTestId("sample-card-s1"));

    await waitFor(() => expect(navigateMock).toHaveBeenCalled());
    expect(navigateMock).toHaveBeenCalledWith("/analyze/sample-s1", {
      state: {
        recordedReplay: true,
        sampleId: "s1",
        reportId: "r1",
        fileName: "표준 임대차계약서",
      },
    });
  });

  it("sse_recording 이 null 이면 /report 로 직행 (fallback)", async () => {
    apiGet.mockResolvedValueOnce({
      data: {
        id: "s1",
        title: "표준 임대차계약서",
        industry: "주거 임대",
        description: "표준조항 일치 샘플",
        risk_summary: "안내 1-2건",
        prebaked_report_id: "r1",
        sse_recording: null,
      },
    });
    apiGet.mockResolvedValueOnce({ data: { id: "r1" } });

    render(wrap(<SampleCard sample={baseSample} />));
    fireEvent.click(screen.getByTestId("sample-card-s1"));

    await waitFor(() => expect(navigateMock).toHaveBeenCalled());
    expect(navigateMock).toHaveBeenCalledWith("/report/r1");
  });
});

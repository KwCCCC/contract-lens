import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { LandingPage } from "../LandingPage";

vi.mock("@/api/queries", () => ({
  useConfig: () => ({
    max_upload_mb: 10,
    max_pages: 30,
    allowed_extensions: [".pdf"],
  }),
  useSamples: () => ({
    data: [
      {
        sample_id: "s1",
        filename: "sample-1.pdf",
        wedge: "labor",
        verdict_tag: "normal",
        title: "샘플 1",
        outcome_one_liner: "정상",
        red_count: 0,
        amber_count: 0,
        green_count: 3,
      },
    ],
    isLoading: false,
  }),
}));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("LandingPage 통합", () => {
  it("renders page wrapper testid (보존)", () => {
    renderPage();
    expect(screen.getByTestId("page-landing")).toBeInTheDocument();
  });

  it("renders hero-cta + upload-zone testid (보존)", () => {
    renderPage();
    expect(screen.getByTestId("hero-cta")).toBeInTheDocument();
    expect(screen.getByTestId("upload-zone")).toBeInTheDocument();
  });

  it("renders Hero h1 카피 보존", () => {
    renderPage();
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1).toHaveTextContent("내 계약서가");
    expect(h1).toHaveTextContent("표준과 어디서");
  });

  it("renders MissionSection (mission-section testid 노출)", () => {
    renderPage();
    expect(screen.getByTestId("mission-section")).toBeInTheDocument();
  });

  it("renders SamplesSection 보존", () => {
    renderPage();
    expect(screen.getByTestId("samples-section")).toBeInTheDocument();
  });

  it("renders Footnote 보존", () => {
    renderPage();
    expect(
      screen.getByText(/본 서비스는 비교 사실만 제공합니다/),
    ).toBeInTheDocument();
  });

  it("MissionSection 이 Hero 다음 + SamplesSection 직전에 위치", () => {
    renderPage();
    const h1 = screen.getByRole("heading", { level: 1 });
    const mission = screen.getByTestId("mission-section");
    const samples = screen.getByTestId("samples-section");
    expect(
      h1.compareDocumentPosition(mission) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      mission.compareDocumentPosition(samples) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });
});

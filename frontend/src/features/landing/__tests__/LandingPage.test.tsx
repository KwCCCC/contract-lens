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
        id: "s1",
        title: "샘플 1",
        industry: "서비스업",
        description: "표준 샘플",
        risk_summary: "안내 1건",
        prebaked_report_id: "r1",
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

  it("Hero child elements (h1 / lede / cta row) 모두 .reveal class", () => {
    renderPage();
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1.className).toContain("reveal");

    const lede = screen.getByText(/계약서 PDF 한 장을 올리면/);
    expect(lede.className).toContain("reveal");

    // CTA row = hero-cta button 의 가장 가까운 div wrapper
    const cta = screen.getByTestId("hero-cta").parentElement;
    expect(cta?.className).toContain("reveal");
  });

  it("Numbers strip 4 item 모두 .reveal class", () => {
    renderPage();
    const values = ["105", "300", "6", "5"];
    for (const v of values) {
      const valueDiv = screen.getByText(
        (_, el) =>
          el?.tagName === "DIV" &&
          (el.firstChild?.textContent ?? "").trim() === v,
      );
      const revealEl = valueDiv.closest("[data-reveal]");
      expect(revealEl?.className ?? "").toContain("reveal");
    }
  });

  it("Footer 3-line — brand / Upstage 위탁고지 / §109 disclaimer (보존)", () => {
    renderPage();
    // line 1: brand
    expect(screen.getByText(/계약돋보기/)).toBeInTheDocument();
    expect(screen.getByText(/연고전 AI 해커톤 Business Track/)).toBeInTheDocument();
    // line 2: Upstage 위탁고지
    expect(screen.getByText(/Upstage AI · 자동 폐기/)).toBeInTheDocument();
    // line 3: §109 disclaimer (보존)
    expect(screen.getByText(/본 서비스는 비교 사실만 제공합니다/)).toBeInTheDocument();
  });

  it("Footer 3 line 모두 .reveal class", () => {
    renderPage();
    const lines = [
      screen.getByText(/계약돋보기/).closest("[data-reveal]"),
      screen.getByText(/Upstage AI/).closest("[data-reveal]"),
      screen.getByText(/본 서비스는 비교 사실/).closest("[data-reveal]"),
    ];
    for (const l of lines) {
      expect(l).not.toBeNull();
      expect(l?.className).toContain("reveal");
    }
  });
});

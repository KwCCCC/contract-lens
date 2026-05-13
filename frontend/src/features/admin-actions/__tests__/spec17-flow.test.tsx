import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, useNavigate } from "react-router-dom";
import { describe, expect, test, vi } from "vitest";

import type { components } from "@/api/openapi";
import { AdminCTAPanel } from "../AdminCTAPanel";
import { PaymentModal } from "../PaymentModal";
import { usePaymentModal } from "../usePaymentModal";

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return { ...actual, useNavigate: vi.fn() };
});

type ReportResponse = components["schemas"]["ReportResponse"];

function Demo({ report }: { report: ReportResponse }) {
  const { open, openPaymentModal, closePaymentModal } = usePaymentModal();
  return (
    <>
      <AdminCTAPanel report={report} onOpenPayment={openPaymentModal} />
      <PaymentModal open={open} onClose={closePaymentModal} />
    </>
  );
}

const wageReport: ReportResponse = {
  id: "r1",
  created_at: "2026-05-14T00:00:00Z",
  risk_summary: {
    level: "high",
    total_clauses: 1,
    red_count: 1,
    amber_count: 0,
    green_count: 0,
    score: 16,
  },
  clauses: [
    {
      id: "c1",
      clause_order: 1,
      page: 1,
      dimension_keys: ["wage_weekly_rest"],
      severity: "red",
      summary: "",
      source_text: "",
      paragraphs: [],
      commentary_text: "",
      comparisons: {
        precedent: { relevant: false },
        standard: { relevant: false },
        stat: { relevant: false },
      },
      metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    },
  ],
};

describe("AdminCTAPanel → PaymentModal → POST orders → /package 통합 흐름", () => {
  test("CTA 클릭 → PaymentModal 열림 → confirm 클릭 → /package?token=... navigate", async () => {
    const navigate = vi.fn();
    (useNavigate as unknown as ReturnType<typeof vi.fn>).mockReturnValue(navigate);
    vi.spyOn(global, "fetch").mockResolvedValueOnce({
      ok: true,
      json: async () => ({ package_token: "demo123", expires_in_seconds: 86400 }),
    } as Response);

    render(
      <MemoryRouter>
        <Demo report={wageReport} />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /패키지 받기/ }));
    expect(screen.getByTestId("payment-modal")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /패키지 받기.*9,900/ }));
    await waitFor(() => expect(navigate).toHaveBeenCalledWith("/package?token=demo123"));
  });

  test("fetch 실패 시 navigate 미호출 + 에러 메시지 표시", async () => {
    const navigate = vi.fn();
    (useNavigate as unknown as ReturnType<typeof vi.fn>).mockReturnValue(navigate);
    vi.spyOn(global, "fetch").mockResolvedValueOnce({
      ok: false,
      json: async () => ({}),
    } as Response);

    render(
      <MemoryRouter>
        <Demo report={wageReport} />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /패키지 받기/ }));
    fireEvent.click(screen.getByRole("button", { name: /패키지 받기.*9,900/ }));
    await waitFor(() => expect(screen.getByText(/결제 처리 중 오류/)).toBeInTheDocument());
    expect(navigate).not.toHaveBeenCalled();
  });
});

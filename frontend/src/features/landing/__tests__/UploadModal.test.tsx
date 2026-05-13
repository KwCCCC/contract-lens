import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { api } from "@/api/client";
import { ProblemError } from "@/api/problem";
import { CONFIG_FALLBACK } from "@/api/queries";

import { UploadModal } from "../UploadModal";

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
    POST: vi.fn(),
  },
}));

function wrap(ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return (
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

const apiPost = api.POST as unknown as ReturnType<typeof vi.fn>;

describe("UploadModal", () => {
  beforeEach(() => {
    navigateMock.mockReset();
    apiPost.mockReset();
  });

  test("30MB 초과 파일 → 클라이언트 검증 메시지 ('30MB' 포함)", async () => {
    render(wrap(<UploadModal open onClose={() => {}} config={CONFIG_FALLBACK} />));
    const big = new File([""], "x.pdf", { type: "application/pdf" });
    Object.defineProperty(big, "size", {
      configurable: true,
      get: () => 31 * 1024 * 1024,
    });
    fireEvent.change(screen.getByTestId("file-input"), { target: { files: [big] } });
    const errorBanner = await screen.findByTestId("upload-error");
    expect(errorBanner.textContent).toMatch(/30MB/);
    expect(apiPost).not.toHaveBeenCalled();
  });

  test("허용 확장자 외 (.txt) → '지원하지 않는 확장자' 메시지", () => {
    render(wrap(<UploadModal open onClose={() => {}} config={CONFIG_FALLBACK} />));
    const f = new File([""], "x.txt", { type: "text/plain" });
    fireEvent.change(screen.getByTestId("file-input"), { target: { files: [f] } });
    expect(screen.getByText(/지원하지 않는 확장자/)).toBeInTheDocument();
    expect(apiPost).not.toHaveBeenCalled();
  });

  test("double-submit 시 api.POST 1회만 호출", async () => {
    apiPost.mockImplementation(
      () => new Promise(() => {}),
    );
    render(wrap(<UploadModal open onClose={() => {}} config={CONFIG_FALLBACK} />));
    const valid = new File([new Uint8Array(1024)], "ok.pdf", {
      type: "application/pdf",
    });
    fireEvent.change(screen.getByTestId("file-input"), { target: { files: [valid] } });
    fireEvent.click(screen.getByTestId("consent-checkbox"));
    const submit = screen.getByRole("button", { name: /분석 시작/ });
    fireEvent.click(submit);
    fireEvent.click(submit);
    await waitFor(() => expect(apiPost).toHaveBeenCalledTimes(1));
  });

  test("ProblemError reject → errorMessage 의 title 표시", async () => {
    apiPost.mockRejectedValue(
      new ProblemError({
        type: "about:blank",
        title: "비밀번호 보호된 PDF",
        status: 422,
        code: "pdf_password_protected",
      }),
    );
    render(wrap(<UploadModal open onClose={() => {}} config={CONFIG_FALLBACK} />));
    const valid = new File([new Uint8Array(1024)], "ok.pdf", {
      type: "application/pdf",
    });
    fireEvent.change(screen.getByTestId("file-input"), { target: { files: [valid] } });
    fireEvent.click(screen.getByTestId("consent-checkbox"));
    fireEvent.click(screen.getByRole("button", { name: /분석 시작/ }));
    expect(await screen.findByText("비밀번호 보호된 PDF")).toBeInTheDocument();
  });
});

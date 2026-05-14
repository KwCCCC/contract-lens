import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, useNavigate } from "react-router-dom";
import { expect, test, vi } from "vitest";

import { PaymentModal } from "../PaymentModal";
import { usePaymentModal } from "../usePaymentModal";

import { renderHook, act } from "@testing-library/react";

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return { ...actual, useNavigate: vi.fn() };
});

test("modal returns null when closed", () => {
  const { container } = render(
    <MemoryRouter>
      <PaymentModal open={false} onClose={() => {}} />
    </MemoryRouter>,
  );
  expect(container).toBeEmptyDOMElement();
});

test("modal renders 9,900원 + 패키지 받기 button when open", () => {
  render(
    <MemoryRouter>
      <PaymentModal open={true} onClose={() => {}} />
    </MemoryRouter>,
  );
  expect(screen.getByText(/행정 진정 패키지/)).toBeInTheDocument();
  expect(screen.getAllByText(/9,900/).length).toBeGreaterThanOrEqual(1);
  expect(screen.getByRole("button", { name: /패키지 받기.*9,900/ })).toBeInTheDocument();
});

test("confirm posts order and navigates with token", async () => {
  const navigate = vi.fn();
  (useNavigate as unknown as ReturnType<typeof vi.fn>).mockReturnValue(navigate);
  vi.spyOn(global, "fetch").mockResolvedValueOnce({
    ok: true,
    json: async () => ({ package_token: "abc123", expires_in_seconds: 86400 }),
  } as Response);

  render(
    <MemoryRouter>
      <PaymentModal open={true} onClose={() => {}} />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByRole("button", { name: /패키지 받기.*9,900/ }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/package?token=abc123"));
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
      <PaymentModal open={true} onClose={() => {}} />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByRole("button", { name: /패키지 받기.*9,900/ }));
  await waitFor(() =>
    expect(screen.getByText(/결제 처리 중 오류/)).toBeInTheDocument(),
  );
  expect(navigate).not.toHaveBeenCalled();
});

test("nothing-button closes modal", () => {
  const onClose = vi.fn();
  render(
    <MemoryRouter>
      <PaymentModal open={true} onClose={onClose} />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByRole("button", { name: /나중에/ }));
  expect(onClose).toHaveBeenCalled();
});

test("usePaymentModal toggles open state", () => {
  const { result } = renderHook(() => usePaymentModal());
  expect(result.current.open).toBe(false);
  act(() => result.current.openPaymentModal());
  expect(result.current.open).toBe(true);
  act(() => result.current.closePaymentModal());
  expect(result.current.open).toBe(false);
});

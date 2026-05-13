import { render, screen, fireEvent } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { ChatbotPanel } from "../ChatbotPanel";

test("send message displays user + bot response", async () => {
  vi.spyOn(global, "fetch").mockResolvedValueOnce({
    ok: true,
    json: async () => ({
      content: "일반적으로 ... [출처: 근로기준법 §36]",
      used: 1,
      limit: 50,
    }),
  } as Response);
  render(<ChatbotPanel packageToken="abc" />);
  fireEvent.change(screen.getByPlaceholderText(/질문을 입력/), {
    target: { value: "근로기준법 §36" },
  });
  fireEvent.click(screen.getByRole("button", { name: /보내기/ }));
  expect(await screen.findByText(/일반적으로/)).toBeInTheDocument();
  expect(screen.getByTestId("chatbot-counter").textContent).toMatch(/1\s*\/\s*50/);
  expect(screen.getAllByText(/근로기준법 §36/).length).toBeGreaterThanOrEqual(1);
});

test("disables input when limit reached after response", async () => {
  vi.spyOn(global, "fetch").mockResolvedValueOnce({
    ok: true,
    json: async () => ({ content: "답변", used: 50, limit: 50 }),
  } as Response);
  render(<ChatbotPanel packageToken="abc" />);
  fireEvent.change(screen.getByPlaceholderText(/질문을 입력/), {
    target: { value: "질문" },
  });
  fireEvent.click(screen.getByRole("button", { name: /보내기/ }));
  await screen.findByText("답변");
  const input = screen.getByRole("textbox") as HTMLInputElement;
  expect(input.disabled).toBe(true);
});

test("shows error message on message_limit_reached", async () => {
  vi.spyOn(global, "fetch").mockResolvedValueOnce({
    ok: false,
    json: async () => ({ detail: { code: "message_limit_reached" } }),
  } as Response);
  render(<ChatbotPanel packageToken="abc" />);
  fireEvent.change(screen.getByPlaceholderText(/질문을 입력/), {
    target: { value: "질문" },
  });
  fireEvent.click(screen.getByRole("button", { name: /보내기/ }));
  expect(await screen.findByText(/메시지 한도에 도달했습니다/)).toBeInTheDocument();
});

test("shows network error on fetch failure", async () => {
  vi.spyOn(global, "fetch").mockRejectedValueOnce(new Error("network"));
  render(<ChatbotPanel packageToken="abc" />);
  fireEvent.change(screen.getByPlaceholderText(/질문을 입력/), {
    target: { value: "질문" },
  });
  fireEvent.click(screen.getByRole("button", { name: /보내기/ }));
  expect(await screen.findByText(/네트워크 오류/)).toBeInTheDocument();
});

test("bot message source chip rendered", async () => {
  vi.spyOn(global, "fetch").mockResolvedValueOnce({
    ok: true,
    json: async () => ({
      content: "답변 본문 [출처: 고용노동부]",
      used: 1,
      limit: 50,
    }),
  } as Response);
  render(<ChatbotPanel packageToken="abc" />);
  fireEvent.change(screen.getByPlaceholderText(/질문을 입력/), {
    target: { value: "질문" },
  });
  fireEvent.click(screen.getByRole("button", { name: /보내기/ }));
  expect(await screen.findByText(/고용노동부/)).toBeInTheDocument();
  expect(screen.getAllByText(/본 응답은 일반 법률 정보이며/).length).toBeGreaterThanOrEqual(1);
});

test("welcome message emits on mount", () => {
  render(<ChatbotPanel packageToken="abc" />);
  expect(screen.getByText(/임금체불 진정 도우미입니다/)).toBeInTheDocument();
});

test("welcome message emits only once", () => {
  const { rerender } = render(<ChatbotPanel packageToken="abc" />);
  rerender(<ChatbotPanel packageToken="abc" />);
  const welcomeMatches = screen.getAllByText(/임금체불 진정 도우미입니다/);
  expect(welcomeMatches).toHaveLength(1);
});

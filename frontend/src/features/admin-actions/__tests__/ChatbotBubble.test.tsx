import { render, screen, fireEvent } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { ChatbotBubble } from "../ChatbotBubble";

test("locked bubble triggers payment modal on click", () => {
  const open = vi.fn();
  render(<ChatbotBubble mode="locked" onOpenPayment={open} />);
  fireEvent.click(screen.getByTestId("chatbot-bubble"));
  expect(open).toHaveBeenCalled();
});

test("locked bubble shows curiosity bubble label", () => {
  render(<ChatbotBubble mode="locked" onOpenPayment={() => {}} />);
  expect(screen.getByText(/법률 도우미 잠금/)).toBeInTheDocument();
});

test("unlocked bubble triggers panel open on click", () => {
  const open = vi.fn();
  render(<ChatbotBubble mode="unlocked" onOpenPanel={open} />);
  fireEvent.click(screen.getByTestId("chatbot-bubble"));
  expect(open).toHaveBeenCalled();
});

test("unlocked bubble does not show curiosity bubble", () => {
  render(<ChatbotBubble mode="unlocked" onOpenPanel={() => {}} />);
  expect(screen.queryByText(/법률 도우미 잠금/)).not.toBeInTheDocument();
});

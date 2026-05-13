import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import { OptInModal } from "../OptInModal";

const fixed = new Date("2026-05-13T10:30:00");

describe("OptInModal", () => {
  test("renders fileName and formatted completedAt", () => {
    render(<OptInModal fileName="contract.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.getByText("contract.pdf")).toBeInTheDocument();
    expect(screen.getByText(/2026-05-13/)).toBeInTheDocument();
  });

  test("renders exactly two footer buttons (single source: 저장 안 함, 저장하고 보기)", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.queryAllByRole("radio")).toHaveLength(0);
    expect(screen.getByRole("button", { name: "저장 안 함" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "저장하고 보기" })).toBeInTheDocument();
  });

  test("저장 안 함 → onAnswer(false)", () => {
    const onAnswer = vi.fn();
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={onAnswer} pending={false} />);
    fireEvent.click(screen.getByRole("button", { name: "저장 안 함" }));
    expect(onAnswer).toHaveBeenCalledWith(false);
  });

  test("저장하고 보기 → onAnswer(true)", () => {
    const onAnswer = vi.fn();
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={onAnswer} pending={false} />);
    fireEvent.click(screen.getByRole("button", { name: "저장하고 보기" }));
    expect(onAnswer).toHaveBeenCalledWith(true);
  });

  test("pending=true disables both buttons", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={true} />);
    expect(screen.getByRole("button", { name: "저장 안 함" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "저장하고 보기" })).toBeDisabled();
  });

  test("renders explainers for both options", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.getByText(/masked 분석 결과 7일 보존/)).toBeInTheDocument();
    expect(screen.getByText(/화면을 떠나면 즉시 폐기/)).toBeInTheDocument();
  });
});

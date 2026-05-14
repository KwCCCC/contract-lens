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

  test("renders two radio options + single 진행 commit button", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.getAllByRole("radio")).toHaveLength(2);
    expect(screen.getByRole("radio", { name: /저장하고 보기/ })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /이번만 보기/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /진행/ })).toBeInTheDocument();
  });

  test("진행 button is disabled until a radio is selected", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.getByRole("button", { name: /진행/ })).toBeDisabled();
    fireEvent.click(screen.getByRole("radio", { name: /저장하고 보기/ }));
    expect(screen.getByRole("button", { name: /진행/ })).not.toBeDisabled();
  });

  test("저장하고 보기 선택 + 진행 → onAnswer(true)", () => {
    const onAnswer = vi.fn();
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={onAnswer} pending={false} />);
    fireEvent.click(screen.getByRole("radio", { name: /저장하고 보기/ }));
    fireEvent.click(screen.getByRole("button", { name: /진행/ }));
    expect(onAnswer).toHaveBeenCalledWith(true);
  });

  test("이번만 보기 선택 + 진행 → onAnswer(false)", () => {
    const onAnswer = vi.fn();
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={onAnswer} pending={false} />);
    fireEvent.click(screen.getByRole("radio", { name: /이번만 보기/ }));
    fireEvent.click(screen.getByRole("button", { name: /진행/ }));
    expect(onAnswer).toHaveBeenCalledWith(false);
  });

  test("pending=true disables every choice and commit", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={true} />);
    expect(screen.getByRole("radio", { name: /저장하고 보기/ })).toBeDisabled();
    expect(screen.getByRole("radio", { name: /이번만 보기/ })).toBeDisabled();
    expect(screen.getByRole("button", { name: /진행/ })).toBeDisabled();
  });

  test("PII 자동 제거 안심 문구가 노출된다", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.getByText(/자동 제거된 뒤 처리됩니다/)).toBeInTheDocument();
  });

  test("두 옵션 설명 텍스트가 노출된다", () => {
    render(<OptInModal fileName="x.pdf" completedAt={fixed} onAnswer={vi.fn()} pending={false} />);
    expect(screen.getByText(/7일 보존/)).toBeInTheDocument();
    expect(screen.getByText(/즉시 폐기/)).toBeInTheDocument();
  });
});

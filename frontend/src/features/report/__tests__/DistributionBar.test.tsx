import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DistributionBar } from "../DistributionBar";

const POINTS = [
  { label: "30일 예고", value_pct: 87, severity: "green" as const, is_user_position: false },
  { label: "예고 단축", value_pct: 11.8, severity: "amber" as const, is_user_position: false },
  { label: "즉시 해지", value_pct: 1.2, severity: "red" as const, is_user_position: true },
];

describe("DistributionBar", () => {
  test("3 row 모두 렌더", () => {
    render(<DistributionBar points={POINTS} />);
    expect(screen.getByText("30일 예고")).toBeInTheDocument();
    expect(screen.getByText("예고 단축")).toBeInTheDocument();
    expect(screen.getByText("즉시 해지")).toBeInTheDocument();
  });

  test("user_position row 에 '← 본 계약' 라벨 + red 강조", () => {
    render(<DistributionBar points={POINTS} />);
    const text = screen.getByText(/1.2% ← 본 계약/);
    expect(text.className).toContain("text-risk-red");
  });

  test("user_position 아닌 row 는 일반 ink 색", () => {
    render(<DistributionBar points={POINTS} />);
    const text = screen.getByText("87.0%");
    expect(text.className).toContain("text-ink-700");
  });

  test("severity 별 fill 색 적용", () => {
    const { container } = render(<DistributionBar points={POINTS} />);
    const greenFill = container.querySelector('[data-testid="bar-fill-0"]');
    expect(greenFill?.className).toContain("bg-risk-green");
    const redFill = container.querySelector('[data-testid="bar-fill-2"]');
    expect(redFill?.className).toContain("bg-risk-red");
  });
});

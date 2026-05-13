import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DonutChart } from "../DonutChart";

describe("DonutChart", () => {
  test("slice 개수 = data.value>0 개수 (4건)", () => {
    const data = [
      { label: "parse", value: 0.2 },
      { label: "extract", value: 0.1 },
      { label: "chat", value: 0.5 },
      { label: "embed", value: 0.2 },
    ];
    const { container } = render(<DonutChart data={data} />);
    expect(container.querySelectorAll("path[data-slice]")).toHaveLength(4);
  });

  test("각 slice angle 합 = 360", () => {
    const data = [
      { label: "a", value: 1 },
      { label: "b", value: 2 },
      { label: "c", value: 1 },
    ];
    const { container } = render(<DonutChart data={data} />);
    const slices = Array.from(container.querySelectorAll("path[data-slice]"));
    const total = slices.reduce(
      (sum, s) => sum + Number(s.getAttribute("data-angle") ?? 0),
      0,
    );
    expect(total).toBeCloseTo(360, 1);
  });

  test("value=0 인 slice 는 렌더 안 함", () => {
    const data = [
      { label: "a", value: 1 },
      { label: "b", value: 0 },
    ];
    const { container } = render(<DonutChart data={data} />);
    expect(container.querySelectorAll("path[data-slice]")).toHaveLength(1);
  });

  test("빈 data → '데이터 없음' 표시", () => {
    render(<DonutChart data={[]} />);
    expect(screen.getByText(/데이터 없음/)).toBeInTheDocument();
  });

  test("모든 value=0 → '데이터 없음' 표시", () => {
    render(
      <DonutChart
        data={[
          { label: "a", value: 0 },
          { label: "b", value: 0 },
        ]}
      />,
    );
    expect(screen.getByText(/데이터 없음/)).toBeInTheDocument();
  });
});

import { render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import { CellPager } from "../CellPager";
import type { CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";

function cell(i: number, status: CellSlice["status"]): CellSlice {
  return {
    cell_id: `c${i}`,
    cell_index: i,
    title: `cell ${i}`,
    clause_ref: `§${i}`,
    status,
    agents: emptyAgentSlice(),
  };
}

describe("CellPager", () => {
  test("cell chip 3 상태가 className 으로 반영", () => {
    const cells: CellSlice[] = [
      cell(0, "done"),
      cell(1, "running"),
      cell(2, "pending"),
    ];
    render(<CellPager cells={cells} activeIndex={1} activeCell={cells[1]!} />);
    expect(screen.getByTestId("cell-chip-0")).toHaveAttribute("data-status", "done");
    expect(screen.getByTestId("cell-chip-1")).toHaveAttribute("data-status", "active");
    expect(screen.getByTestId("cell-chip-2")).toHaveAttribute("data-status", "pending");
  });

  test("chip 클릭 비활성 (button 이 아니라 div)", () => {
    const cells: CellSlice[] = [cell(0, "running")];
    render(<CellPager cells={cells} activeIndex={0} activeCell={cells[0]!} />);
    const chip = screen.getByTestId("cell-chip-0");
    expect(chip.tagName).not.toBe("BUTTON");
    expect(chip).not.toHaveAttribute("onclick");
  });

  test("active chip 변경 시 scrollIntoView 호출", () => {
    const spy = vi.fn();
    Element.prototype.scrollIntoView = spy;
    const cells: CellSlice[] = [
      cell(0, "done"),
      cell(1, "running"),
    ];
    const { rerender } = render(<CellPager cells={cells} activeIndex={0} activeCell={cells[0]!} />);
    spy.mockClear();
    rerender(<CellPager cells={cells} activeIndex={1} activeCell={cells[1]!} />);
    expect(spy).toHaveBeenCalledWith({ inline: "center", behavior: "smooth", block: "nearest" });
  });

  test("activeIndex=null 시 모든 chip 이 pending/done 만 노출", () => {
    render(<CellPager cells={[cell(0, "done")]} activeIndex={null} activeCell={null} />);
    expect(screen.queryByTestId("cell-chip-active")).toBeNull();
  });

  test("container 가 cell-chips 클래스 보유 (overflow-x:auto)", () => {
    const cells = [cell(0, "done")];
    render(<CellPager cells={cells} activeIndex={0} activeCell={cells[0]!} />);
    const container = screen.getByTestId("cell-pager");
    expect(container.className).toMatch(/cell-chips/);
  });

  test("cell-bar 의 cb-title 에 active cell title + clause_ref subtitle 노출", () => {
    const cells = [cell(0, "running")];
    render(<CellPager cells={cells} activeIndex={0} activeCell={cells[0]!} />);
    expect(screen.getByText("cell 0")).toBeInTheDocument();
    expect(screen.getByText("§0")).toBeInTheDocument();
    expect(screen.getByTestId("cell-bar")).toBeInTheDocument();
  });

  test("activeCell=null 시 cb-title 미렌더", () => {
    render(<CellPager cells={[cell(0, "done")]} activeIndex={null} activeCell={null} />);
    expect(screen.getByTestId("cell-bar")).toBeInTheDocument();
    expect(screen.queryByText("cell 0")).toBeNull();
  });
});

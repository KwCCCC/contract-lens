import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { CellSlice } from "../agentState";
import { StageList } from "../StageList";

const base = { itemsDone: null, itemsTotal: null, cells: [] as CellSlice[] };

describe("StageList", () => {
  test("6개 단계 행을 모두 렌더", () => {
    const { container } = render(<StageList {...base} stage="parsing" />);
    expect(container.querySelectorAll("[data-testid^='stage-row-']")).toHaveLength(6);
  });

  test("parsing → reading 행만 active(펼침), 나머지는 펼침 없음", () => {
    const { getByTestId, queryByTestId } = render(<StageList {...base} stage="parsing" />);
    expect(getByTestId("stage-detail-reading")).toBeInTheDocument();
    expect(queryByTestId("stage-detail-extracting")).toBeNull();
  });

  test("retrieving → retrieving 행 active, RetrievalDetail 렌더", () => {
    const { getByTestId } = render(
      <StageList {...base} stage="retrieving" itemsDone={3} itemsTotal={12} />,
    );
    expect(getByTestId("stage-detail-retrieving")).toBeInTheDocument();
  });

  test("comparing → ComparingDetail 에 cells 전달", () => {
    const cells: CellSlice[] = [];
    const { getByTestId } = render(<StageList {...base} stage="comparing" cells={cells} />);
    expect(getByTestId("stage-detail-comparing")).toBeInTheDocument();
  });

  test("data-testid stage-list 컨테이너", () => {
    const { getByTestId } = render(<StageList {...base} stage="parsing" />);
    expect(getByTestId("stage-list")).toBeInTheDocument();
  });
});

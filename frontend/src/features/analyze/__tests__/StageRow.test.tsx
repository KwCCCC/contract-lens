import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageRow } from "../StageRow";

const base = { itemsDone: null, itemsTotal: null, cells: [], isLast: false };

describe("StageRow", () => {
  test("done — 단계명 + 요약 칩, 디테일 없음", () => {
    const { container, queryByTestId } = render(
      <StageRow {...base} stage="reading" status="done" doneChip="3페이지 · 표 2개" />,
    );
    expect(container.textContent).toContain("문서 읽기");
    expect(container.textContent).toContain("3페이지 · 표 2개");
    expect(queryByTestId("stage-detail-reading")).toBeNull();
  });

  test("active — 단계명 + 펼침 디테일 컴포넌트", () => {
    const { getByTestId } = render(<StageRow {...base} stage="extracting" status="active" />);
    expect(getByTestId("stage-detail-extracting")).toBeInTheDocument();
  });

  test("active comparing — ComparingDetail 라우팅", () => {
    const { getByTestId } = render(<StageRow {...base} stage="comparing" status="active" />);
    expect(getByTestId("stage-detail-comparing")).toBeInTheDocument();
  });

  test("pending — 회색 단계명만, 디테일 없음", () => {
    const { container, queryByTestId } = render(
      <StageRow {...base} stage="assembling" status="pending" />,
    );
    expect(container.textContent).toContain("리포트 작성");
    expect(queryByTestId("stage-detail-assembling")).toBeNull();
  });

  test("data-testid 로 단계 식별", () => {
    const { getByTestId } = render(<StageRow {...base} stage="retrieving" status="active" />);
    expect(getByTestId("stage-row-retrieving")).toBeInTheDocument();
  });
});

import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";

import { AnchoredClause } from "../AnchoredClause";

type ClauseCard = components["schemas"]["ClauseCard"];

function clauseWithMarks(): ClauseCard {
  return {
    id: "c-1",
    clause_order: 1,
    page: 1,
    severity: "red",
    summary: "테스트 요약",
    source_text: "월 보수 100만원 으로 정한다",
    commentary_text: "",
    dimension_keys: [],
    metadata: { has_handwriting: false, has_stamp: false, has_table: false },
    comparisons: {
      precedent: { relevant: false },
      standard: { relevant: false },
      stat: { relevant: false },
    },
    paragraphs: [
      {
        text: "월 보수 100만원 으로 정한다",
        marks: [{ text_span: "100만원", severity: "red", reason: "표준 미달" }],
      },
    ],
  } as ClauseCard;
}

describe("AnchoredClause sweep", () => {
  test("activeClauseId 가 자기 id 가 되면 자기 mark 에 is-cued 클래스 부여", () => {
    const c = clauseWithMarks();
    const { container, rerender } = render(
      <AnchoredClause clause={c} activeClauseId={null} />,
    );
    const mark = container.querySelector("mark")!;
    expect(mark).not.toBeNull();
    expect(mark.classList.contains("is-cued")).toBe(false);

    rerender(<AnchoredClause clause={c} activeClauseId="c-1" />);
    expect(mark.classList.contains("is-cued")).toBe(true);
  });

  test("다른 clause 가 active 이면 자기 mark 에 is-cued 없음", () => {
    const c = clauseWithMarks();
    const { container } = render(
      <AnchoredClause clause={c} activeClauseId="other" />,
    );
    const mark = container.querySelector("mark")!;
    expect(mark.classList.contains("is-cued")).toBe(false);
  });
});

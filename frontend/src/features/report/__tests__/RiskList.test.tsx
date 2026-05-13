import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import type { components } from "@/api/openapi";

import { RiskList } from "../RiskList";
import { sortClauseCards } from "../sortClauseCards";

type ClauseCard = components["schemas"]["ClauseCard"];

function clause(overrides: Partial<ClauseCard> = {}): ClauseCard {
  return {
    id: "c1",
    clause_order: 1,
    page: 1,
    severity: "red",
    summary: "조항 요약",
    source_text: "본문",
    commentary_text: "",
    dimension_keys: [],
    metadata: { has_handwriting: false, has_stamp: false, has_table: false },
    comparisons: {
      precedent: { relevant: false },
      standard: { relevant: false },
      stat: { relevant: false },
    } as ClauseCard["comparisons"],
    paragraphs: [{ text: "본문", marks: [] }],
    ...overrides,
  } as ClauseCard;
}

describe("RiskList", () => {
  test("green clause 는 렌더 안 됨", () => {
    const clauses = [
      clause({ id: "a", severity: "green" }),
      clause({ id: "b", severity: "red", clause_order: 2 }),
      clause({ id: "c", severity: "amber", clause_order: 3 }),
    ];
    render(<RiskList clauses={clauses} />);
    expect(screen.queryByTestId("risk-card-a")).toBeNull();
    expect(screen.getByTestId("risk-card-b")).toBeInTheDocument();
    expect(screen.getByTestId("risk-card-c")).toBeInTheDocument();
  });

  test("sortClauseCards (severity mode): red 먼저, 같은 severity 내 clause_order asc", () => {
    const cs = [
      clause({ id: "a", severity: "amber", clause_order: 1 }),
      clause({ id: "b", severity: "red", clause_order: 3 }),
      clause({ id: "c", severity: "red", clause_order: 1 }),
    ];
    expect(sortClauseCards(cs, "severity").map((c) => c.id)).toEqual([
      "c",
      "b",
      "a",
    ]);
  });

  test("sortClauseCards (clause_order mode): clause_order asc 만", () => {
    const cs = [
      clause({ id: "a", severity: "amber", clause_order: 3 }),
      clause({ id: "b", severity: "red", clause_order: 1 }),
      clause({ id: "c", severity: "amber", clause_order: 2 }),
    ];
    expect(sortClauseCards(cs, "clause_order").map((c) => c.id)).toEqual([
      "b",
      "c",
      "a",
    ]);
  });

  test("BADGE_LABEL — red='판례상 위험' / amber='표준과 상이' (spec-13 §6.1 SSOT)", () => {
    render(
      <RiskList
        clauses={[
          clause({ id: "b", severity: "red", clause_order: 1 }),
          clause({ id: "c", severity: "amber", clause_order: 2 }),
        ]}
      />,
    );
    expect(screen.getByText("판례상 위험")).toBeInTheDocument();
    expect(screen.getByText("표준과 상이")).toBeInTheDocument();
  });

  test("clauses 모두 green → 빈 패널 ('표준에 부합' + '위반 의심 조항이 검출되지 않')", () => {
    render(<RiskList clauses={[clause({ id: "a", severity: "green" })]} />);
    expect(screen.getByTestId("risk-list-empty").textContent).toMatch(
      /표준에 부합하는 계약입니다/,
    );
    expect(screen.getByTestId("risk-list-empty").textContent).toMatch(
      /위반 의심 조항이 검출되지 않/,
    );
  });

  test("Accordion 열림 시 onPageJump 호출 (해당 clause.page)", () => {
    const onPageJump = vi.fn();
    const onActiveClauseChange = vi.fn();
    render(
      <RiskList
        clauses={[clause({ id: "x", severity: "red", page: 7 })]}
        onPageJump={onPageJump}
        onActiveClauseChange={onActiveClauseChange}
      />,
    );
    fireEvent.click(screen.getByTestId("risk-card-x").querySelector("button")!);
    expect(onPageJump).toHaveBeenCalledWith(7);
  });
});

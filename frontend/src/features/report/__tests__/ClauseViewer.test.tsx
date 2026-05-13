import { render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import type { components } from "@/api/openapi";

import { AnchoredClause } from "../AnchoredClause";
import { ClauseViewer } from "../ClauseViewer";

type ClauseCard = components["schemas"]["ClauseCard"];

function clause(overrides: Partial<ClauseCard> = {}): ClauseCard {
  return {
    id: "c1",
    clause_order: 1,
    page: 1,
    severity: "red",
    summary: "제1조 (목적)",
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

describe("ClauseViewer", () => {
  test("각 ClauseCard 의 paragraph → <p data-clause=id>", () => {
    const c1 = clause({ id: "c1", paragraphs: [{ text: "제1조 본문", marks: [] }] });
    const c2 = clause({
      id: "c2",
      severity: "green",
      paragraphs: [{ text: "제2조 본문", marks: [] }],
    });
    render(
      <ClauseViewer
        clauses={[c1, c2]}
        activeClauseId={null}
        currentPage={1}
        onPageChange={() => {}}
        totalPageCount={1}
      />,
    );
    expect(document.querySelector('[data-clause="c1"]')).toBeTruthy();
    expect(document.querySelector('[data-clause="c2"]')).toBeTruthy();
  });

  test("Mark.text_span → mark[data-severity=red] wrap", () => {
    const c = clause({
      paragraphs: [
        {
          text: "본 계약은 위약금 조항을 포함한다.",
          marks: [
            { text_span: "위약금 조항", severity: "red", reason: "표준 대비 과중" },
          ],
        },
      ],
    });
    render(
      <ClauseViewer
        clauses={[c]}
        activeClauseId={null}
        currentPage={1}
        onPageChange={() => {}}
        totalPageCount={1}
      />,
    );
    const mark = document.querySelector('mark[data-severity="red"]');
    expect(mark).toBeTruthy();
    expect(mark?.textContent).toBe("위약금 조항");
  });

  test("AnchoredClause activeClauseId 매칭 시 data-active='true'", () => {
    const c = clause({ id: "c-active" });
    render(<AnchoredClause clause={c} activeClauseId="c-active" />);
    const p = document.querySelector('[data-clause="c-active"]');
    expect(p).toHaveAttribute("data-active", "true");
  });

  test("activeClauseId 설정 시 containerRef.scrollTo 호출 (useLayoutEffect)", () => {
    const scrollSpy = vi.fn();
    const original = HTMLElement.prototype.scrollTo;
    HTMLElement.prototype.scrollTo = scrollSpy as unknown as typeof HTMLElement.prototype.scrollTo;
    const c = clause({ id: "c1" });
    render(
      <ClauseViewer
        clauses={[c]}
        activeClauseId="c1"
        currentPage={1}
        onPageChange={() => {}}
        totalPageCount={1}
      />,
    );
    expect(scrollSpy).toHaveBeenCalled();
    HTMLElement.prototype.scrollTo = original;
  });

  test("activeClauseId 미설정 시 scrollTo 호출 없음", () => {
    const scrollSpy = vi.fn();
    const original = HTMLElement.prototype.scrollTo;
    HTMLElement.prototype.scrollTo = scrollSpy as unknown as typeof HTMLElement.prototype.scrollTo;
    const c = clause({ id: "c1" });
    render(
      <ClauseViewer
        clauses={[c]}
        activeClauseId={null}
        currentPage={1}
        onPageChange={() => {}}
        totalPageCount={1}
      />,
    );
    expect(scrollSpy).not.toHaveBeenCalled();
    HTMLElement.prototype.scrollTo = original;
  });

  test("ClauseMetadataBadges has_table true → '표 1개 포함' 표시", () => {
    const c = clause({
      metadata: { has_handwriting: false, has_stamp: false, has_table: true },
    });
    render(<AnchoredClause clause={c} activeClauseId={null} />);
    expect(screen.getByTestId("clause-metadata-badges").textContent).toMatch(
      /표 1개 포함/,
    );
  });
});

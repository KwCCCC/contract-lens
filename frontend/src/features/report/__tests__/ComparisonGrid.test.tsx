import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";

import { ComparisonGrid } from "../ComparisonGrid";

type ClauseCard = components["schemas"]["ClauseCard"];

function clause(overrides: Partial<ClauseCard> = {}): ClauseCard {
  return {
    id: "c1",
    clause_order: 1,
    page: 1,
    severity: "red",
    summary: "조항 요약",
    source_text: "임차인은 보증금 100% 를 1개월 내 반환받지 못한다.",
    commentary_text: "이 조항은 표준 임대차계약과 큰 차이가 있습니다.",
    dimension_keys: ["deposit", "return"],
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

describe("ComparisonGrid", () => {
  test("3 ComparisonRow + MyQuoteBlock 표시", () => {
    const c = clause({
      comparisons: {
        standard: { relevant: true, diff_text: "표준 대비 보증금 반환 기한 짧음" },
        precedent: { relevant: true, diff_text: "판례 X" },
        stat: { relevant: true, diff_text: "시장 통계 5%" },
      } as ClauseCard["comparisons"],
    });
    render(<ComparisonGrid clause={c} />);
    expect(screen.getByTestId("comparison-row-standard")).toBeInTheDocument();
    expect(screen.getByTestId("comparison-row-precedent")).toBeInTheDocument();
    expect(screen.getByTestId("comparison-row-stat")).toBeInTheDocument();
    expect(screen.getByTestId("my-quote-block")).toBeInTheDocument();
  });

  test("cell.relevant=false → cell.reason 텍스트 표시", () => {
    const c = clause({
      severity: "amber",
      comparisons: {
        standard: { relevant: false, reason: "해당 업종 표준계약서 없음" },
        precedent: { relevant: false },
        stat: { relevant: false, reason: "충분한 통계가 없습니다" },
      } as ClauseCard["comparisons"],
    });
    render(<ComparisonGrid clause={c} />);
    expect(screen.getByTestId("comparison-row-stat").textContent).toMatch(
      /충분한 통계가 없/,
    );
    expect(screen.getByTestId("comparison-row-standard").textContent).toMatch(
      /해당 업종 표준계약서 없음/,
    );
    expect(screen.getByTestId("comparison-row-precedent").textContent).toMatch(
      /자료 미가용/,
    );
  });

  test("출처 링크 .go.kr 만 노출, .com 등 외부 도메인 미노출", () => {
    const c = clause({
      comparisons: {
        standard: {
          relevant: true,
          source_url: "https://www.law.go.kr/standard/123",
          source_title: "임대차 표준계약서",
          diff_text: "표준 대비 차이",
        },
        precedent: {
          relevant: true,
          source_url: "https://malicious.com/x",
          court: "대법원",
          case_number: "2024다1234",
          diff_text: "판례 차이",
        },
        stat: { relevant: false },
      } as ClauseCard["comparisons"],
    });
    render(<ComparisonGrid clause={c} />);
    expect(screen.getByTestId("comparison-row-standard-source")).toHaveAttribute(
      "href",
      "https://www.law.go.kr/standard/123",
    );
    expect(screen.queryByTestId("comparison-row-precedent-source")).toBeNull();
    expect(document.body.textContent).not.toMatch(/malicious\.com/);
  });

  test("red severity → LawyerLinkCta 표시", () => {
    render(<ComparisonGrid clause={clause({ severity: "red" })} />);
    expect(screen.getByTestId("lawyer-cta")).toBeInTheDocument();
  });

  test("amber severity → LawyerLinkCta 표시", () => {
    render(<ComparisonGrid clause={clause({ severity: "amber" })} />);
    expect(screen.getByTestId("lawyer-cta")).toBeInTheDocument();
  });

  test("green severity → LawyerLinkCta 미표시", () => {
    render(<ComparisonGrid clause={clause({ severity: "green" })} />);
    expect(screen.queryByTestId("lawyer-cta")).toBeNull();
  });

  test("MyQuoteBlock 가 clause.source_text + commentary_text 표시", () => {
    render(<ComparisonGrid clause={clause()} />);
    const q = screen.getByTestId("my-quote-block");
    expect(q.textContent).toMatch(/보증금 100%/);
    expect(q.textContent).toMatch(/표준 임대차계약과 큰 차이/);
  });
});

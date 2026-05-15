import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";

import { ComparisonRow } from "../ComparisonRow";

type StandardCell = components["schemas"]["StandardCell"];
type StatCell = components["schemas"]["StatCell"];
type PrecedentCell = components["schemas"]["PrecedentCell"];

describe("ComparisonRow demo box style", () => {
  test("standard 박스는 emerald-50 배경", () => {
    const cell: StandardCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      source_title: "고용노동부 표준",
    };
    const { container } = render(
      <ComparisonRow kind="standard" label="표준 대비" cell={cell} />
    );
    const root = container.querySelector('[data-testid="comparison-row-standard"]') as HTMLElement | null;
    expect(root?.style.backgroundColor).toBe("rgb(209, 250, 229)");
  });

  test("stat 박스는 amber-50 배경", () => {
    const cell: StatCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      value_label: "수습기간",
      year: 2024,
    };
    const { container } = render(
      <ComparisonRow kind="stat" label="시장 통계 대비" cell={cell} />
    );
    const root = container.querySelector('[data-testid="comparison-row-stat"]') as HTMLElement | null;
    expect(root?.style.backgroundColor).toBe("rgb(254, 243, 199)");
  });

  test("precedent 박스는 red-50 배경", () => {
    const cell: PrecedentCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      court: "서울고법",
      case_number: "2024다123",
    };
    const { container } = render(
      <ComparisonRow kind="precedent" label="판례 대비" cell={cell} />
    );
    const root = container.querySelector('[data-testid="comparison-row-precedent"]') as HTMLElement | null;
    expect(root?.style.backgroundColor).toBe("rgb(254, 226, 226)");
  });

  test("precedent source label = court + case_number", () => {
    const cell: PrecedentCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      court: "서울고법",
      case_number: "2024다123",
    };
    render(<ComparisonRow kind="precedent" label="판례 대비" cell={cell} />);
    expect(screen.getByText(/서울고법 2024다123/)).toBeInTheDocument();
  });

  test("stat source label = value_label + year", () => {
    const cell: StatCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      value_label: "수습기간 중앙값",
      year: 2024,
    };
    render(<ComparisonRow kind="stat" label="시장 통계 대비" cell={cell} />);
    expect(screen.getByText(/수습기간 중앙값/)).toBeInTheDocument();
  });

  test("standard source label = source_title", () => {
    const cell: StandardCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      source_title: "고용노동부 표준근로계약서",
    };
    render(<ComparisonRow kind="standard" label="표준 대비" cell={cell} />);
    expect(screen.getByText(/고용노동부 표준근로계약서/)).toBeInTheDocument();
  });

  test("relevant=false 면 reason 텍스트 표시", () => {
    const cell: StandardCell = { relevant: false, reason: "자료 미가용" };
    render(<ComparisonRow kind="standard" label="표준 대비" cell={cell} />);
    expect(screen.getByText("자료 미가용")).toBeInTheDocument();
  });

  test("non-allowed host 는 source 링크 숨김", () => {
    const cell: StandardCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.com/x",
      source_title: "label",
    };
    render(<ComparisonRow kind="standard" label="표준 대비" cell={cell} />);
    expect(screen.queryByTestId("comparison-row-standard-source")).toBeNull();
  });
});

describe("ComparisonRow extras", () => {
  test("stat cell 에 distribution 있으면 DistributionBar 렌더", () => {
    const cell: StatCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      value_label: "수습기간",
      year: 2024,
      distribution: [
        { label: "a", value_pct: 80, severity: "green", is_user_position: false },
        { label: "b", value_pct: 15, severity: "amber", is_user_position: false },
        { label: "c", value_pct: 5, severity: "red", is_user_position: true },
      ],
      meta_note: "N=412",
    };
    render(<ComparisonRow kind="stat" label="시장 통계 대비" cell={cell} />);
    expect(screen.getByTestId("distribution-bar")).toBeInTheDocument();
    expect(screen.getByText("N=412")).toBeInTheDocument();
  });

  test("stat cell 에 distribution 없으면 DistributionBar 없음", () => {
    const cell: StatCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
    };
    render(<ComparisonRow kind="stat" label="시장 통계 대비" cell={cell} />);
    expect(screen.queryByTestId("distribution-bar")).toBeNull();
  });

  test("precedent cell 에 similar_cases 있으면 SimilarCasesList 렌더", () => {
    const cell: PrecedentCell = {
      relevant: true,
      diff_text: "본문",
      source_url: "https://example.go.kr/x",
      court: "서울고법",
      case_number: "2024다1",
      similar_cases: ["대법원 2023다5", "부산고법 2024나8"],
    };
    render(<ComparisonRow kind="precedent" label="판례 대비" cell={cell} />);
    expect(screen.getByTestId("similar-cases")).toBeInTheDocument();
  });

  test("standard cell 은 distribution / similar_cases 없음", () => {
    const cell: StandardCell = {
      relevant: true,
      diff_text: "x",
      source_url: "https://example.go.kr/x",
      source_title: "t",
    };
    render(<ComparisonRow kind="standard" label="표준 대비" cell={cell} />);
    expect(screen.queryByTestId("distribution-bar")).toBeNull();
    expect(screen.queryByTestId("similar-cases")).toBeNull();
  });
});

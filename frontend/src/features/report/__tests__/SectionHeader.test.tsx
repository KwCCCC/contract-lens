import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { SectionHeader } from "../SectionHeader";

describe("SectionHeader", () => {
  test("title 텍스트가 표시된다", () => {
    render(<SectionHeader title="계약서 원본" />);
    expect(screen.getByText("계약서 원본")).toBeInTheDocument();
  });

  test("우측 슬롯(children) 이 렌더된다", () => {
    render(
      <SectionHeader title="조항별 분석 결과">
        <button data-testid="right-slot">정렬</button>
      </SectionHeader>,
    );
    expect(screen.getByTestId("right-slot")).toBeInTheDocument();
  });

  test("title 만 있어도 정상 렌더된다", () => {
    const { container } = render(<SectionHeader title="원본" />);
    expect(container.firstChild).not.toBeNull();
  });
});

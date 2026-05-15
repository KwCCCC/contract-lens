import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { SimilarCasesList } from "../SimilarCasesList";

describe("SimilarCasesList", () => {
  test("케이스 리스트를 comma-joined italic 텍스트로", () => {
    render(<SimilarCasesList cases={["서울행정법원 2019구합54891", "부산고등법원 2020나10543"]} />);
    const node = screen.getByTestId("similar-cases");
    expect(node).toBeInTheDocument();
    expect(node.textContent).toContain("서울행정법원 2019구합54891");
    expect(node.textContent).toContain("부산고등법원 2020나10543");
    expect(node.className).toContain("italic");
  });

  test("빈 배열은 null 반환", () => {
    const { container } = render(<SimilarCasesList cases={[]} />);
    expect(container.firstChild).toBeNull();
  });
});

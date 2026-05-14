import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ClassifyDetail } from "../stages/ClassifyDetail";

describe("ClassifyDetail", () => {
  test("안내 카피와 조항별 쟁점 태그를 렌더", () => {
    const { container } = render(<ClassifyDetail />);
    const text = container.textContent ?? "";
    expect(text).toContain("근로기준법");
    expect(container.querySelectorAll("[data-testid='clause-tag-row']").length).toBeGreaterThanOrEqual(4);
  });
});

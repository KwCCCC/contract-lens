import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { RetrievalDetail } from "../stages/RetrievalDetail";

describe("RetrievalDetail", () => {
  test("출처 칩과 진행률(실데이터)을 렌더", () => {
    const text = render(<RetrievalDetail itemsDone={7} itemsTotal={12} />).container.textContent ?? "";
    expect(text).toContain("표준계약서");
    expect(text).toContain("판례");
    expect(text).toContain("7");
    expect(text).toContain("12");
  });

  test("진행률 null 이면 fallback 카피", () => {
    const text = render(<RetrievalDetail itemsDone={null} itemsTotal={null} />).container.textContent ?? "";
    expect(text).toContain("근거 자료를 찾는 중");
  });
});

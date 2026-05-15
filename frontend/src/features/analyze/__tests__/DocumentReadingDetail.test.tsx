import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DocumentReadingDetail } from "../stages/DocumentReadingDetail";

describe("DocumentReadingDetail", () => {
  test("기술 배지와 안내 카피를 렌더", () => {
    const text = render(<DocumentReadingDetail />).container.textContent ?? "";
    expect(text).toContain("Upstage Document Parse");
    expect(text).toContain("페이지 레이아웃");
  });

  test("페이지 썸네일 3개 이상 + subtrail 항목", () => {
    const { container } = render(<DocumentReadingDetail />);
    expect(container.querySelectorAll("[data-testid='page-thumb']").length).toBeGreaterThanOrEqual(3);
    const text = container.textContent ?? "";
    expect(text).toContain("표·도장 구조 추출");
    expect(text).toContain("조항 경계 분할");
  });

  test("running 페이지에 OCR 스캐너 라인 오버레이가 존재", () => {
    const { container } = render(<DocumentReadingDetail />);
    expect(container.querySelector(".al-scan")).not.toBeNull();
  });
});

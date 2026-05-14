import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AssemblyDetail } from "../stages/AssemblyDetail";

describe("AssemblyDetail", () => {
  test("기술 배지와 조립 서브트레일을 렌더", () => {
    const { container } = render(<AssemblyDetail />);
    const text = container.textContent ?? "";
    expect(text).toContain("Solar Pro 3");
    expect(text).toContain("위험도별 조항 정렬");
    expect(text).toContain("한국어 해설");
    expect(container.querySelectorAll("li")).toHaveLength(3);
  });
});

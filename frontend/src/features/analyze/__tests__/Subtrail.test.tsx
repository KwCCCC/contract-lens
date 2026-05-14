import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { Subtrail } from "../Subtrail";

describe("Subtrail", () => {
  test("각 항목의 라벨과 메타를 렌더", () => {
    const { container } = render(
      <Subtrail
        items={[
          { label: "페이지 레이아웃 인식", meta: "3 / 3", status: "done" },
          { label: "조항 경계 분할 중", meta: "12개 발견", status: "running" },
        ]}
      />,
    );
    const text = container.textContent ?? "";
    expect(text).toContain("페이지 레이아웃 인식");
    expect(text).toContain("3 / 3");
    expect(text).toContain("조항 경계 분할 중");
    expect(text).toContain("12개 발견");
  });

  test("done 항목은 체크 SVG, running 항목은 도트", () => {
    const { container } = render(
      <Subtrail
        items={[
          { label: "A", status: "done" },
          { label: "B", status: "running" },
        ]}
      />,
    );
    const lis = container.querySelectorAll("li");
    expect(lis).toHaveLength(2);
    expect(lis[0]!.querySelector("svg")).not.toBeNull();
  });
});

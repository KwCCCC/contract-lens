import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageDot } from "../StageDot";

describe("StageDot", () => {
  test("done — SVG 체크 렌더, 글자 'v' 없음", () => {
    const { container } = render(<StageDot status="done" />);
    expect(container.querySelector("svg")).not.toBeNull();
    expect(container.textContent).toBe("");
  });

  test("active — pulse 링 클래스 부여", () => {
    const { container } = render(<StageDot status="active" />);
    expect(container.querySelector(".al-pulse-ring")).not.toBeNull();
  });

  test("pending — 체크도 pulse 도 없음", () => {
    const { container } = render(<StageDot status="pending" />);
    expect(container.querySelector("svg")).toBeNull();
    expect(container.querySelector(".al-pulse-ring")).toBeNull();
  });
});

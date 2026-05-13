import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import App from "../App";

describe("smoke", () => {
  test("renders App without crashing", () => {
    const { container } = render(<App />);
    expect(container).toBeInTheDocument();
    expect(container.textContent).toContain("계약돋보기");
  });

  test("body uses Pretendard fontFamily", () => {
    render(<App />);
    const main = document.querySelector("main");
    expect(main).not.toBeNull();
    expect(main!.style.fontFamily).toMatch(/Pretendard/);
  });
});

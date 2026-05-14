import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { Header } from "../Header";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Header />
    </MemoryRouter>,
  );
}

describe("Header 네비", () => {
  it("제품 소개 링크가 /product 로 연결된다", () => {
    renderAt("/");
    const link = screen.getByRole("link", { name: "제품 소개" });
    expect(link).toHaveAttribute("href", "/product");
  });

  it("/product 에서 제품 소개가 active(aria-current=page)", () => {
    renderAt("/product");
    expect(screen.getByRole("link", { name: "제품 소개" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("/ 에서는 제품 소개가 active 아님", () => {
    renderAt("/");
    expect(
      screen.getByRole("link", { name: "제품 소개" }),
    ).not.toHaveAttribute("aria-current");
  });
});

import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { ProductHero } from "../ProductHero";

function renderHero() {
  return render(
    <MemoryRouter>
      <ProductHero figure={<div data-testid="stub-figure" />} />
    </MemoryRouter>,
  );
}

describe("ProductHero", () => {
  it("h1 카피 렌더", () => {
    renderHero();
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1).toHaveTextContent("계약서 한 장이");
    expect(h1).toHaveTextContent("리포트가 되기까지");
  });

  it("figure prop 으로 받은 노드를 렌더", () => {
    renderHero();
    expect(screen.getByTestId("stub-figure")).toBeInTheDocument();
  });

  it("버튼 2개가 모두 / 로 연결", () => {
    renderHero();
    const upload = screen.getByRole("link", { name: "계약서 올려보기" });
    const sample = screen.getByRole("link", { name: "샘플 리포트 보기" });
    expect(upload).toHaveAttribute("href", "/");
    expect(sample).toHaveAttribute("href", "/");
  });

  it("h1 / lede / cta row 가 .reveal class", () => {
    renderHero();
    expect(
      screen.getByRole("heading", { level: 1 }).className,
    ).toContain("reveal");
    expect(
      screen.getByText(/단계별로 따라가며 보여드립니다/).className,
    ).toContain("reveal");
    expect(
      screen.getByRole("link", { name: "계약서 올려보기" }).parentElement
        ?.className,
    ).toContain("reveal");
  });
});

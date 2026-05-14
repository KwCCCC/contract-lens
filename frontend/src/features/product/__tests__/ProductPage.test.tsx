import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { ProductPage } from "../ProductPage";

function renderPage() {
  return render(
    <MemoryRouter>
      <ProductPage />
    </MemoryRouter>,
  );
}

describe("ProductPage", () => {
  it("renders page wrapper testid", () => {
    renderPage();
    expect(screen.getByTestId("page-product")).toBeInTheDocument();
  });
});

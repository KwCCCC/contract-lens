import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { PackagePage } from "../PackagePage";

test("renders package title when token provided", () => {
  render(
    <MemoryRouter initialEntries={["/package?token=abc"]}>
      <PackagePage />
    </MemoryRouter>
  );
  expect(screen.getByText(/임금체불 — 고용노동부 진정 4 단계/)).toBeInTheDocument();
});

test("shows error when token missing", () => {
  render(
    <MemoryRouter initialEntries={["/package"]}>
      <PackagePage />
    </MemoryRouter>
  );
  expect(screen.getByText(/유효하지 않은 패키지 토큰/)).toBeInTheDocument();
});

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { describe, expect, test, vi } from "vitest";

import { routes } from "@/router";
import { navigateAfterMode } from "@/lib/routing";

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("router", () => {
  test("renders LandingPage at /", () => {
    renderAt("/");
    expect(screen.getByTestId("page-landing")).toBeInTheDocument();
  });

  test("renders AnalyzePage at /analyze/:jobId", () => {
    renderAt("/analyze/job-abc");
    expect(
      document.querySelector('[data-testid^="page-analyze"]'),
    ).toBeTruthy();
  });

  test("renders ReportPage at /report/:reportId", () => {
    renderAt("/report/rpt-xyz");
    expect(screen.getByTestId("page-report")).toBeInTheDocument();
  });

  test("renders NotFoundPage at unknown path", () => {
    renderAt("/no-such-route");
    expect(screen.getByTestId("page-notfound")).toBeInTheDocument();
  });

  test("AppShell renders header on every route", () => {
    renderAt("/");
    expect(screen.getByTestId("app-header")).toBeInTheDocument();
  });

  test("renders ProductPage at /product", () => {
    renderAt("/product");
    expect(screen.getByTestId("page-product")).toBeInTheDocument();
  });
});

describe("navigateAfterMode", () => {
  test("Mode A pushes (replace=false)", () => {
    const nav = vi.fn();
    navigateAfterMode(nav, { mode: "A", to: "/report/rpt-1" });
    expect(nav).toHaveBeenCalledWith("/report/rpt-1", { replace: false });
  });

  test("Mode B replaces", () => {
    const nav = vi.fn();
    navigateAfterMode(nav, { mode: "B", to: "/analyze/job-1" });
    expect(nav).toHaveBeenCalledWith("/analyze/job-1", { replace: true });
  });

  test("terminal replaces", () => {
    const nav = vi.fn();
    navigateAfterMode(nav, { mode: "terminal", to: "/" });
    expect(nav).toHaveBeenCalledWith("/", { replace: true });
  });
});

import type { components } from "@/api/openapi";

type ClauseCard = components["schemas"]["ClauseCard"];

export function pageRange(clauses: ClauseCard[], currentPage: number) {
  const pages = Array.from(new Set(clauses.map((c) => c.page))).sort(
    (a, b) => a - b,
  );
  const idx = pages.indexOf(currentPage);
  return {
    prev: idx > 0 ? (pages[idx - 1] ?? null) : null,
    next: idx >= 0 && idx < pages.length - 1 ? (pages[idx + 1] ?? null) : null,
  };
}

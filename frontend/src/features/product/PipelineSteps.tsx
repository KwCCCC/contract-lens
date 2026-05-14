import type { ReactNode } from "react";

export function PipelineSteps({ children }: { children: ReactNode }) {
  return (
    <div data-testid="product-pipeline" className="relative pt-8 pb-14">
      <div
        aria-hidden="true"
        className="hidden sm:block absolute left-1/2 top-16 bottom-16 w-0.5 bg-ink-100 -translate-x-1/2"
      />
      {children}
    </div>
  );
}

import type { ReactNode } from "react";

import { useReveal } from "@/lib/useReveal";

export interface PipelineStepProps {
  n: number;
  side: "left" | "right";
  badge: string;
  title: string;
  body: string;
  figure: ReactNode;
}

export function PipelineStep({
  n,
  side,
  badge,
  title,
  body,
  figure,
}: PipelineStepProps) {
  const reveal = useReveal<HTMLDivElement>({ delay: 0 });

  const textOrder = side === "left" ? "sm:order-1" : "sm:order-3";
  const figureOrder = side === "left" ? "sm:order-3" : "sm:order-1";

  return (
    <div
      ref={reveal.ref}
      data-testid={`pipeline-step-${n}`}
      className={`${reveal.className} grid grid-cols-1 sm:grid-cols-[1fr_56px_1fr] items-center mb-3.5`}
      style={reveal.style}
      data-reveal={reveal["data-reveal"]}
    >
      <div
        className={`${textOrder} px-0 sm:px-6 py-4 ${
          side === "left" ? "sm:text-right" : "sm:text-left"
        }`}
      >
        <span className="inline-block text-[9px] font-bold text-cta-500 bg-cta-500/10 rounded-md px-2 py-1 mb-2">
          {badge}
        </span>
        <h3 className="text-[18px] font-extrabold text-ink-900 tracking-[-0.02em] mb-1.5">
          {title}
        </h3>
        <p className="text-[12px] leading-[1.75] text-ink-700">{body}</p>
      </div>
      <div className="hidden sm:flex sm:order-2 justify-center">
        <div className="w-[38px] h-[38px] rounded-full bg-white border-2 border-ink-900 text-ink-900 font-extrabold text-[15px] flex items-center justify-center z-10">
          {n}
        </div>
      </div>
      <div className={`${figureOrder} px-1`}>{figure}</div>
    </div>
  );
}

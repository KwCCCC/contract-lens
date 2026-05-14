import { cn } from "@/lib/utils";

import type { StageStatus } from "./analyze-stages";

interface Props {
  status: StageStatus;
  /** 단계 전환 시 체크 stroke draw 애니메이션 적용 */
  drawCheck?: boolean;
  className?: string;
}

function Check({ draw }: { draw?: boolean | undefined }) {
  return (
    <svg viewBox="0 0 12 12" className="w-[11px] h-[11px]" aria-hidden="true">
      <path
        d="M2.5 6.3 L5 8.8 L9.5 3.5"
        stroke="hsl(var(--risk-green))"
        strokeWidth="1.7"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
        className={draw ? "al-checkdraw" : undefined}
      />
    </svg>
  );
}

export function StageDot({ status, drawCheck, className }: Props) {
  return (
    <span
      className={cn(
        "relative inline-flex items-center justify-center rounded-full shrink-0",
        "w-[18px] h-[18px]",
        status === "done" && "bg-riskBg-green",
        status === "active" && "bg-cta-700 al-pulse-ring",
        status === "pending" && "bg-muted",
        className,
      )}
    >
      {status === "done" && <Check draw={drawCheck} />}
      {status === "active" && <span className="w-[7px] h-[7px] rounded-full bg-white" />}
      {status === "pending" && <span className="w-[5px] h-[5px] rounded-full bg-ink-400" />}
    </span>
  );
}

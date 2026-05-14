import type { components } from "@/api/openapi";
import {
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { formatPii } from "@/lib/formatPii";
import { cn } from "@/lib/utils";

import { ComparisonGrid } from "./ComparisonGrid";
import { clauseTitle } from "./dimensionLabels";

type ClauseCard = components["schemas"]["ClauseCard"];
type Severity = "red" | "amber";

const BADGE_LABEL: Record<Severity, string> = {
  red: "판례상 위험",
  amber: "표준과 상이",
};

const BADGE_TONE: Record<Severity, string> = {
  red: "bg-risk-red/5 text-risk-red border-risk-red/20",
  amber: "bg-risk-amber/5 text-risk-amber border-risk-amber/20",
};

const BADGE_DOT: Record<Severity, string> = {
  red: "bg-risk-red",
  amber: "bg-risk-amber",
};

type Props = {
  clause: ClauseCard;
  onHover: (id: string | null) => void;
};

export function RiskCard({ clause, onHover }: Props) {
  const severity = clause.severity as Severity;
  const title = clauseTitle(clause.dimension_keys);
  return (
    <AccordionItem
      value={clause.id}
      data-testid={`risk-card-${clause.id}`}
      onMouseEnter={() => onHover(clause.id)}
      onMouseLeave={() => onHover(null)}
      className={cn(
        "group bg-white border border-ink-100 rounded-[12px] overflow-hidden",
        "transition-all duration-200 ease-[cubic-bezier(0.22,1,0.36,1)]",
        "hover:-translate-y-0.5 hover:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.16)] hover:border-ink-200",
        "data-[state=open]:border-ink-300 data-[state=open]:shadow-[0_12px_32px_-16px_rgba(15,23,42,0.14)]",
      )}
    >
      <AccordionTrigger className="px-[18px] py-4 flex items-start gap-3.5">
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full px-2.5 py-[3px] text-[11.5px] font-semibold border flex-shrink-0",
            BADGE_TONE[severity],
          )}
        >
          <span
            className={cn(
              "w-[5px] h-[5px] rounded-full",
              BADGE_DOT[severity],
            )}
          />
          {BADGE_LABEL[severity]}
        </span>
        <div className="flex-1 min-w-0 text-left">
          {title && (
            <span className="text-[14.5px] font-bold text-ink-900 -tracking-[0.015em]">
              {title}
            </span>
          )}
          <p
            className={cn(
              "text-[13px] text-ink-500 leading-[1.55] break-keep",
              title && "mt-0.5",
            )}
          >
            {formatPii(clause.summary)}
          </p>
        </div>
      </AccordionTrigger>
      <AccordionContent className="border-t border-ink-100 px-[18px] py-5 bg-paper">
        <ComparisonGrid clause={clause} />
      </AccordionContent>
    </AccordionItem>
  );
}

import type { components } from "@/api/openapi";
import {
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { formatPii } from "@/lib/formatPii";
import { cn } from "@/lib/utils";

import { ComparisonGrid } from "./ComparisonGrid";

type ClauseCard = components["schemas"]["ClauseCard"];
type Severity = "red" | "amber";

const BADGE_LABEL: Record<Severity, string> = {
  red: "판례상 위험",
  amber: "표준과 상이",
};

const BADGE_VARIANT: Record<Severity, "riskRed" | "riskAmber"> = {
  red: "riskRed",
  amber: "riskAmber",
};

type Props = {
  clause: ClauseCard;
  onHover: (id: string | null) => void;
};

export function RiskCard({ clause, onHover }: Props) {
  const severity = clause.severity as Severity;
  return (
    <AccordionItem
      value={clause.id}
      data-testid={`risk-card-${clause.id}`}
      onMouseEnter={() => onHover(clause.id)}
      onMouseLeave={() => onHover(null)}
      className={cn(
        "group bg-white border border-slate-200 rounded-lg shadow-card hover:shadow-cardHover transition-shadow",
        severity === "red"
          ? "data-[state=open]:border-red-300"
          : "data-[state=open]:border-amber-300",
      )}
    >
      <AccordionTrigger className="px-5 py-4 flex items-start gap-3">
        <Badge variant={BADGE_VARIANT[severity]}>{BADGE_LABEL[severity]}</Badge>
        <div className="flex-1 min-w-0 text-left">
          <span className="font-semibold text-slate-900">
            제{clause.clause_order}조
          </span>
          <p className="text-sm text-slate-500 mt-1">{formatPii(clause.summary)}</p>
        </div>
      </AccordionTrigger>
      <AccordionContent className="border-t border-slate-100 px-5 py-5">
        <ComparisonGrid clause={clause} />
      </AccordionContent>
    </AccordionItem>
  );
}

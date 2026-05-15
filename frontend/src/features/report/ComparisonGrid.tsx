import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";

import { ComparisonRow } from "./ComparisonRow";
import { clauseTitle } from "./dimensionLabels";

type ClauseCard = components["schemas"]["ClauseCard"];

function MyQuoteBlock({
  quote,
  clauseLabel,
}: {
  quote: string;
  clauseLabel: string;
}) {
  return (
    <div data-testid="my-quote-block">
      <div className="text-xs font-semibold text-ink-700 mb-2">
        내 계약 — {clauseLabel}
      </div>
      <blockquote className="border-l-2 border-slate-300 pl-3 text-sm text-ink-700 leading-6 italic">
        "{quote}"
      </blockquote>
    </div>
  );
}

export function ComparisonGrid({ clause }: { clause: ClauseCard }) {
  const { standard, precedent, stat } = clause.comparisons;
  const label = clauseTitle(clause.dimension_keys) || "본 조항";
  return (
    <div data-testid={`comparison-grid-${clause.id}`} className="space-y-4">
      <MyQuoteBlock
        quote={formatPii(clause.source_text)}
        clauseLabel={label}
      />
      <ComparisonRow kind="standard" severity="green" label="표준 대비" cell={standard} />
      <ComparisonRow kind="stat" severity="amber" label="시장 통계 대비" cell={stat} />
      <ComparisonRow kind="precedent" severity="red" label="판례 대비" cell={precedent} />
    </div>
  );
}

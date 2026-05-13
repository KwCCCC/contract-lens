import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";

import { ComparisonRow } from "./ComparisonRow";
import { LawyerLinkCta } from "./LawyerLinkCta";

type ClauseCard = components["schemas"]["ClauseCard"];

function MyQuoteBlock({
  quote,
  commentary,
}: {
  quote: string;
  commentary: string;
}) {
  return (
    <div
      data-testid="my-quote-block"
      className="rounded-md border border-slate-200 bg-white p-4"
    >
      <div className="text-xs font-semibold text-slate-500 mb-1">내 계약 본문</div>
      <blockquote className="text-sm text-slate-900 leading-6 border-l-2 border-slate-300 pl-3">
        {quote}
      </blockquote>
      {commentary && (
        <p className="mt-2 text-xs text-slate-600 leading-5">{commentary}</p>
      )}
    </div>
  );
}

export function ComparisonGrid({ clause }: { clause: ClauseCard }) {
  const { standard, precedent, stat } = clause.comparisons;
  const showLawyerCta = clause.severity === "red" || clause.severity === "amber";

  return (
    <div
      data-testid={`comparison-grid-${clause.id}`}
      className="space-y-4"
    >
      <MyQuoteBlock
        quote={formatPii(clause.source_text)}
        commentary={formatPii(clause.commentary_text)}
      />

      <ComparisonRow
        kind="standard"
        severity="green"
        label="표준 대비"
        cell={standard}
      />
      <ComparisonRow
        kind="precedent"
        severity="red"
        label="판례 대비"
        cell={precedent}
      />
      <ComparisonRow kind="stat" severity="amber" label="시장 통계 대비" cell={stat} />

      {showLawyerCta && <LawyerLinkCta dimensionKeys={clause.dimension_keys} />}
    </div>
  );
}

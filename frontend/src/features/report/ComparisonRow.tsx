import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";

import { DistributionBar } from "./DistributionBar";
import { SimilarCasesList } from "./SimilarCasesList";

type StandardCell = components["schemas"]["StandardCell"];
type PrecedentCell = components["schemas"]["PrecedentCell"];
type StatCell = components["schemas"]["StatCell"];
type Cell = StandardCell | PrecedentCell | StatCell;

type RowKind = "standard" | "precedent" | "stat";

function isAllowedSourceHost(url: string | null | undefined): boolean {
  if (!url) return false;
  try {
    const u = new URL(url);
    const host = u.hostname.toLowerCase();
    return host.endsWith(".go.kr") || host.endsWith(".or.kr");
  } catch {
    return false;
  }
}

function sourceLabel(kind: RowKind, cell: Cell): string {
  if (kind === "precedent" && "court" in cell && cell.court) {
    const pc = cell as PrecedentCell;
    return `${pc.court}${pc.case_number ? ` ${pc.case_number}` : ""}`;
  }
  if (kind === "stat" && "value_label" in cell && cell.value_label) {
    const sc = cell as StatCell;
    return `${sc.value_label}${sc.year ? ` (${sc.year})` : ""}`;
  }
  if (kind === "standard" && "source_title" in cell && cell.source_title) {
    return cell.source_title;
  }
  return "원문 확인";
}

type Props = {
  kind: RowKind;
  label: string;
  cell: Cell;
};

const BOX_CLASS: Record<RowKind, string> = {
  standard: "rounded-md p-4 border bg-emerald-50 border-emerald-200",
  stat: "rounded-md p-4 border bg-amber-50 border-amber-200",
  precedent: "rounded-md p-4 border bg-red-50 border-red-200",
};

const DOT_CLASS: Record<RowKind, string> = {
  standard: "w-1.5 h-1.5 rounded-full bg-risk-green",
  stat: "w-1.5 h-1.5 rounded-full bg-risk-amber",
  precedent: "w-1.5 h-1.5 rounded-full bg-risk-red",
};

const HEADER_CLASS: Record<RowKind, string> = {
  standard: "flex items-center gap-2 text-xs font-semibold text-risk-green",
  stat: "flex items-center gap-2 text-xs font-semibold text-risk-amber",
  precedent: "flex items-center gap-2 text-xs font-semibold text-risk-red",
};

export function ComparisonRow({ kind, label, cell }: Props) {
  const testid = `comparison-row-${kind}`;

  const bodyText = cell.diff_text || cell.reason || null;
  const distribution =
    kind === "stat" && "distribution" in cell ? cell.distribution : null;
  const metaNote =
    kind === "stat" && "meta_note" in cell ? cell.meta_note : null;
  const similarCases =
    kind === "precedent" && "similar_cases" in cell ? cell.similar_cases : null;

  const showLink = isAllowedSourceHost(cell.source_url);

  return (
    <div
      data-testid={testid}
      data-relevant={cell.relevant ? "true" : "false"}
      className={BOX_CLASS[kind]}
    >
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className={HEADER_CLASS[kind]}>
          <span className={DOT_CLASS[kind]} />
          {label}
        </div>
        {showLink && cell.source_url && (
          <a
            href={cell.source_url}
            target="_blank"
            rel="noreferrer noopener"
            data-testid={`${testid}-source`}
            className="text-xs text-ink-500 inline-flex items-center gap-1 underline decoration-dotted underline-offset-[3px] hover:text-ink-700"
          >
            {sourceLabel(kind, cell)}
          </a>
        )}
      </div>
      {bodyText ? (
        <p className="text-sm text-ink-900 leading-6 break-keep">
          {formatPii(bodyText)}
        </p>
      ) : (
        <p className="text-sm text-ink-500 italic">자료 미가용</p>
      )}
      {distribution && distribution.length > 0 && (
        <DistributionBar points={distribution} />
      )}
      {metaNote && (
        <p className="text-xs text-ink-500 mt-2.5">{metaNote}</p>
      )}
      {similarCases && similarCases.length > 0 && (
        <SimilarCasesList cases={similarCases} />
      )}
    </div>
  );
}

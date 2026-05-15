import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";
import { cn } from "@/lib/utils";
import { DistributionBar } from "./DistributionBar";
import { SimilarCasesList } from "./SimilarCasesList";

type StandardCell = components["schemas"]["StandardCell"];
type PrecedentCell = components["schemas"]["PrecedentCell"];
type StatCell = components["schemas"]["StatCell"];
type Cell = StandardCell | PrecedentCell | StatCell;

type RowKind = "standard" | "precedent" | "stat";

const KIND_TONE: Record<
  RowKind,
  { bg: string; border: string; dot: string; text: string }
> = {
  standard: {
    bg: "bg-emerald-50",
    border: "border-emerald-200",
    dot: "bg-risk-green",
    text: "text-risk-green",
  },
  stat: {
    bg: "bg-amber-50",
    border: "border-amber-200",
    dot: "bg-risk-amber",
    text: "text-risk-amber",
  },
  precedent: {
    bg: "bg-red-50",
    border: "border-red-200",
    dot: "bg-risk-red",
    text: "text-risk-red",
  },
};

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

export function ComparisonRow({ kind, label, cell }: Props) {
  const tone = KIND_TONE[kind];
  const testid = `comparison-row-${kind}`;

  const bodyText = cell.diff_text || cell.reason || null;
  const distribution =
    kind === "stat" && "distribution" in cell ? cell.distribution : null;
  const metaNote =
    kind === "stat" && "meta_note" in cell ? cell.meta_note : null;
  const similarCases =
    kind === "precedent" && "similar_cases" in cell ? cell.similar_cases : null;

  const hasContent = Boolean(
    bodyText || (distribution && distribution.length > 0) || (similarCases && similarCases.length > 0),
  );

  if (!hasContent) {
    return (
      <div
        data-testid={testid}
        data-relevant="false"
        className="rounded-md px-4 py-3.5 border bg-ink-50 border-ink-100"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-ink-500 mb-1">
          <span className="w-1.5 h-1.5 rounded-full bg-ink-300" />
          {label}
        </div>
        <p className="text-sm text-ink-500 italic">자료 미가용</p>
      </div>
    );
  }

  const showLink = isAllowedSourceHost(cell.source_url);

  return (
    <div
      data-testid={testid}
      data-relevant={cell.relevant ? "true" : "false"}
      className={cn("rounded-md p-4 border", tone.bg, tone.border)}
    >
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className={cn("flex items-center gap-2 text-xs font-semibold", tone.text)}>
          <span className={cn("w-1.5 h-1.5 rounded-full", tone.dot)} />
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
      {bodyText && (
        <p className="text-sm text-ink-900 leading-6 break-keep">
          {formatPii(bodyText)}
        </p>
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

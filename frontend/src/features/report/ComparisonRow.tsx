import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";
import { cn } from "@/lib/utils";

type StandardCell = components["schemas"]["StandardCell"];
type PrecedentCell = components["schemas"]["PrecedentCell"];
type StatCell = components["schemas"]["StatCell"];
type Cell = StandardCell | PrecedentCell | StatCell;

type RowSeverity = "red" | "amber" | "green";
type RowKind = "standard" | "precedent" | "stat";

const ROW_TONE: Record<
  RowSeverity,
  { bg: string; border: string; dot: string; text: string }
> = {
  red: {
    bg: "bg-risk-red/5",
    border: "border-risk-red/20",
    dot: "bg-risk-red",
    text: "text-risk-red",
  },
  amber: {
    bg: "bg-risk-amber/5",
    border: "border-risk-amber/20",
    dot: "bg-risk-amber",
    text: "text-risk-amber",
  },
  green: {
    bg: "bg-risk-green/5",
    border: "border-risk-green/20",
    dot: "bg-risk-green",
    text: "text-risk-green",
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

function sourceLabel(cell: Cell): string {
  if ("court" in cell && cell.court) {
    return `${cell.court}${cell.case_number ? ` ${cell.case_number}` : ""}`;
  }
  if ("value_label" in cell && cell.value_label) {
    return `${cell.value_label}${cell.year ? ` (${cell.year})` : ""}`;
  }
  if ("source_title" in cell && cell.source_title) return cell.source_title;
  return "원문 확인";
}

type Props = {
  kind: RowKind;
  severity: RowSeverity;
  label: string;
  cell: Cell;
};

export function ComparisonRow({ kind, severity, label, cell }: Props) {
  const tone = ROW_TONE[severity];
  const testid = `comparison-row-${kind}`;

  if (!cell.relevant) {
    return (
      <div
        data-testid={testid}
        data-relevant="false"
        className="rounded-[10px] px-4 py-3.5 border bg-ink-50 border-ink-100"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-ink-500 mb-1">
          <span className="w-1.5 h-1.5 rounded-full bg-ink-300" />
          {label}
        </div>
        <p className="text-sm text-ink-500 italic">
          {cell.reason ?? "자료 미가용"}
        </p>
      </div>
    );
  }

  const showLink = isAllowedSourceHost(cell.source_url);

  return (
    <div
      data-testid={testid}
      data-relevant="true"
      className={cn("rounded-[10px] px-4 py-3.5 border", tone.bg, tone.border)}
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
            className="text-[11.5px] text-ink-400 inline-flex items-center gap-1 underline decoration-dotted underline-offset-[3px] hover:text-ink-700"
          >
            {sourceLabel(cell)}
          </a>
        )}
      </div>
      {cell.diff_text && (
        <div className="text-sm text-ink-900 leading-[1.7] break-keep">
          {formatPii(cell.diff_text)}
        </div>
      )}
    </div>
  );
}

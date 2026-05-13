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
  red: { bg: "bg-red-50/50", border: "border-red-100", dot: "bg-red-600", text: "text-red-700" },
  amber: {
    bg: "bg-amber-50/50",
    border: "border-amber-100",
    dot: "bg-amber-500",
    text: "text-amber-700",
  },
  green: {
    bg: "bg-emerald-50/50",
    border: "border-emerald-100",
    dot: "bg-emerald-600",
    text: "text-emerald-700",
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
        className="rounded-md p-4 border bg-slate-50 border-slate-200"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 mb-1">
          <span className="w-1.5 h-1.5 rounded-full bg-slate-400" />
          {label}
        </div>
        <p className="text-sm text-slate-500 italic">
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
            className="text-xs text-slate-500 inline-flex items-center gap-1 underline decoration-dotted underline-offset-2 hover:text-blue-700"
          >
            {sourceLabel(cell)}
          </a>
        )}
      </div>
      {cell.diff_text && (
        <div className="text-sm text-slate-900 leading-6">{formatPii(cell.diff_text)}</div>
      )}
    </div>
  );
}

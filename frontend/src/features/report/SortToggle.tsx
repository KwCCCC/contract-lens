import { cn } from "@/lib/utils";

import type { SortMode } from "./sortClauseCards";

type Props = {
  mode: SortMode;
  onChange: (m: SortMode) => void;
};

export function SortToggle({ mode, onChange }: Props) {
  return (
    <div className="flex items-center gap-1.5 text-xs" data-testid="sort-toggle">
      <button
        type="button"
        data-testid="sort-severity"
        onClick={() => onChange("severity")}
        className={cn(
          "px-2.5 py-1 rounded-md",
          mode === "severity"
            ? "bg-slate-900 text-white"
            : "text-slate-700 hover:bg-slate-100",
        )}
      >
        위험순
      </button>
      <button
        type="button"
        data-testid="sort-clause-order"
        onClick={() => onChange("clause_order")}
        className={cn(
          "px-2.5 py-1 rounded-md",
          mode === "clause_order"
            ? "bg-slate-900 text-white"
            : "text-slate-700 hover:bg-slate-100",
        )}
      >
        조항순
      </button>
    </div>
  );
}

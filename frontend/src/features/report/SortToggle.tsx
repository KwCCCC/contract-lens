import { cn } from "@/lib/utils";

import type { SortMode } from "./sortClauseCards";

type Props = {
  mode: SortMode;
  onChange: (m: SortMode) => void;
};

const BTN_BASE =
  "px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all duration-150";

export function SortToggle({ mode, onChange }: Props) {
  return (
    <div
      className="inline-flex bg-ink-50 rounded-full p-[3px] gap-[2px]"
      data-testid="sort-toggle"
    >
      <button
        type="button"
        data-testid="sort-severity"
        onClick={() => onChange("severity")}
        className={cn(
          BTN_BASE,
          mode === "severity"
            ? "bg-ink-900 text-white"
            : "bg-transparent text-ink-500 hover:text-ink-900",
        )}
      >
        위험순
      </button>
      <button
        type="button"
        data-testid="sort-clause-order"
        onClick={() => onChange("clause_order")}
        className={cn(
          BTN_BASE,
          mode === "clause_order"
            ? "bg-ink-900 text-white"
            : "bg-transparent text-ink-500 hover:text-ink-900",
        )}
      >
        조항순
      </button>
    </div>
  );
}

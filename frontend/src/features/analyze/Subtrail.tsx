export interface SubtrailItem {
  label: string;
  meta?: string;
  status: "done" | "running" | "pending";
}

function ItemIcon({ status }: { status: SubtrailItem["status"] }) {
  if (status === "done") {
    return (
      <span className="inline-flex items-center justify-center w-[14px] h-[14px] rounded-full bg-riskBg-green shrink-0">
        <svg viewBox="0 0 12 12" className="w-2 h-2" aria-hidden="true">
          <path
            d="M2.5 6.3 L5 8.8 L9.5 3.5"
            stroke="hsl(var(--risk-green))"
            strokeWidth="1.9"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
    );
  }
  if (status === "running") {
    return (
      <span className="relative inline-flex items-center justify-center w-[14px] h-[14px] rounded-full bg-cta-700/10 al-pulse-ring shrink-0">
        <span className="w-1 h-1 rounded-full bg-cta-700" />
      </span>
    );
  }
  return <span className="inline-flex w-[14px] h-[14px] rounded-full bg-muted shrink-0" />;
}

export function Subtrail({ items }: { items: SubtrailItem[] }) {
  return (
    <ul className="m-0 p-0 list-none">
      {items.map((it, i) => (
        <li key={i} className="flex items-center gap-2 py-1 text-[11.5px] text-ink-700">
          <ItemIcon status={it.status} />
          <span className="flex-1">{it.label}</span>
          {it.meta && <span className="text-ink-500 num-mono">{it.meta}</span>}
        </li>
      ))}
    </ul>
  );
}

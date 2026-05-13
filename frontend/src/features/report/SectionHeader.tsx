import type { ReactNode } from "react";

type Props = {
  title: string;
  children?: ReactNode;
};

export function SectionHeader({ title, children }: Props) {
  return (
    <div className="flex items-center justify-between mb-3 min-h-[32px]">
      <h2 className="text-sm font-bold text-ink-900 -tracking-[0.005em]">
        {title}
      </h2>
      {children && (
        <div className="flex items-center gap-2 text-ink-500 text-xs">
          {children}
        </div>
      )}
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";

import type { components } from "@/api/openapi";
import { Accordion } from "@/components/ui/accordion";

import { RiskCard } from "./RiskCard";
import { SortToggle } from "./SortToggle";
import { type SortMode, sortClauseCards } from "./sortClauseCards";

type ClauseCard = components["schemas"]["ClauseCard"];

type Props = {
  clauses: ClauseCard[];
  onActiveClauseChange?: (id: string | null) => void;
  onPageJump?: (page: number) => void;
};

export function RiskList({
  clauses,
  onActiveClauseChange,
  onPageJump,
}: Props) {
  const [openId, setOpenId] = useState<string | null>(null);
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [sortMode, setSortMode] = useState<SortMode>("severity");

  const visibleClauses = useMemo(
    () => clauses.filter((c) => c.severity === "red" || c.severity === "amber"),
    [clauses],
  );
  const sorted = useMemo(
    () => sortClauseCards(visibleClauses, sortMode),
    [visibleClauses, sortMode],
  );

  useEffect(() => {
    onActiveClauseChange?.(openId ?? hoverId);
  }, [openId, hoverId, onActiveClauseChange]);

  const handleSortChange = (m: SortMode) => {
    setSortMode(m);
    setOpenId(null);
    setHoverId(null);
  };

  const handleOpenChange = (value: string) => {
    const nextOpen = value || null;
    setOpenId(nextOpen);
    if (nextOpen) {
      const clause = clauses.find((c) => c.id === nextOpen);
      if (clause) onPageJump?.(clause.page);
    }
  };

  if (sorted.length === 0) {
    return (
      <div
        data-testid="risk-list-empty"
        className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-6 text-center"
      >
        <p className="text-sm text-emerald-700 font-semibold">
          표준에 부합하는 계약입니다.
        </p>
        <p className="text-xs text-slate-500 mt-1">
          red / amber 카드 없음 — 위반 의심 조항이 검출되지 않았습니다.
        </p>
      </div>
    );
  }

  return (
    <div data-testid="risk-list">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-slate-700 uppercase tracking-wider">
          조항별 분석 결과
        </h2>
        <SortToggle mode={sortMode} onChange={handleSortChange} />
      </div>
      <Accordion
        type="single"
        collapsible
        value={openId ?? ""}
        onValueChange={handleOpenChange}
      >
        <ul className="space-y-2.5">
          {sorted.map((clause) => (
            <li key={clause.id}>
              <RiskCard clause={clause} onHover={setHoverId} />
            </li>
          ))}
        </ul>
      </Accordion>
    </div>
  );
}

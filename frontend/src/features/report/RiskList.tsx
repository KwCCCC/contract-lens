import { useEffect, useMemo, useState } from "react";

import type { components } from "@/api/openapi";
import { Accordion } from "@/components/ui/accordion";

import { RiskCard } from "./RiskCard";
import { SectionHeader } from "./SectionHeader";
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
      <div data-testid="risk-list">
        <SectionHeader title="계약서 분석 정보" />
        <div
          data-testid="risk-list-empty"
          className="rounded-[12px] border border-risk-green/20 bg-risk-green/5 p-6 text-center"
        >
          <p className="text-sm text-risk-green font-semibold">
            표준에 부합하는 계약입니다.
          </p>
          <p className="text-xs text-ink-500 mt-1">
            위반 의심·검토 권장 항목이 검출되지 않았습니다.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="risk-list">
      <SectionHeader title="계약서 분석 정보">
        <SortToggle mode={sortMode} onChange={handleSortChange} />
      </SectionHeader>
      <Accordion
        type="single"
        collapsible
        value={openId ?? ""}
        onValueChange={handleOpenChange}
      >
        <ul className="flex flex-col gap-[10px]">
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

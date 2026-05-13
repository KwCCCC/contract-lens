import { useEffect, useRef } from "react";
import type { Dispatch } from "react";

import { STAGE_LABEL_FALLBACK } from "@/i18n/stage-labels";

import type { AnalyzeEvent, AnalyzeState, JobStage, ProgressItem } from "./state";

export const TIER1_TOTAL_SECONDS = 15;
export const TICK_INTERVAL_MS = 100;

export const STAGE_PROPORTION: Record<JobStage, number> = {
  queued: 0.025,
  format_conversion: 0.04,
  validate_post_conversion: 0.02,
  parsing: 0.22,
  extracting: 0.15,
  classifying: 0.06,
  retrieving: 0.35,
  comparing: 0.12,
  assembling: 0.015,
  done: 0,
};

const STAGE_ORDER: readonly JobStage[] = [
  "queued",
  "format_conversion",
  "validate_post_conversion",
  "parsing",
  "extracting",
  "classifying",
  "retrieving",
  "comparing",
  "assembling",
];

interface Clause {
  id: string;
  clause_order: number;
  page: number;
}

function isClause(value: unknown): value is Clause {
  if (typeof value !== "object" || value === null) return false;
  const c = value as Record<string, unknown>;
  return typeof c.id === "string" && typeof c.clause_order === "number" && typeof c.page === "number";
}

function naturalCompare(a: string, b: string): number {
  return a.localeCompare(b, undefined, { numeric: true });
}

function computeCumulative(totalMs: number): Record<JobStage, number> {
  let acc = 0;
  const result = {} as Record<JobStage, number>;
  for (const s of STAGE_ORDER) {
    acc += STAGE_PROPORTION[s] * totalMs;
    result[s] = acc;
  }
  result.done = acc;
  return result;
}

function stageAtMs(elapsedMs: number, stageEndMs: Record<JobStage, number>): JobStage {
  for (const s of STAGE_ORDER) {
    if (elapsedMs < stageEndMs[s]) return s;
  }
  return "assembling";
}

export function useTierOneFakeStream(state: AnalyzeState, dispatch: Dispatch<AnalyzeEvent>): void {
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const reportId = state.status === "tier1_fake" ? state.reportId : null;
  const rawClausesRef = useRef<unknown[]>([]);
  if (state.status === "tier1_fake") {
    rawClausesRef.current = state.reportInline.clauses ?? [];
  }

  useEffect(() => {
    if (reportId === null) return;

    const totalMs = TIER1_TOTAL_SECONDS * 1000;
    const stageEndMs = computeCumulative(totalMs);
    const rawClauses = rawClausesRef.current;
    const sortedClauses: Clause[] = rawClauses
      .filter(isClause)
      .map((c) => ({ id: c.id, clause_order: c.clause_order, page: c.page }))
      .sort((a, b) => a.page - b.page || naturalCompare(a.id, b.id));
    const totalItems = sortedClauses.length;

    const labelFor = (c: Clause): string => `제${c.clause_order}조`;

    let elapsedMs = 0;
    let currentStage: JobStage = "queued";

    intervalRef.current = setInterval(() => {
      elapsedMs += TICK_INTERVAL_MS;

      if (elapsedMs >= totalMs) {
        dispatch({ type: "TIER1_FAKE_DONE" });
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
          intervalRef.current = null;
        }
        return;
      }

      const nextStage = stageAtMs(elapsedMs, stageEndMs);
      if (nextStage !== currentStage) {
        currentStage = nextStage;
        dispatch({
          type: "TIER1_FAKE_TICK",
          stage: nextStage,
          stageLabel: STAGE_LABEL_FALLBACK[nextStage],
        });
      }

      if (currentStage === "retrieving") {
        if (totalItems === 0) return;
        const stageStart = stageEndMs.classifying;
        const stageMs = stageEndMs.retrieving - stageStart;
        const stageProgress = (elapsedMs - stageStart) / stageMs;
        const itemsDone = Math.floor(stageProgress * totalItems);
        const currentIdx = Math.min(itemsDone, totalItems - 1);
        const prevIdx = currentIdx > 0 ? currentIdx - 1 : null;

        if (prevIdx !== null) {
          const prev = sortedClauses[prevIdx]!;
          const item: ProgressItem = { id: prev.id, label: labelFor(prev), status: "done" };
          dispatch({
            type: "TIER1_FAKE_TICK",
            stage: "retrieving",
            stageLabel: STAGE_LABEL_FALLBACK.retrieving,
            item,
            itemsDone,
            itemsTotal: totalItems,
          });
        }
        const cur = sortedClauses[currentIdx]!;
        const item: ProgressItem = { id: cur.id, label: labelFor(cur), status: "running" };
        dispatch({
          type: "TIER1_FAKE_TICK",
          stage: "retrieving",
          stageLabel: STAGE_LABEL_FALLBACK.retrieving,
          item,
          itemsDone,
          itemsTotal: totalItems,
        });
      }
    }, TICK_INTERVAL_MS);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [reportId, dispatch]);
}

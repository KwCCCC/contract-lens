import { Fragment, useEffect, useRef, type ReactNode } from "react";

import type { components } from "@/api/openapi";
import { formatPii } from "@/lib/formatPii";

import { ClauseMetadataBadges } from "./ClauseMetadataBadges";

type ClauseCard = components["schemas"]["ClauseCard"];
type Paragraph = components["schemas"]["Paragraph"];

const SEVERITY_MARK_CLASS: Record<"red" | "amber" | "green", string> = {
  red: "bg-red-50 text-red-700 font-semibold px-1 rounded",
  amber: "bg-amber-50 text-amber-700 font-semibold px-1 rounded",
  green: "bg-emerald-50 text-emerald-700 font-semibold px-1 rounded",
};

function clauseLabel(c: ClauseCard): string {
  if (c.summary) return formatPii(c.summary);
  return `제${c.clause_order}조`;
}

function renderParagraphWithMarks(p: Paragraph): ReactNode {
  const text = formatPii(p.text);
  if (!p.marks || p.marks.length === 0) return text;
  type Span = { start: number; end: number; severity: "red" | "amber" | "green" };
  const spans: Span[] = [];
  for (const m of p.marks) {
    if (!m.text_span) continue;
    const span = formatPii(m.text_span);
    const idx = text.indexOf(span);
    if (idx < 0) continue;
    spans.push({ start: idx, end: idx + span.length, severity: m.severity });
  }
  if (spans.length === 0) return text;
  spans.sort((a, b) => a.start - b.start);
  const merged: Span[] = [];
  for (const s of spans) {
    const last = merged[merged.length - 1];
    if (last && s.start < last.end) continue;
    merged.push(s);
  }
  const out: ReactNode[] = [];
  let cursor = 0;
  merged.forEach((s, i) => {
    if (s.start > cursor) out.push(<Fragment key={`t${i}`}>{text.slice(cursor, s.start)}</Fragment>);
    out.push(
      <mark
        key={`m${i}`}
        data-severity={s.severity}
        className={SEVERITY_MARK_CLASS[s.severity]}
      >
        {text.slice(s.start, s.end)}
      </mark>,
    );
    cursor = s.end;
  });
  if (cursor < text.length) out.push(<Fragment key="t-tail">{text.slice(cursor)}</Fragment>);
  return out;
}

type Props = { clause: ClauseCard; activeClauseId: string | null };

export function AnchoredClause({ clause, activeClauseId }: Props) {
  const isActive = activeClauseId === clause.id;
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = ref.current;
    if (!root) return;
    const marks = root.querySelectorAll("mark");
    if (!isActive) {
      marks.forEach((m) => m.classList.remove("is-cued"));
      return;
    }
    marks.forEach((m) => {
      m.classList.remove("is-cued");
      void (m as HTMLElement).offsetWidth;
      m.classList.add("is-cued");
    });
  }, [isActive, clause.id]);

  return (
    <div ref={ref} className="mt-5 first:mt-0">
      <p className="font-semibold mb-2 text-ink-900">{clauseLabel(clause)}</p>
      {clause.paragraphs.map((p, i) => (
        <p
          key={i}
          className="clause-anchor"
          data-clause={clause.id}
          data-active={isActive ? "true" : "false"}
        >
          {renderParagraphWithMarks(p)}
        </p>
      ))}
      <ClauseMetadataBadges metadata={clause.metadata} />
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";

import type { components } from "@/api/openapi";

import { ClauseViewer } from "./ClauseViewer";
import { LawyerCTAPanel } from "./LawyerCTAPanel";
import { RiskList } from "./RiskList";
import { RiskSummaryLine } from "./RiskSummaryLine";

type ReportResponse = components["schemas"]["ReportResponse"];

const TIER_LABEL: Record<
  "low" | "medium" | "high",
  { text: string; dot: string; tone: string }
> = {
  low: {
    text: "표준 부합",
    dot: "bg-risk-green",
    tone: "text-risk-green",
  },
  medium: {
    text: "검토 권장",
    dot: "bg-risk-amber",
    tone: "text-risk-amber",
  },
  high: {
    text: "위법 의심",
    dot: "bg-risk-red",
    tone: "text-risk-red",
  },
};

function ReportHeader({ report }: { report: ReportResponse }) {
  const title = report.contract_type_label ?? "계약서 분석 결과";
  const tier = TIER_LABEL[report.risk_summary.level];
  const date = new Date(report.created_at).toLocaleDateString("ko-KR", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  return (
    <header data-testid="hero-summary" className="pb-8 mb-10">
      <div className="flex items-center justify-end mb-6">
        <span className={`inline-flex items-center gap-1.5 font-mono text-[10px] tracking-[0.2em] uppercase ${tier.tone}`}>
          <span className={`w-1.5 h-1.5 rounded-full ${tier.dot}`} />
          {tier.text}
        </span>
      </div>

      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <h1 className="text-[32px] sm:text-[40px] font-extrabold leading-[1.1] tracking-[-0.025em] text-ink-900">
          {title}
        </h1>
        <div className="font-mono text-[11px] text-ink-300 tracking-widest">
          {date.replace(/\./g, "·").replace(/\s/g, "")}
        </div>
      </div>

      <RiskSummaryLine summary={report.risk_summary} />
    </header>
  );
}

export function ReportLayout({ report }: { report: ReportResponse }) {
  const [activeClauseId, setActiveClauseId] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState<number>(
    () => report.clauses[0]?.page ?? 1,
  );

  useEffect(() => {
    if (report.clauses.length > 0) {
      setCurrentPage(report.clauses[0]!.page);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [report.id]);

  const totalPageCount = useMemo(
    () => Math.max(1, ...report.clauses.map((c) => c.page)),
    [report.clauses],
  );

  return (
    <div data-testid="report-layout">
      <ReportHeader report={report} />
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-x-8 gap-y-8">
        <aside className="lg:col-span-5">
          <div className="sticky top-20" data-testid="clause-viewer-sticky">
            <SectionLabel left="§01" right="원문" />
            <ClauseViewer
              clauses={report.clauses}
              activeClauseId={activeClauseId}
              currentPage={currentPage}
              onPageChange={setCurrentPage}
              totalPageCount={totalPageCount}
            />
          </div>
        </aside>
        <article className="lg:col-span-7 space-y-8">
          <div>
            <SectionLabel left="§02" right="차이 카드" />
            <RiskList
              clauses={report.clauses}
              onActiveClauseChange={setActiveClauseId}
              onPageJump={setCurrentPage}
            />
          </div>
          <LawyerCTAPanel riskSummary={report.risk_summary} />
        </article>
      </section>
    </div>
  );
}

function SectionLabel({ left, right }: { left: string; right: string }) {
  return (
    <div className="flex items-baseline gap-2 mb-4">
      <span className="text-[13px] font-semibold text-ink-900 tracking-[-0.005em]">
        {right}
      </span>
      <span className="font-mono text-[10px] tracking-[0.24em] text-ink-300 uppercase">
        {left}
      </span>
    </div>
  );
}

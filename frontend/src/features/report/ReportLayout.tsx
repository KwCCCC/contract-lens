import { useEffect, useMemo, useState } from "react";

import type { components } from "@/api/openapi";

import { ClauseViewer } from "./ClauseViewer";
import { LawyerCTAPanel } from "./LawyerCTAPanel";
import { RiskList } from "./RiskList";
import { RiskSummaryLine } from "./RiskSummaryLine";

type ReportResponse = components["schemas"]["ReportResponse"];

function HeroSummary({ report }: { report: ReportResponse }) {
  const title = report.contract_type_label ?? "계약서 분석 결과";
  return (
    <section data-testid="hero-summary" className="mb-5">
      <div className="text-xs font-semibold text-blue-700 uppercase tracking-wider mb-1.5">
        분석 완료
      </div>
      <h1 className="text-2xl font-extrabold text-slate-900">{title}</h1>
      <RiskSummaryLine summary={report.risk_summary} />
    </section>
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
      <HeroSummary report={report} />
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 mt-8">
        <aside className="lg:col-span-5">
          <div className="sticky top-20" data-testid="clause-viewer-sticky">
            <ClauseViewer
              clauses={report.clauses}
              activeClauseId={activeClauseId}
              currentPage={currentPage}
              onPageChange={setCurrentPage}
              totalPageCount={totalPageCount}
            />
          </div>
        </aside>
        <article className="lg:col-span-7">
          <RiskList
            clauses={report.clauses}
            onActiveClauseChange={setActiveClauseId}
            onPageJump={setCurrentPage}
          />
          <LawyerCTAPanel riskSummary={report.risk_summary} />
        </article>
      </section>
    </div>
  );
}

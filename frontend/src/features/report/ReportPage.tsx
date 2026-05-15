import { Loader2 } from "lucide-react";
import { useParams } from "react-router-dom";

import { ProblemError } from "@/api/problem";
import { useReport } from "@/api/queries";

import { InlineReportError } from "./InlineReportError";
import { ReportLayout } from "./ReportLayout";

function ReportPageSkeleton() {
  return (
    <div
      data-testid="page-report-skeleton"
      className="max-w-md mx-auto px-6 py-20 text-center"
    >
      <Loader2 className="w-8 h-8 text-blue-700 animate-spin mx-auto mb-3" />
      <div className="text-sm text-slate-700">리포트 불러오는 중...</div>
    </div>
  );
}

const NO_CLAUSES_ERROR = new ProblemError({
  type: "about:blank",
  title: "분석 가능한 조항이 없음",
  status: 422,
  code: "analysis_no_clauses",
  detail: "다른 계약서로 다시 시도해주세요.",
});

export function ReportPage() {
  const { reportId } = useParams<{ reportId: string }>();
  const { data: report, isLoading, error } = useReport(reportId ?? "");

  if (isLoading) {
    return (
      <section data-testid="page-report" data-state="loading">
        <ReportPageSkeleton />
      </section>
    );
  }
  if (error) {
    const problemError =
      error instanceof ProblemError
        ? error
        : new ProblemError({
            type: "about:blank",
            title: (error as Error)?.message || "오류",
            status: 500,
            code: "internal_error",
          });
    return (
      <section data-testid="page-report" data-state="error">
        <InlineReportError error={problemError} />
      </section>
    );
  }
  if (!report) {
    return (
      <section data-testid="page-report" data-state="empty">
        <InlineReportError error={NO_CLAUSES_ERROR} />
      </section>
    );
  }
  if (
    report.clauses.length === 0 &&
    (!report.risk_summary || report.risk_summary.total_clauses === 0)
  ) {
    return (
      <section data-testid="page-report" data-state="empty">
        <InlineReportError error={NO_CLAUSES_ERROR} />
      </section>
    );
  }
  return (
    <section data-testid="page-report" data-state="loaded">
      <div className="max-w-[1440px] mx-auto px-6 py-12 sm:py-16">
        <ReportLayout report={report} />
      </div>
    </section>
  );
}

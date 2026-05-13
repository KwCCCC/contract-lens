import { useEffect, useMemo, useState } from "react";

import type { components } from "@/api/openapi";

import { AdminCTAPanel } from "@/features/admin-actions/AdminCTAPanel";
import { ChatbotBubble } from "@/features/admin-actions/ChatbotBubble";
import { PaymentModal } from "@/features/admin-actions/PaymentModal";
import { usePaymentModal } from "@/features/admin-actions/usePaymentModal";

import { ClauseViewer } from "./ClauseViewer";
import { PageNav } from "./PageNav";
import { pageRange } from "./pageRange";
import { RiskList } from "./RiskList";
import { RiskSummaryLine } from "./RiskSummaryLine";
import { SectionHeader } from "./SectionHeader";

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
  const title = report.original_filename ?? "계약서 분석 결과";
  const tier = TIER_LABEL[report.risk_summary.level];
  const date = new Date(report.created_at).toLocaleDateString("ko-KR", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  const s = report.risk_summary;
  const subLine =
    s.red_count > 0
      ? `표준·통계·판례 대비 ${s.red_count + s.amber_count}개 차이가 검출되었습니다.`
      : s.amber_count > 0
        ? `위반 의심은 없으나, 표준과 차이가 있는 ${s.amber_count}개 조항을 확인하세요.`
        : "검출된 차이가 없습니다.";

  return (
    <header data-testid="hero-summary" className="pb-8 mb-10">
      <div className="flex items-start justify-between gap-6">
        <h1 className="text-[40px] font-extrabold leading-[1.12] -tracking-[0.028em] text-ink-900">
          {title}
        </h1>
        <div className="text-right flex-shrink-0 mt-1">
          <div className={`inline-flex items-center gap-2 text-[13px] font-bold ${tier.tone}`}>
            <span className={`w-[7px] h-[7px] rounded-full ${tier.dot}`} />
            {tier.text}
          </div>
          <div className="text-ink-400 text-[13px] mt-1.5">{date}</div>
        </div>
      </div>
      <p className="text-ink-500 text-base mt-2 max-w-[720px]">{subLine}</p>

      <div className="mt-9">
        <RiskSummaryLine summary={report.risk_summary} />
      </div>
    </header>
  );
}

export function ReportLayout({ report }: { report: ReportResponse }) {
  const [activeClauseId, setActiveClauseId] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState<number>(
    () => report.clauses[0]?.page ?? 1,
  );

  const { open, openPaymentModal, closePaymentModal } = usePaymentModal();

  useEffect(() => {
    if (report.clauses.length > 0) {
      setCurrentPage(report.clauses[0]!.page);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [report.id]);

  useEffect(() => {
    if (!activeClauseId) return;
    const active = report.clauses.find((c) => c.id === activeClauseId);
    if (active) setCurrentPage(active.page);
  }, [activeClauseId, report.clauses]);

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
            <SectionHeader title="계약서 원본 (발췌)">
              <PageNav
                currentPage={currentPage}
                prevPage={pageRange(report.clauses, currentPage).prev}
                nextPage={pageRange(report.clauses, currentPage).next}
                totalPageCount={totalPageCount}
                onChange={setCurrentPage}
              />
            </SectionHeader>
            <ClauseViewer
              clauses={report.clauses}
              activeClauseId={activeClauseId}
              currentPage={currentPage}
            />
          </div>
        </aside>
        <article className="lg:col-span-7 space-y-8">
          <RiskList
            clauses={report.clauses}
            onActiveClauseChange={setActiveClauseId}
            onPageJump={setCurrentPage}
          />
          <AdminCTAPanel report={report} onOpenPayment={openPaymentModal} />
        </article>
      </section>
      <ChatbotBubble mode="locked" onOpenPayment={openPaymentModal} />
      <PaymentModal open={open} onClose={closePaymentModal} />
    </div>
  );
}

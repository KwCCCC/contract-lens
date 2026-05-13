import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];

const KOREAN_BAR_URL = "https://www.koreanbar.or.kr/";

export function LawyerCTAPanel({ riskSummary }: { riskSummary: RiskSummary }) {
  if (!riskSummary.lawyer_cta) return null;
  const riskCount = riskSummary.red_count + riskSummary.amber_count;
  return (
    <div
      data-testid="lawyer-cta-panel"
      className="mt-6 bg-gradient-to-b from-slate-50 to-white border border-slate-200 rounded-lg p-5"
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="font-semibold text-slate-900">
            위험 조항 {riskCount}건 — 변호사 종합 검토 권장
          </h3>
          <p className="text-sm text-slate-500 mt-1">
            분석된 위험을 변호사가 확인하면 평균 검토료 30~50만 원 수준.
          </p>
        </div>
        <a
          href={KOREAN_BAR_URL}
          target="_blank"
          rel="noopener noreferrer"
          data-testid="lawyer-cta-link"
          className="shrink-0 inline-flex items-center gap-1.5 text-sm font-medium bg-blue-700 hover:bg-blue-600 text-white px-3.5 py-2 rounded-md"
        >
          변협 변호사 검색
        </a>
      </div>
    </div>
  );
}

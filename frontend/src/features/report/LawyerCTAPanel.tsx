import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];

const KOREAN_BAR_URL = "https://www.koreanbar.or.kr/";

function pickHeadline(s: RiskSummary): string {
  if (s.red_count > 0) {
    return `위반 의심 ${s.red_count}개 조항, 변호사 자문이 필요할 수 있어요`;
  }
  if (s.amber_count > 0) {
    return `검토 권장 ${s.amber_count}개 조항, 변호사 자문이 도움될 수 있어요`;
  }
  return "위험 조항 0건. 필요 시 추가 자문 안내";
}

export function LawyerCTAPanel({ riskSummary }: { riskSummary: RiskSummary }) {
  if (!riskSummary.lawyer_cta) return null;
  const headline = pickHeadline(riskSummary);
  return (
    <div
      data-testid="lawyer-cta-panel"
      className="mt-8 bg-ink-900 text-white rounded-[14px] px-7 py-6 flex items-center justify-between gap-6 flex-wrap"
    >
      <div>
        <h3 className="text-[19px] font-extrabold -tracking-[0.02em] leading-[1.3]">
          {headline}
        </h3>
        <p className="text-ink-300 text-[13.5px] mt-1.5">
          제휴 변호사 30분 상담 · 비용은 사전 안내
        </p>
      </div>
      <a
        href={KOREAN_BAR_URL}
        target="_blank"
        rel="noopener noreferrer"
        data-testid="lawyer-cta-link"
        className="bg-white text-ink-900 rounded-[8px] px-5 py-2.5 font-bold text-[13.5px] inline-flex items-center gap-2.5 flex-shrink-0"
      >
        변협 변호사 검색
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <path
            d="M5 12h14M13 5l7 7-7 7"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </a>
    </div>
  );
}

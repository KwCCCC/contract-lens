import { FileText } from "lucide-react";

import type { components } from "@/api/openapi";

import { countLaborWageRisks, hasLaborWageRisk } from "./dimensions";

type Props = {
  report: components["schemas"]["ReportResponse"];
  onOpenPayment: () => void;
};

const CHECKLIST = [
  "내용증명 표준 양식 (.hwp / .pdf)",
  "고용노동부 진정서 표준 양식 (.hwp / .pdf)",
  "4단계 절차 가이드 + 체크리스트",
  "SOLAR Q&A 도우미 (50 메시지)",
];

export function AdminCTAPanel({ report, onOpenPayment }: Props) {
  if (!hasLaborWageRisk(report)) return null;

  const count = countLaborWageRisks(report);

  return (
    <div
      data-testid="admin-cta-panel"
      className="mt-8 bg-white border-2 border-cta-500 rounded-lg shadow-card overflow-hidden"
    >
      <div className="h-1.5 bg-cta-500" />
      <div className="px-5 py-4 border-b border-slate-100 flex items-center gap-2">
        <FileText className="w-4 h-4 text-cta-600" />
        <span className="text-xs font-semibold text-cta-700 uppercase tracking-wider">
          행정 진정 지원
        </span>
      </div>
      <div className="p-5 flex flex-col md:flex-row gap-6">
        <div className="flex-1 min-w-0">
          <h2 className="text-base font-bold text-slate-900">
            임금체불 의심 {count}건 — 고용노동부 진정 도움 패키지
          </h2>
          <ul className="mt-3 space-y-1.5">
            {CHECKLIST.map((item) => (
              <li key={item} className="flex items-start gap-2 text-sm text-slate-700">
                <span className="mt-0.5 text-cta-500 font-semibold shrink-0">v</span>
                {item}
              </li>
            ))}
          </ul>
        </div>
        <div className="flex flex-col items-start md:items-end justify-between gap-4 shrink-0">
          <div className="text-right">
            <p className="text-xl font-extrabold text-slate-900">9,900원</p>
            <p className="text-xs text-slate-500">1회 결제</p>
          </div>
          <button
            type="button"
            onClick={onOpenPayment}
            className="px-5 py-2.5 rounded-md bg-cta-500 hover:bg-cta-600 text-white text-sm font-semibold transition-colors whitespace-nowrap"
          >
            패키지 받기
          </button>
        </div>
      </div>
      <div className="px-5 py-3 border-t border-slate-100 bg-slate-50">
        <p className="text-xs text-slate-500 leading-5">
          양식·절차 안내만 제공합니다. 진정서 본문 자동 작성·대행은 제공하지 않습니다 (행정사법 §35 / 변호사법 §109).
        </p>
      </div>
    </div>
  );
}

import { ArrowRight, Check } from "lucide-react";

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

const NOISE_BG =
  "radial-gradient(rgba(255,255,255,0.018) 1px, transparent 1px) 0 0 / 6px 6px, #15203A";

// 행정 진정 패키지 전용 accent — cta-500(파란색) 대신 amber
// (다른 곳의 cta-500 토큰을 건드리지 않기 위해 컴포넌트-스코프 arbitrary value 사용)
const AMBER_500 = "#F59E0B";
const AMBER_600 = "#D97706";

export function AdminCTAPanel({ report, onOpenPayment }: Props) {
  if (!hasLaborWageRisk(report)) return null;

  const count = countLaborWageRisks(report);

  return (
    <div
      data-testid="admin-cta-panel"
      className="mt-8 grid grid-cols-1 md:grid-cols-[300px_1fr] rounded-[14px] overflow-hidden border border-slate-200 shadow-[0_1px_0_rgba(15,23,42,0.04),_0_8px_24px_-16px_rgba(15,23,42,0.16)]"
    >
      {/* 좌측 — ink-800 + noise speckle */}
      <div
        className="relative text-white px-[26px] pt-[28px] pb-[26px] flex flex-col gap-[22px]"
        style={{ background: NOISE_BG }}
      >
        {/* NEXT STEP label (28px height reserve — price/CTA 정렬용) */}
        <div className="flex items-center gap-2 min-h-[28px] self-start">
          <span
            aria-hidden
            className="w-1.5 h-1.5 rounded-full"
            style={{ background: AMBER_500 }}
          />
          <span className="font-mono text-[10.5px] font-semibold tracking-[0.18em] uppercase text-white/60">
            NEXT STEP
          </span>
        </div>

        {/* lede = eyebrow + main 헤드라인 */}
        <div className="flex flex-col gap-2">
          <p className="text-[13px] font-medium leading-[1.4] text-white/55 break-keep">
            임금체불 의심{" "}
            <span
              className="font-bold tabular-nums"
              style={{ color: AMBER_500 }}
            >
              {count}
            </span>
            건이 확인되었습니다
          </p>
          <h3 className="text-[20px] font-extrabold leading-[1.35] -tracking-[0.014em] text-white break-keep">
            <span className="text-white/95">고용노동부</span> 진정 도움 패키지
          </h3>
        </div>

        {/* hairline divider */}
        <div className="h-px bg-gradient-to-r from-white/15 to-transparent" />

        {/* 가격 hero-level */}
        <div className="flex items-baseline gap-1">
          <span className="text-[32px] font-extrabold -tracking-[0.022em] tabular-nums leading-none">
            9,900
          </span>
          <span className="ml-0.5 text-[15px] font-semibold text-white/80">원</span>
          <span className="ml-2.5 text-[11.5px] text-white/45">· 1회 결제</span>
        </div>

        {/* CTA */}
        <button
          type="button"
          onClick={onOpenPayment}
          className="group bg-white text-ink-900 text-sm font-bold px-[18px] py-3 rounded-[9px] inline-flex items-center justify-between gap-1.5 whitespace-nowrap shadow-[0_1px_0_rgba(15,23,42,0.18)] hover:-translate-y-px hover:shadow-[0_6px_14px_-8px_rgba(15,23,42,0.55)] transition-[transform,box-shadow] duration-150"
        >
          패키지 받기
          <ArrowRight className="w-[15px] h-[15px] transition-transform duration-200 group-hover:translate-x-0.5" />
        </button>
      </div>

      {/* 우측 — white + intro + 체크리스트 + 면책 */}
      <div className="bg-white px-6 pt-7 pb-6 flex flex-col gap-3.5">
        <p className="text-[13.5px] leading-[1.55] text-ink-500 break-keep">
          이 가격으로 받을 수 있는{" "}
          <strong className="font-bold text-ink-900">자료 4종</strong>입니다.
        </p>
        <ul className="flex flex-col gap-2.5 m-0 p-0 list-none">
          {CHECKLIST.map((item) => (
            <li
              key={item}
              className="flex items-start gap-[11px] text-[13.5px] leading-[1.5] text-ink-700 break-keep"
            >
              <Check
                className="w-[17px] h-[17px] mt-px shrink-0"
                strokeWidth={2.4}
                style={{ color: AMBER_600 }}
              />
              <span>{item}</span>
            </li>
          ))}
        </ul>
        <div className="mt-[18px] pt-3.5 border-t border-slate-100 flex flex-col gap-1.5">
          <p className="m-0 text-[11.5px] leading-[1.6] text-slate-500 break-keep">
            양식·절차 안내만 제공합니다. 진정서 본문 자동 작성·대행은 제공하지
            않습니다.
          </p>
          <div className="flex gap-1.5 mt-1 flex-wrap">
            <span className="font-mono text-[10px] text-ink-500 bg-slate-50 px-[7px] py-px rounded tracking-[0.02em] whitespace-nowrap">
              행정사법 §35
            </span>
            <span className="font-mono text-[10px] text-ink-500 bg-slate-50 px-[7px] py-px rounded tracking-[0.02em] whitespace-nowrap">
              변호사법 §109
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

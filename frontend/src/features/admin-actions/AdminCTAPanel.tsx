import { Check } from "lucide-react";

import type { components } from "@/api/openapi";

import { countContractRisks, hasContractRisk } from "./dimensions";
import { browseScenarios, recommendedContent } from "./scenarios";

type Props = {
  report: components["schemas"]["ReportResponse"];
};

const NOISE_BG =
  "radial-gradient(rgba(255,255,255,0.018) 1px, transparent 1px) 0 0 / 6px 6px, #15203A";
const AMBER_600 = "#D97706";

export function AdminCTAPanel({ report }: Props) {
  if (!hasContractRisk(report)) return null;

  const count = countContractRisks(report);
  const content = recommendedContent(count);
  const others = browseScenarios();

  return (
    <div
      data-testid="admin-cta-panel"
      className="mt-8 rounded-[14px] overflow-hidden border border-slate-200 bg-white shadow-[0_1px_0_rgba(15,23,42,0.04),_0_8px_24px_-16px_rgba(15,23,42,0.16)]"
    >
      {/* 정적 헤더 */}
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-slate-200 bg-slate-100 px-5 py-[13px]">
        <span className="text-[13px] font-bold text-ink-900">
          이미 서명한 계약서라면
        </span>
        <span className="text-[11.5px] text-slate-500">
          서명 후에도 할 수 있는 행정 처리가 있습니다
        </span>
      </div>

      {/* 추천 시나리오 본문 */}
      <div className="grid grid-cols-1 md:grid-cols-[300px_1fr]">
        {/* 좌측 hero */}
        <div
          className="flex flex-col gap-[22px] px-[26px] py-[26px] text-white"
          style={{ background: NOISE_BG }}
        >
          <div className="flex flex-col gap-2">
            <p className="break-keep text-[13px] font-medium leading-[1.4] text-white/55">
              {content.eyebrow}
            </p>
            <h3 className="break-keep text-[20px] font-extrabold leading-[1.35] -tracking-[0.014em] text-white">
              {content.h3}
            </h3>
          </div>

          <div className="h-px bg-gradient-to-r from-white/15 to-transparent" />

          <div
            data-testid="admin-cta-price"
            className="mt-auto flex items-baseline gap-1"
          >
            <span className="text-[32px] font-extrabold leading-none -tracking-[0.022em] tabular-nums">
              {content.price.toLocaleString("ko-KR")}
            </span>
            <span className="ml-0.5 text-[15px] font-semibold text-white/80">
              원
            </span>
            <span className="ml-2.5 text-[11.5px] text-white/45">
              · 1회 결제
            </span>
          </div>

          <button
            type="button"
            disabled
            className="inline-flex cursor-not-allowed items-center justify-between gap-2 whitespace-nowrap rounded-[9px] bg-white px-[18px] py-3 text-sm font-bold text-ink-900 opacity-50 shadow-[0_1px_0_rgba(15,23,42,0.18)]"
          >
            빈칸 채우고 문서 받기
            <span className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em] text-ink-500">
              준비 중
            </span>
          </button>
        </div>

        {/* 우측 — intro + 체크리스트 + 면책 */}
        <div className="flex flex-col gap-3.5 bg-white px-6 pb-6 pt-7">
          <p className="break-keep text-[13.5px] leading-[1.55] text-ink-500">
            {content.intro}
          </p>
          <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
            {content.checklist.map((item) => (
              <li
                key={item}
                className="flex items-start gap-[11px] break-keep text-[13.5px] leading-[1.5] text-ink-700"
              >
                <Check
                  className="mt-px h-[17px] w-[17px] shrink-0"
                  strokeWidth={2.4}
                  style={{ color: AMBER_600 }}
                />
                <span>{item}</span>
              </li>
            ))}
          </ul>
          <div className="mt-[18px] flex flex-col gap-1.5 border-t border-slate-100 pt-3.5">
            <p className="m-0 break-keep text-[11.5px] leading-[1.6] text-slate-500">
              표준 양식과 절차 안내만 제공합니다. 문서 본문 자동 작성·대행은 하지
              않으며, 빈칸은 사용자가 직접 채웁니다.
            </p>
            <div className="mt-1 flex flex-wrap gap-1.5">
              <span className="whitespace-nowrap rounded bg-slate-50 px-[7px] py-px font-mono text-[10px] tracking-[0.02em] text-ink-500">
                행정사법 §35
              </span>
              <span className="whitespace-nowrap rounded bg-slate-50 px-[7px] py-px font-mono text-[10px] tracking-[0.02em] text-ink-500">
                변호사법 §109
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* browse 행 */}
      <div className="flex flex-wrap items-center gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3">
        <span className="mr-1 text-[11.5px] font-semibold text-slate-500">
          다른 상황인가요?
        </span>
        {others.map((s) => (
          <span
            key={s.id}
            className="inline-flex cursor-not-allowed select-none items-center gap-1.5 rounded-full border border-slate-200 bg-white px-[11px] py-[5px] text-[12px] text-slate-400"
          >
            {s.browseLabel}
            <span className="rounded bg-slate-100 px-1.5 py-px font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-slate-500">
              준비 중
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}

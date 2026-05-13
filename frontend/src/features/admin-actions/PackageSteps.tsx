import { useState } from "react";

const STEPS = [
  {
    id: "step1",
    title: "내용증명 발송",
    duration: "1~2일",
    items: [
      "양식 다운로드 · 발신/수신 정보 입력",
      "체불 항목·기간·금액 작성",
      "우체국 등기 3부 발송 (본인·상대·증빙용)",
      "발송 영수증 보관",
    ],
  },
  {
    id: "step2",
    title: "사업주 응답 대기",
    duration: "7~14일",
    items: [
      "회신 기한 (통상 7~14일) 모니터링",
      "지급/거절/일부지급/무응답 시나리오 메모",
      "응답 내역 (문서·문자) 보관",
    ],
  },
  {
    id: "step3",
    title: "고용노동부 진정 접수",
    duration: "1~2일",
    items: [
      "관할 지방고용노동청 확인",
      "진정서 양식 다운로드 + 본문 작성",
      "노동포털 (www.moel.go.kr) 또는 방문 접수",
      "첨부 자료 (근로계약서·급여명세·통장내역) 준비",
    ],
  },
  {
    id: "step4",
    title: "근로감독관 조사·처분",
    duration: "~25일",
    items: [
      "출석 일정 / 자료 준비",
      "처분 결과 (지급명령·시정조치) 확인",
      "간이대지급금 신청 검토 (필요 시)",
    ],
  },
] as const;

function useStepChecks(token: string) {
  const [checks, setChecks] = useState<Record<string, boolean>>(() => {
    const init: Record<string, boolean> = {};
    STEPS.forEach((step) => {
      step.items.forEach((_item, ii) => {
        const key = `spec17.progress.${token}.${step.id}.${ii}`;
        init[`${step.id}.${ii}`] = localStorage.getItem(key) === "1";
      });
    });
    return init;
  });

  const toggle = (stepId: string, itemIndex: number) => {
    const localKey = `spec17.progress.${token}.${stepId}.${itemIndex}`;
    const mapKey = `${stepId}.${itemIndex}`;
    setChecks(prev => {
      const next = { ...prev, [mapKey]: !prev[mapKey] };
      if (next[mapKey]) localStorage.setItem(localKey, "1");
      else localStorage.removeItem(localKey);
      return next;
    });
  };

  return { checks, toggle };
}

interface PackageStepsProps {
  token: string;
}

export function PackageSteps({ token }: PackageStepsProps) {
  const { checks, toggle } = useStepChecks(token);

  return (
    <div className="space-y-6">
      {STEPS.map((step, si) => (
        <details key={step.id} open={si === 0}>
          <summary className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm cursor-pointer list-none">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-slate-400">
                  단계 {si + 1}
                </p>
                <p className="text-base font-bold text-slate-900 mt-0.5">{step.title}</p>
              </div>
              <span className="font-mono text-xs text-slate-500 shrink-0 ml-4">{step.duration}</span>
            </div>
          </summary>
          <div className="bg-white border border-t-0 border-slate-200 rounded-b-lg px-5 pb-5 pt-4">
            <ul className="space-y-3">
              {step.items.map((item, ii) => {
                const mapKey = `${step.id}.${ii}`;
                return (
                  <li key={ii} className="flex items-start gap-3">
                    <input
                      type="checkbox"
                      id={`${step.id}-${ii}`}
                      checked={checks[mapKey] ?? false}
                      onChange={() => toggle(step.id, ii)}
                      className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                    />
                    <label
                      htmlFor={`${step.id}-${ii}`}
                      className={`text-sm leading-5 cursor-pointer select-none ${checks[mapKey] ? "line-through text-slate-400" : "text-slate-700"}`}
                    >
                      {item}
                    </label>
                  </li>
                );
              })}
            </ul>
          </div>
        </details>
      ))}
    </div>
  );
}

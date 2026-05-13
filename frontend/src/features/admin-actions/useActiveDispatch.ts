import { useEffect, useRef } from "react";

const WELCOME =
  "안녕하세요. 임금체불 진정 도우미입니다. 일반적으로 진정 절차에서 다음 자료가 필요합니다: 근로계약서, 급여명세서, 통장 거래내역, 내용증명 발송 영수증. [출처: 고용노동부]";

const STEP_CONTEXTS: Record<string, string> = {
  step1:
    "Step 1 컨텍스트 — 일반적으로 내용증명은 회신 기한 7~14일을 두고 3부 (발송용·보관용·증빙용) 등기 발송이 표준입니다. [출처: 우정사업본부]",
  step2:
    "Step 2 컨텍스트 — 통상 사업주 응답은 7~14일 내 도착이 표준이며, 무응답·거절·일부 지급 분기별 다음 행동이 다릅니다. [출처: 고용노동부]",
  step3:
    "Step 3 컨텍스트 — 진정서는 일반적으로 관할 지방고용노동청에 노동포털 또는 방문으로 접수합니다. [출처: 노동포털]",
  step4:
    "Step 4 컨텍스트 — 통상 근로감독관 조사는 약 25일이 소요되며 지급명령·시정조치 등 처분이 내려집니다. 간이대지급금 신청도 고려 가능합니다. [출처: 고용노동부]",
};

export function useActiveDispatch(emit: (text: string) => void): void {
  const emittedRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (emittedRef.current.has("welcome")) return;
    emittedRef.current.add("welcome");
    emit(WELCOME);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const observer = new IntersectionObserver(
      entries => {
        entries.forEach(e => {
          if (e.isIntersecting) {
            const id = (e.target as HTMLElement).dataset.step ?? "";
            const ctx = STEP_CONTEXTS[id];
            if (ctx && !emittedRef.current.has(id)) {
              emittedRef.current.add(id);
              emit(ctx);
            }
          }
        });
      },
      { threshold: 0.6 },
    );
    document.querySelectorAll<HTMLElement>("[data-step]").forEach(el => observer.observe(el));
    return () => observer.disconnect();
  }, [emit]);
}

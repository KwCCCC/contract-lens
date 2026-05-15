function Dots() {
  return (
    <div className="flex gap-1 items-center">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

const CHIPS = [
  { label: "준비", state: "done" },
  { label: "문서 읽기", state: "done" },
  { label: "항목 추출", state: "done" },
  { label: "근거 매칭", state: "done" },
  { label: "표준 대조", state: "active" },
  { label: "리포트", state: "idle" },
] as const;

const CLAUSES = [
  "제1조 목적",
  "제2조 계약기간",
  "제3조 보증금",
  "제4조 위약금 !",
  "제5조 갱신",
  "제6조 수선의무",
  "제7조 대기",
] as const;

function Msg({
  role,
  roleColor,
  meta,
  text,
}: {
  role: string;
  roleColor: string;
  meta?: string;
  text: string;
}) {
  return (
    <div className="border border-slate-100 rounded-[3px] px-1.5 py-1 mb-[3px]">
      <div className="text-[5.5px] font-bold flex justify-between">
        <span className={roleColor}>{role}</span>
        {meta ? <span className="text-risk-amber">{meta}</span> : null}
      </div>
      <p className="mt-0.5 text-[6px] text-ink-700 leading-[1.5]">{text}</p>
    </div>
  );
}

export function AnalyzeScreenFigure() {
  return (
    <div
      data-testid="figure-analyze-screen"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_16px_38px_-22px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 border-b border-ink-100 px-2.5 py-1.5 flex items-center gap-1">
        <Dots />
        <span className="ml-2 text-[7px] text-ink-400">analyze/a3f2-9c</span>
      </div>
      <div className="p-2.5 bg-slate-50">
        <div className="flex justify-between items-baseline mb-2">
          <b className="text-[9px]">표준·판례 대조</b>
          <span className="text-[6.5px] text-ink-400">
            제 4 조 검토 · 경과 18s
          </span>
        </div>
        <div className="flex gap-0.5 mb-2">
          {CHIPS.map((c) => (
            <span
              key={c.label}
              className={`flex-1 text-[5.5px] text-center px-px py-[2.5px] rounded-[3px] border ${
                c.state === "done"
                  ? "bg-riskBg-green border-risk-green/40 text-risk-green"
                  : c.state === "active"
                    ? "bg-ink-900 border-ink-900 text-white"
                    : "bg-white border-ink-100 text-ink-400"
              }`}
            >
              {c.label}
            </span>
          ))}
        </div>
        <div className="grid grid-cols-[70px_1fr] gap-1.5">
          <div className="bg-white border border-ink-100 rounded p-1">
            {CLAUSES.map((cl, i) => (
              <div
                key={cl}
                className={`text-[6px] px-[3px] py-[2.5px] rounded-sm flex gap-[3px] items-start ${
                  i === 3
                    ? "bg-slate-100 text-ink-900 font-semibold"
                    : i === 6
                      ? "text-ink-300"
                      : "text-ink-500"
                }`}
              >
                <span
                  className={`w-1 h-1 rounded-full mt-px shrink-0 ${
                    i === 3 ? "bg-ink-900" : "bg-ink-300"
                  }`}
                />
                {cl}
              </div>
            ))}
          </div>
          <div className="bg-white border border-ink-100 rounded p-1.5">
            <div className="flex gap-[3px] items-center justify-center mb-1.5">
              <span className="w-[18px] h-[13px] rounded-[3px] bg-slate-100 text-[5px] text-ink-500 flex items-center justify-center">
                기준
              </span>
              <span className="w-1.5 h-px bg-ink-300" />
              <span className="w-[18px] h-[13px] rounded-[3px] bg-ink-900 text-white text-[5px] flex items-center justify-center">
                종합
              </span>
              <span className="w-1.5 h-px bg-ink-300" />
              <span className="w-[18px] h-[13px] rounded-[3px] bg-riskBg-amber text-risk-amber text-[5px] flex items-center justify-center">
                검증
              </span>
              <span className="w-[18px] h-[13px] rounded-[3px] bg-slate-100 text-[5px] text-ink-500 flex items-center justify-center -ml-5 mt-3.5">
                사례
              </span>
            </div>
            <Msg
              role="행동 · 기준 검토 에이전트"
              roleColor="text-cta-500"
              meta="RAG ×3"
              text="표준계약서 제12조와 비교하면 위약금 비율이 통상 범위를 상회합니다."
            />
            <Msg
              role="판단 · 종합 검토 에이전트"
              roleColor="text-cta-500"
              text="위약금 조항이 임차인에게 불리하게 설정돼 있습니다."
            />
            <Msg
              role="검증 · 분석 내용 검증 에이전트"
              roleColor="text-risk-amber"
              meta="재작성 요청"
              text="단정적 표현 감지 — 비교 사실 위주로 재작성 필요."
            />
          </div>
        </div>
      </div>
    </div>
  );
}

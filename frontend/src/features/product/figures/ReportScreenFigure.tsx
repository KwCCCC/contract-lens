function Dots() {
  return (
    <div className="flex gap-1 items-center">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function Col({ k, v, mine }: { k: string; v: string; mine?: boolean }) {
  return (
    <div
      className={`border border-slate-100 rounded-[3px] px-1 py-[3px] ${
        mine ? "bg-slate-50" : ""
      }`}
    >
      <span className="block text-[5px] text-ink-400 font-bold uppercase mb-0.5">
        {k}
      </span>
      <p className="text-[5.5px] text-ink-700 leading-[1.45]">{v}</p>
    </div>
  );
}

function ClauseCard({
  title,
  level,
  cols,
}: {
  title: string;
  level: "red" | "amber";
  cols: { k: string; v: string; mine?: boolean }[];
}) {
  return (
    <div
      className={`bg-white border border-ink-100 rounded-md p-[7px] mb-1 border-l-[3px] ${
        level === "red" ? "border-l-risk-red" : "border-l-risk-amber"
      }`}
    >
      <div className="flex justify-between items-center mb-1.5">
        <b className="text-[7.5px]">{title}</b>
        <span
          className={`text-[5.5px] font-bold px-1.5 py-0.5 rounded-full ${
            level === "red"
              ? "bg-riskBg-red text-risk-red"
              : "bg-riskBg-amber text-risk-amber"
          }`}
        >
          {level === "red" ? "주의" : "확인 권장"}
        </span>
      </div>
      <div className="grid grid-cols-4 gap-[3px]">
        {cols.map((c) => (
          <Col key={c.k} {...c} />
        ))}
      </div>
    </div>
  );
}

export function ReportScreenFigure() {
  return (
    <div
      data-testid="figure-report-screen"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_16px_38px_-22px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 border-b border-ink-100 px-2.5 py-1.5 flex items-center gap-1">
        <Dots />
        <span className="ml-2 text-[7px] text-ink-400">report/r-77b1</span>
      </div>
      <div className="p-2.5 bg-slate-50">
        <div className="flex justify-between items-baseline mb-2">
          <b className="text-[9px]">상가 임대차계약서 · 비교 리포트</b>
          <span className="text-[6px] text-ink-400">조항 12개</span>
        </div>
        <div className="flex gap-1 mb-2">
          <div className="flex-1 rounded-md px-1 py-1.5 text-center text-[6px] font-semibold bg-riskBg-red text-risk-red">
            <b className="block text-[12px]">2</b>주의
          </div>
          <div className="flex-1 rounded-md px-1 py-1.5 text-center text-[6px] font-semibold bg-riskBg-amber text-risk-amber">
            <b className="block text-[12px]">3</b>확인 권장
          </div>
          <div className="flex-1 rounded-md px-1 py-1.5 text-center text-[6px] font-semibold bg-riskBg-green text-risk-green">
            <b className="block text-[12px]">7</b>표준 유사
          </div>
        </div>
        <ClauseCard
          title="제4조 · 위약금"
          level="red"
          cols={[
            { k: "내 계약서", v: "월 차임의 3배", mine: true },
            { k: "표준", v: "1배 이내" },
            { k: "판례", v: "과다 감액 사례" },
            { k: "통계", v: "평균 1.2배" },
          ]}
        />
        <ClauseCard
          title="제6조 · 수선의무"
          level="amber"
          cols={[
            { k: "내 계약서", v: "전부 임차인", mine: true },
            { k: "표준", v: "대규모는 임대인" },
            { k: "판례", v: "구조부 임대인" },
            { k: "통계", v: "분담 다수" },
          ]}
        />
      </div>
    </div>
  );
}

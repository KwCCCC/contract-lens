const PAGES: { state: "done" | "run"; bars: { w: string; tbl?: boolean }[] }[] = [
  {
    state: "done",
    bars: [{ w: "88%" }, { w: "100%", tbl: true }, { w: "66%" }, { w: "80%" }],
  },
  {
    state: "done",
    bars: [{ w: "75%" }, { w: "92%" }, { w: "58%", tbl: true }, { w: "84%" }],
  },
  { state: "run", bars: [{ w: "70%" }, { w: "48%" }] },
];

export function DocumentReadingSlot() {
  return (
    <div className="stage-card" data-testid="slot-reading">
      <div className="sc-title">
        문서 읽기 <span className="sc-tech">Upstage Document Parse</span>
      </div>
      <div className="sc-sub">계약서의 페이지·표·조항 구조를 인식하는 중입니다.</div>
      <div className="pages">
        {PAGES.map((page, i) => (
          <div key={i} className={`page ${page.state}`}>
            {page.bars.map((bar, j) => (
              <div key={j} className={bar.tbl ? "pl tbl" : "pl"} style={{ width: bar.w }} />
            ))}
          </div>
        ))}
      </div>
      <ul className="subtrail">
        <li>
          <span className="ico ico-done">v</span>
          <span className="sub-label">페이지 레이아웃 인식</span>
          <span className="miniprog">
            <strong>2</strong> / 3
          </span>
        </li>
        <li>
          <span className="ico ico-done">v</span>
          <span className="sub-label">표 구조 추출</span>
          <span className="miniprog">
            표 <strong>4</strong>개
          </span>
        </li>
        <li className="running">
          <span className="ico ico-run">·</span>
          <span className="sub-label">조항 경계 분할 중</span>
          <span className="miniprog">
            <strong>12</strong>개 발견
          </span>
        </li>
      </ul>
    </div>
  );
}

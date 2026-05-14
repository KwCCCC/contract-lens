interface Props {
  itemsDone: number | null;
  itemsTotal: number | null;
}

const SOURCES = ["표준계약서", "판례", "판례", "업종 통계", "법령"];

export function EvidenceMatchingSlot({ itemsDone, itemsTotal }: Props) {
  const hasProgress = itemsTotal != null;
  return (
    <div className="stage-card" data-testid="slot-matching">
      <div className="sc-title">
        근거 매칭 <span className="sc-tech">RAG · Chroma + BM25</span>
      </div>
      <div className="sc-sub">
        각 조항에 맞는 표준조항·판례·업종 통계·법령을 검색해 모으는 중입니다.
      </div>
      <ul className="subtrail" style={{ marginBottom: 10 }}>
        <li>
          <span className="ico ico-done">v</span>
          <span className="sub-label">조항 토픽 분류</span>
          <span className="miniprog">
            <strong>12</strong>개 조항
          </span>
        </li>
        <li className="running">
          <span className="ico ico-run">·</span>
          <span className="sub-label">{hasProgress ? "근거 자료 검색 중" : "근거 자료를 찾는 중"}</span>
          {hasProgress && (
            <span className="miniprog">
              <strong>{itemsDone ?? 0}</strong> / {itemsTotal}
            </span>
          )}
        </li>
      </ul>
      <div className="src-pills">
        {SOURCES.map((source, i) => (
          <div key={i} className="src-pill">
            {source}
          </div>
        ))}
        <div className="src-pill more">+24</div>
      </div>
    </div>
  );
}

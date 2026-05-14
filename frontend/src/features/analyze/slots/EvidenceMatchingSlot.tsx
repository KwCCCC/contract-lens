interface Props {
  itemsDone: number | null;
  itemsTotal: number | null;
}

export function EvidenceMatchingSlot({ itemsDone, itemsTotal }: Props) {
  const progress =
    itemsTotal != null ? `${itemsDone ?? 0} / ${itemsTotal} 조항` : "근거 자료를 찾는 중";
  return (
    <div className="stage-card" data-testid="slot-matching">
      <div className="sc-title">
        근거 매칭 <span className="sc-tech">RAG · Chroma + BM25</span>
      </div>
      <div className="sc-sub">
        각 조항에 맞는 표준조항·판례·업종 통계·법령을 검색하는 중입니다. {progress}
      </div>
    </div>
  );
}

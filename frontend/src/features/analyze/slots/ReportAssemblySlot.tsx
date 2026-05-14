export function ReportAssemblySlot() {
  return (
    <div className="stage-card" data-testid="slot-assembling">
      <div className="sc-title">
        리포트 정리 <span className="sc-tech">Solar Pro 3</span>
      </div>
      <div className="sc-sub">12개 조항의 검토 결과를 비교 리포트로 묶는 중입니다.</div>
      <ul className="subtrail">
        <li>
          <span className="ico ico-done">v</span>
          <span className="sub-label">위험도별 조항 정렬</span>
          <span className="miniprog">
            확인 필요 <strong>2</strong>
          </span>
        </li>
        <li>
          <span className="ico ico-done">v</span>
          <span className="sub-label">표준·통계·판례 4단 비교 구성</span>
        </li>
        <li className="running">
          <span className="ico ico-run">·</span>
          <span className="sub-label">한국어 해설 생성 중</span>
          <span className="miniprog">
            <strong>9</strong> / 12
          </span>
        </li>
      </ul>
    </div>
  );
}

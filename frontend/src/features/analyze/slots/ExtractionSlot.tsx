export function ExtractionSlot() {
  return (
    <div className="stage-card" data-testid="slot-extracting">
      <div className="sc-title">
        항목 추출 · 개인정보 보호 <span className="sc-tech">Upstage Information Extract</span>
      </div>
      <div className="sc-sub">계약 핵심 항목을 정형 데이터로 뽑는 중입니다.</div>
      <div className="pii-box">
        <div className="pii-h">개인정보를 가린 뒤 분석을 진행합니다</div>
        <div className="pii-t">
          이름·주소·연락처·주민번호는 분석 파이프라인과 Upstage AI에 전달되기 전 마스킹되고,
          리포트를 만들 때 원래 값으로 복원됩니다.
        </div>
        <div className="pii-chips">
          <span className="pii-chip">이름</span>
          <span className="pii-chip">주소</span>
          <span className="pii-chip">연락처</span>
          <span className="pii-chip">주민번호</span>
        </div>
      </div>
    </div>
  );
}

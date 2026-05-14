const FIELDS: { key: string; value: string; masked?: boolean }[] = [
  { key: "계약 종류", value: "주택임대차" },
  { key: "보증금", value: "5,000만원" },
  { key: "임대인", value: "홍길동", masked: true },
  { key: "임차인", value: "김OO", masked: true },
  { key: "차임", value: "월 80만원" },
  { key: "소재지", value: "서울시 ...", masked: true },
];

const PII_CHIPS = ["이름 2", "주소 1", "연락처 2", "주민번호 1"];

export function ExtractionSlot() {
  return (
    <div className="stage-card" data-testid="slot-extracting">
      <div className="sc-title">
        항목 추출 · 개인정보 보호 <span className="sc-tech">Upstage Information Extract</span>
      </div>
      <div className="sc-sub">
        계약 핵심 항목을 정형 데이터로 뽑고, 개인정보는 AI에 보내기 전에 가립니다.
      </div>
      <div className="fields">
        {FIELDS.map((field) => (
          <div key={field.key} className={field.masked ? "field masked" : "field"}>
            <div className="fk">{field.key}</div>
            <div className="fv">
              {field.masked ? <span className="redacted">{field.value}</span> : field.value}
            </div>
          </div>
        ))}
      </div>
      <div className="pii-box">
        <div className="pii-h">개인정보 6건을 가린 뒤 분석을 진행합니다</div>
        <div className="pii-t">
          이름·주소·연락처·주민번호는 분석 파이프라인과 Upstage AI에 전달되기 전 마스킹되고,
          리포트를 만들 때 원래 값으로 복원됩니다.
        </div>
        <div className="pii-chips">
          {PII_CHIPS.map((chip) => (
            <span key={chip} className="pii-chip">
              {chip}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

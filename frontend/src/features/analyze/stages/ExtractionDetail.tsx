interface ExtractField {
  key: string;
  value: string;
  masked?: { plain: string; mask: string };
  pending?: boolean;
}

const FIELDS: ExtractField[] = [
  { key: "계약 종류", value: "표준근로계약" },
  { key: "근무 시작일", value: "2024-03-01" },
  { key: "월 급여", value: "2,400,000원" },
  { key: "사용자", value: "", masked: { plain: "홍길동 대표", mask: "█████" } },
  { key: "근로자", value: "", masked: { plain: "김민수", mask: "███" } },
  { key: "근무 장소", value: "추출 중", pending: true },
];

const PII_CHIPS = ["이름 2", "주소 1", "연락처 2"];

function MaskedValue({ plain, mask }: { plain: string; mask: string }) {
  return (
    <span
      data-testid="masked-value"
      className="al-mask-wipe inline-block rounded-sm align-middle"
      data-plain={plain}
      data-mask={mask}
      style={{ minWidth: `${Math.max(plain.length, mask.length) * 0.7 + 0.6}em` }}
    >
      {mask}
    </span>
  );
}

export function ExtractionDetail() {
  return (
    <div data-testid="stage-detail-extracting">
      <div className="flex items-baseline gap-1.5 mb-0.5">
        <span className="text-[12.5px] font-bold text-ink-700">
          계약 핵심 항목을 정형 데이터로
        </span>
        <span className="text-[9.5px] font-medium text-ink-400">
          Upstage Information Extract
        </span>
      </div>
      <p className="text-[11px] text-ink-500 mt-0.5 mb-3">
        핵심 항목을 뽑고, 개인정보는 Upstage AI 에 보내기 전 가립니다.
      </p>

      <div className="grid grid-cols-3 gap-2 mb-3">
        {FIELDS.map((f, i) => (
          <div
            key={f.key}
            data-testid="extract-field"
            className={[
              "rounded-md px-2.5 py-2 border bg-paper transition-colors al-rise",
              f.pending ? "border-dashed border-ink-200" : "border-ink-200",
            ].join(" ")}
            style={{ animationDelay: `${i * 0.08}s` }}
          >
            <div className="text-[10px] text-ink-400">{f.key}</div>
            <div
              className={[
                "text-[11.5px] font-semibold mt-0.5 leading-tight",
                f.pending ? "text-ink-400" : "text-ink-900",
              ].join(" ")}
            >
              {f.masked ? (
                <MaskedValue plain={f.masked.plain} mask={f.masked.mask} />
              ) : f.pending ? (
                <>
                  {f.value}
                  <span className="al-typing" />
                </>
              ) : (
                f.value
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="bg-amber-50 border border-amber-100 rounded-lg px-3 py-2.5 al-breathe">
        <div className="flex items-center gap-1.5 text-[12px] font-semibold text-risk-amber">
          <span
            aria-hidden
            className="al-pulse-ring relative inline-block w-[10px] h-[10px] rounded-full border-[1.5px] border-risk-amber"
          />
          개인정보 5건을 가린 뒤 분석을 진행합니다
        </div>
        <p className="text-[11px] text-ink-700 mt-1 leading-relaxed">
          이름·주소·연락처는 분석 파이프라인과 Upstage AI 에 전달되기 전 마스킹되고, 리포트를
          만들 때 원래 값으로 복원됩니다.
        </p>
        <div className="flex gap-1.5 mt-2 flex-wrap">
          {PII_CHIPS.map((c, i) => (
            <span
              key={c}
              className="al-rise text-[10px] bg-white border border-amber-100 text-risk-amber rounded-sm px-2 py-0.5"
              style={{ animationDelay: `${0.55 + i * 0.2}s` }}
            >
              {c}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

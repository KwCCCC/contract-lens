function Dots() {
  return (
    <div className="flex gap-1">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

interface FigLine {
  w: string;
  table?: boolean;
}

interface FigPage {
  lines: FigLine[];
  scanning?: boolean;
}

const PAGES: FigPage[] = [
  { lines: [{ w: "88%" }, { w: "100%", table: true }, { w: "66%" }, { w: "80%" }] },
  { lines: [{ w: "75%" }, { w: "92%" }, { w: "70%", table: true }, { w: "60%" }] },
  { lines: [{ w: "70%" }, { w: "48%" }], scanning: true },
];

interface SubItem {
  label: string;
  meta: string;
  status: "done" | "running";
}

const SUBITEMS: SubItem[] = [
  { label: "페이지 레이아웃 인식", meta: "3 / 3", status: "done" },
  { label: "표·도장 구조 추출", meta: "표 2개 · 도장 1개", status: "done" },
  { label: "조항 경계 분할 중", meta: "12개 발견", status: "running" },
];

export function DocumentParseFigure() {
  return (
    <div
      data-testid="figure-document-parse"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_14px_32px_-20px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 px-2.5 py-1.5">
        <Dots />
      </div>
      <div className="p-3.5">
        <div className="flex items-baseline gap-1.5 mb-1">
          <span className="text-[8px] font-bold text-ink-700">
            계약서의 페이지·표·조항 구조 인식
          </span>
          <span className="text-[6.5px] text-ink-400">Upstage Document Parse</span>
        </div>
        <p className="text-[6.5px] text-ink-500 mb-2">
          페이지 레이아웃과 표·도장을 보존하며 문서를 읽는 중입니다.
        </p>

        <div className="flex gap-[6px] mb-2.5">
          {PAGES.map((p, i) => (
            <div
              key={i}
              data-testid="fig-page-thumb"
              className={[
                "relative overflow-hidden flex-1 h-[46px] rounded-[3px] px-1 py-[5px] flex flex-col gap-[3px] bg-white border",
                p.scanning
                  ? "border-cta-700 shadow-[0_0_0_1.5px_hsl(var(--cta-700)/0.08)]"
                  : "border-ink-200",
              ].join(" ")}
            >
              {p.lines.map((ln, j) => (
                <div
                  key={j}
                  className={[
                    "rounded-[2px]",
                    ln.table
                      ? "bg-cta-700/20 h-[5px]"
                      : "bg-ink-100 h-[2px]",
                  ].join(" ")}
                  style={{ width: ln.w }}
                />
              ))}
              {p.scanning && (
                <div
                  data-testid="fig-scanner-line"
                  aria-hidden
                  className="absolute inset-x-0 top-0 h-[2px] pointer-events-none"
                  style={{
                    background:
                      "linear-gradient(180deg, hsl(var(--cta-700) / 0) 0%, hsl(var(--cta-700) / 0.55) 50%, hsl(var(--cta-700) / 0) 100%)",
                  }}
                />
              )}
            </div>
          ))}
        </div>

        <ul className="m-0 p-0 list-none">
          {SUBITEMS.map((it) => (
            <li key={it.label} className="flex items-center gap-[5px] py-[3px]">
              <span
                className={[
                  "w-1.5 h-1.5 rounded-full shrink-0",
                  it.status === "done" ? "bg-risk-green" : "bg-cta-700",
                ].join(" ")}
              />
              <span className="text-[7px] text-ink-700 flex-1">{it.label}</span>
              <span className="text-[6.5px] text-ink-400 ml-auto">{it.meta}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

import { Subtrail } from "../Subtrail";

interface PageLine {
  w: string;
  table?: boolean;
}

interface MockPage {
  lines: PageLine[];
  running?: boolean;
}

const PAGES: MockPage[] = [
  { lines: [{ w: "88%" }, { w: "100%", table: true }, { w: "66%" }, { w: "80%" }] },
  { lines: [{ w: "75%" }, { w: "92%" }, { w: "70%", table: true }, { w: "60%" }] },
  { lines: [{ w: "70%" }, { w: "48%" }], running: true },
];

export function DocumentReadingDetail() {
  return (
    <div data-testid="stage-detail-reading">
      <div className="flex items-baseline gap-1.5 mb-0.5">
        <span className="text-[12.5px] font-bold text-ink-700">
          계약서의 페이지·표·조항 구조 인식
        </span>
        <span className="text-[9.5px] font-medium text-ink-400">Upstage Document Parse</span>
      </div>
      <p className="text-[11px] text-ink-500 mt-0.5 mb-3">
        페이지 레이아웃과 표·도장을 보존하며 문서를 읽는 중입니다.
      </p>

      <div className="flex gap-[9px] mb-3">
        {PAGES.map((p, i) => (
          <div
            key={i}
            data-testid="page-thumb"
            className={[
              "relative overflow-hidden w-[62px] h-20 rounded-[5px] px-1.5 py-[7px] flex flex-col gap-[3.5px] bg-white border transition-colors al-rise",
              p.running
                ? "border-cta-700 shadow-[0_0_0_2px_hsl(var(--cta-700)/0.08)] al-breathe"
                : "border-ink-200",
            ].join(" ")}
            style={{ animationDelay: `${i * 0.15}s` }}
          >
            {p.lines.map((ln, j) => (
              <div
                key={j}
                className={[
                  ln.table
                    ? "bg-cta-700/20 rounded-[2px] h-[9px] al-line-draw al-table-pulse"
                    : "bg-ink-100 rounded-[2px] h-[3px] al-line-draw",
                ].join(" ")}
                style={{ width: ln.w, animationDelay: `${i * 0.15 + j * 0.15}s` }}
              />
            ))}
            {p.running && (
              <div
                aria-hidden
                className="al-scan absolute inset-x-0 top-0 h-[2px] pointer-events-none"
                style={{
                  background:
                    "linear-gradient(180deg, hsl(var(--cta-700) / 0) 0%, hsl(var(--cta-700) / 0.55) 50%, hsl(var(--cta-700) / 0) 100%)",
                  filter: "blur(0.5px)",
                }}
              />
            )}
          </div>
        ))}
      </div>

      <Subtrail
        items={[
          { label: "페이지 레이아웃 인식", meta: "3 / 3", status: "done" },
          { label: "표·도장 구조 추출", meta: "표 2개 · 도장 1개", status: "done" },
          { label: "조항 경계 분할 중", meta: "12개 발견", status: "running" },
        ]}
      />
    </div>
  );
}

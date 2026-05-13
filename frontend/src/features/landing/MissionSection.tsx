import { useReveal } from "@/lib/useReveal";

export function MissionSection() {
  const eyebrow = useReveal<HTMLDivElement>({ delay: 0 });
  const heading = useReveal<HTMLHeadingElement>({ delay: 80 });
  const closing = useReveal<HTMLDivElement>({ delay: 200 });
  const t1 = useReveal<HTMLElement>({ delay: 0, variant: "scale" });
  const t2 = useReveal<HTMLElement>({ delay: 100, variant: "scale" });
  const t3 = useReveal<HTMLElement>({ delay: 180, variant: "scale" });
  const t4 = useReveal<HTMLElement>({ delay: 260, variant: "scale" });

  return (
    <section
      data-testid="mission-section"
      className="py-24"
    >
      <div
        ref={eyebrow.ref}
        className={`${eyebrow.className} flex items-center gap-3 mb-5`}
        style={eyebrow.style}
        data-reveal={eyebrow["data-reveal"]}
      >
        <span className="block w-7 h-px bg-ink-400" aria-hidden="true" />
        <span className="text-[11px] font-semibold tracking-[0.18em] uppercase text-ink-400">
          왜 만들었나 · Problem
        </span>
      </div>

      <h2
        ref={heading.ref}
        className={`${heading.className} text-[28px] sm:text-[34px] leading-[1.25] font-extrabold text-ink-900 tracking-[-0.02em] mb-9 break-keep`}
        style={heading.style}
        data-reveal={heading["data-reveal"]}
      >
        근로계약, 가장 자주 맺지만{" "}
        <em className="not-italic font-extrabold text-ink-400">
          가장 무방비합니다.
        </em>
      </h2>

      <div className="grid grid-cols-1 min-[520px]:grid-cols-2 min-[880px]:grid-cols-[1.55fr_1fr] gap-4">
        <Tile
          reveal={t1}
          testid="mission-tile-01"
          index="01"
          tone="bg-ink-900 text-white"
          num="2조 678"
          unit="억 원"
          label="2025년 임금체불 신고액 · 3년 연속 사상 최대"
        />
        <Tile
          reveal={t2}
          testid="mission-tile-02"
          index="02"
          tone="bg-white border border-ink-100 text-ink-900"
          num="1만 9,577"
          unit="건"
          label="연간 부당해고 구제신청"
        />
        <Tile
          reveal={t3}
          testid="mission-tile-03"
          index="03"
          tone="bg-cta-700 text-white"
          num="26.9"
          unit="%"
          label="부당해고 인정률 · 4건 중 1건만 인정"
        />
        <Tile
          reveal={t4}
          testid="mission-tile-04"
          index="04"
          tone="bg-ink-50 text-ink-900"
          num="50"
          unit="%↑"
          label="매년 5인 미만 사업장 사유로 각하 증가"
        />
      </div>

      <div
        ref={closing.ref}
        className={`${closing.className} border-t border-ink-100 pt-[22px] mt-7 flex justify-between flex-wrap gap-6`}
        style={closing.style}
        data-reveal={closing["data-reveal"]}
      >
        <p className="text-[15px] leading-[1.7] text-ink-700 max-w-[680px] break-keep">
          <strong className="font-bold text-ink-900">
            계약서가 있다면 차이부터 확인하세요.
          </strong>{" "}
          표준·통계·판례와 조항별로 맞춰 차이만 추려 드립니다. 위법 여부는
          가리지 않습니다.
        </p>
        <span className="text-[11.5px] text-ink-400 self-end">
          고용노동부 · 중앙노동위원회
        </span>
      </div>
    </section>
  );
}

interface TileProps {
  reveal: ReturnType<typeof useReveal<HTMLElement>>;
  testid: string;
  index: string;
  tone: string;
  num: string;
  unit: string;
  label: string;
}

function Tile({ reveal, testid, index, tone, num, unit, label }: TileProps) {
  return (
    <article
      ref={reveal.ref}
      data-testid={testid}
      data-reveal={reveal["data-reveal"]}
      style={reveal.style}
      className={`${reveal.className} ${tone} relative rounded-[20px] p-8 min-h-[180px] min-[880px]:min-h-[220px] flex flex-col justify-between`}
    >
      <span className="absolute top-5 right-5 text-[11px] font-semibold tracking-[0.14em] uppercase opacity-50">
        {index}
      </span>
      <div className="font-extrabold tracking-[-0.04em] leading-[0.95] tabular-nums break-keep">
        <span className="text-[48px] min-[880px]:text-[64px]">{num}</span>
        <span className="text-[22px] min-[880px]:text-[28px] font-bold tracking-[-0.02em] ml-0.5">
          {unit}
        </span>
      </div>
      <p className="text-[14.5px] font-semibold leading-[1.5] tracking-[-0.01em] break-keep mt-6">
        {label}
      </p>
    </article>
  );
}

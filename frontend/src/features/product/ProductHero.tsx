import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { useReveal } from "@/lib/useReveal";

export function ProductHero({ figure }: { figure: ReactNode }) {
  const eyebrow = useReveal<HTMLDivElement>({ delay: 0 });
  const h1 = useReveal<HTMLHeadingElement>({ delay: 80 });
  const lede = useReveal<HTMLParagraphElement>({ delay: 160 });
  const cta = useReveal<HTMLDivElement>({ delay: 240 });
  const fig = useReveal<HTMLDivElement>({ delay: 200, variant: "scale" });

  return (
    <section
      data-testid="product-hero"
      className="grid grid-cols-1 md:grid-cols-[1.05fr_0.95fr] gap-11 items-center pt-16 pb-16 sm:pt-20"
    >
      <div>
        <div
          ref={eyebrow.ref}
          className={`${eyebrow.className} text-[11px] tracking-[0.16em] uppercase text-cta-500 font-bold mb-4`}
          style={eyebrow.style}
          data-reveal={eyebrow["data-reveal"]}
        >
          Upstage AI · 4종 API 파이프라인
        </div>
        <h1
          ref={h1.ref}
          className={`${h1.className} text-[34px] sm:text-[42px] leading-[1.16] font-extrabold text-ink-900 tracking-[-0.03em] mb-4 break-keep`}
          style={h1.style}
          data-reveal={h1["data-reveal"]}
        >
          계약서 한 장이
          <br />
          <span className="relative inline-block">
            <span className="relative z-10">리포트가 되기까지</span>
            <span
              aria-hidden="true"
              className="absolute left-0 right-0 bottom-0.5 h-2 bg-cta-400/30 -z-0"
            />
          </span>
          ,<br />4단계.
        </h1>
        <p
          ref={lede.ref}
          className={`${lede.className} text-[14px] leading-[1.75] text-ink-700 max-w-[30rem] mb-7 break-keep`}
          style={lede.style}
          data-reveal={lede["data-reveal"]}
        >
          업로드한 계약서가 어떤 과정을 거쳐 비교 리포트로 바뀌는지, 단계별로
          따라가며 보여드립니다. 각 단계에서 어떤 AI가 무슨 일을 하는지 그대로
          드러납니다.
        </p>
        <div
          ref={cta.ref}
          className={`${cta.className} flex flex-col sm:flex-row gap-2.5`}
          style={cta.style}
          data-reveal={cta["data-reveal"]}
        >
          <Link
            to="/"
            className="inline-flex items-center justify-center bg-ink-900 text-paper px-5 py-2.5 rounded-lg text-[13px] font-semibold hover:bg-ink-700 transition-colors"
          >
            계약서 올려보기
          </Link>
          <Link
            to="/"
            className="inline-flex items-center justify-center bg-white text-ink-700 border border-ink-100 px-5 py-2.5 rounded-lg text-[13px] font-semibold hover:text-ink-900 transition-colors"
          >
            샘플 리포트 보기
          </Link>
        </div>
      </div>
      <div
        ref={fig.ref}
        className={fig.className}
        style={fig.style}
        data-reveal={fig["data-reveal"]}
      >
        {figure}
      </div>
    </section>
  );
}

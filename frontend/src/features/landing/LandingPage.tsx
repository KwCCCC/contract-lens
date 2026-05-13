import { useState } from "react";

import { useConfig, useSamples } from "@/api/queries";
import { useReveal } from "@/lib/useReveal";

import { MissionSection } from "./MissionSection";
import { SamplesSection } from "./SamplesSection";
import { UploadModal } from "./UploadModal";

export function LandingPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const config = useConfig();
  const { data: samples, isLoading: isSamplesLoading } = useSamples();

  return (
    <main className="relative" data-testid="page-landing">
      <BackgroundGrid />
      <div className="relative max-w-5xl mx-auto px-6 pt-16 pb-24 sm:pt-24 sm:pb-32">
        <Hero
          onUploadClick={() => setUploadOpen(true)}
          maxMb={config.max_upload_mb}
          maxPages={config.max_pages}
          extLabel={config.allowed_extensions.join(", ")}
        />
        <MissionSection />
        <SamplesSection samples={samples ?? []} isLoading={isSamplesLoading} />
        <Footnote />
      </div>
      <UploadModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        config={config}
      />
    </main>
  );
}

function BackgroundGrid() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      <div
        className="absolute inset-x-0 top-0 h-[520px] opacity-[0.32]"
        style={{
          backgroundImage:
            "linear-gradient(hsl(var(--ink-100)) 1px, transparent 1px), linear-gradient(90deg, hsl(var(--ink-100)) 1px, transparent 1px)",
          backgroundSize: "56px 56px",
          maskImage:
            "linear-gradient(to bottom, black 0%, black 55%, transparent 100%)",
          WebkitMaskImage:
            "linear-gradient(to bottom, black 0%, black 55%, transparent 100%)",
        }}
      />
    </div>
  );
}

function Hero({
  onUploadClick,
  maxMb,
  maxPages,
  extLabel,
}: {
  onUploadClick: () => void;
  maxMb: number;
  maxPages: number;
  extLabel: string;
}) {
  const h1Reveal = useReveal<HTMLHeadingElement>({ delay: 0 });
  const ledeReveal = useReveal<HTMLParagraphElement>({ delay: 120 });
  const ctaReveal = useReveal<HTMLDivElement>({ delay: 220 });

  return (
    <section className="relative">
      <h1
        ref={h1Reveal.ref}
        className={`${h1Reveal.className} text-[40px] sm:text-[60px] leading-[1.08] font-extrabold text-ink-900 tracking-[-0.025em] mb-7 break-keep`}
        style={h1Reveal.style}
        data-reveal={h1Reveal["data-reveal"]}
      >
        내 계약서가
        <br />
        <span className="text-ink-400 font-bold">표준과 어디서</span>{" "}
        <span className="relative inline-block">
          <span className="relative z-10">다른지</span>
          <svg
            aria-hidden="true"
            className="absolute -bottom-1 left-0 w-full h-2.5"
            viewBox="0 0 220 12"
            preserveAspectRatio="none"
          >
            <path
              d="M2 8 C 60 2, 130 12, 218 4"
              stroke="hsl(var(--cta-500))"
              strokeWidth="3"
              fill="none"
              strokeLinecap="round"
            />
          </svg>
        </span>
        <span className="text-ink-400 font-bold">.</span>
      </h1>

      <p
        ref={ledeReveal.ref}
        className={`${ledeReveal.className} text-[16px] sm:text-[17px] leading-[1.75] text-ink-700 max-w-[40rem] mb-12 break-keep`}
        style={ledeReveal.style}
        data-reveal={ledeReveal["data-reveal"]}
      >
        계약서 PDF 한 장을 올리면 고용노동부·공정위·국토부 표준계약서, 대법원
        판례, 업종 통계와 조항별로 맞춰보고{" "}
        <span className="font-semibold text-ink-900 underline decoration-cta-500 decoration-2 underline-offset-4">
          차이가 있는 부분만 추려서
        </span>{" "}
        보여드립니다. 위법 여부는 가리지 않습니다 — 우려되는 조항은 변호사
        자문으로 이어드립니다.
      </p>

      <div
        ref={ctaReveal.ref}
        className={`${ctaReveal.className} flex flex-col sm:flex-row items-stretch sm:items-center gap-3 mb-16`}
        style={ctaReveal.style}
        data-reveal={ctaReveal["data-reveal"]}
      >
        <button
          type="button"
          onClick={onUploadClick}
          className="group inline-flex items-center justify-center gap-2.5 bg-ink-900 text-paper px-7 py-4 rounded-md text-[14px] font-semibold hover:bg-ink-700 active:bg-ink-900 transition-colors shadow-[0_1px_0_0_rgba(255,255,255,0.4)_inset,0_8px_24px_-12px_rgba(15,23,42,0.5)]"
          data-testid="hero-cta"
        >
          <UploadIcon className="w-4 h-4" />
          계약서 올려보기
          <span className="text-ink-300 font-mono text-[11px] ml-1.5">
            {extLabel.replace(/\s+/g, "")}
          </span>
        </button>
        <span
          role="button"
          tabIndex={0}
          data-testid="upload-zone"
          aria-label="내 계약서 업로드"
          onClick={onUploadClick}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              onUploadClick();
            }
          }}
          className="inline-flex items-center gap-2 text-[13px] text-ink-400 hover:text-ink-700 cursor-pointer transition-colors px-2"
        >
          또는 끌어 놓기
          <span className="font-mono text-[10px] text-ink-300">
            ≤ {maxMb}MB · {maxPages}p
          </span>
        </span>
      </div>

      <Numbers />
    </section>
  );
}

type NumberItemData = {
  value: string;
  suffix: string;
  label: string;
  delay: number;
};

function Numbers() {
  const items: NumberItemData[] = [
    { value: "18", suffix: "건", label: "정부 표준계약서 조항", delay: 0 },
    { value: "55", suffix: "건", label: "대법원·하급심 판례", delay: 80 },
    { value: "6", suffix: "종", label: "업종별 임금·근로 통계", delay: 160 },
    { value: "30", suffix: "초", label: "평균 분석 소요", delay: 240 },
  ];
  return (
    <div className="border-t border-b border-ink-100 py-8 grid grid-cols-2 sm:grid-cols-4 gap-y-7 gap-x-4">
      {items.map((it, i) => (
        <NumberItem key={it.label} item={it} index={i} />
      ))}
    </div>
  );
}

function NumberItem({ item, index }: { item: NumberItemData; index: number }) {
  const r = useReveal<HTMLDivElement>({ delay: item.delay });
  return (
    <div
      ref={r.ref}
      className={`${r.className} text-left ${
        index > 0 ? "sm:border-l sm:border-ink-100 sm:pl-6" : "sm:pl-0"
      }`}
      style={r.style}
      data-reveal={r["data-reveal"]}
    >
      <div className="text-[36px] sm:text-[40px] leading-none font-extrabold text-ink-900 tracking-[-0.03em] tabular-nums">
        {item.value}
        <span className="text-[15px] font-medium text-ink-400 ml-0.5 tracking-normal">
          {item.suffix}
        </span>
      </div>
      <div className="text-[11px] font-medium text-ink-400 mt-2.5 tracking-wide">
        {item.label}
      </div>
    </div>
  );
}

function UploadIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 16 16"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
      fill="none"
    >
      <path
        d="M8 2v9m0-9-3 3m3-3 3 3M3 12v1.5A1.5 1.5 0 0 0 4.5 15h7a1.5 1.5 0 0 0 1.5-1.5V12"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function Footnote() {
  const l1 = useReveal<HTMLDivElement>({ delay: 0 });
  const l2 = useReveal<HTMLDivElement>({ delay: 100 });
  const l3 = useReveal<HTMLParagraphElement>({ delay: 180 });
  return (
    <footer className="mt-8 border-t border-ink-100 pt-14 pb-20 text-[12.5px] text-ink-500 flex flex-col gap-2">
      <div
        ref={l1.ref}
        className={l1.className}
        style={l1.style}
        data-reveal={l1["data-reveal"]}
      >
        <strong className="text-ink-900 font-bold">계약돋보기</strong> · 연고전 AI 해커톤 Business Track
      </div>
      <div
        ref={l2.ref}
        className={l2.className}
        style={l2.style}
        data-reveal={l2["data-reveal"]}
      >
        위탁 고지 · Upstage AI · 자동 폐기
      </div>
      <p
        ref={l3.ref}
        className={`${l3.className} text-[11px] font-mono leading-relaxed text-ink-300 max-w-md break-keep mt-2`}
        style={l3.style}
        data-reveal={l3["data-reveal"]}
      >
        ※ 본 서비스는 비교 사실만 제공합니다. 위법 여부 판단은 변호사법 §109 에
        따라 하지 않으며, 구체적 사안은 변호사 자문이 필요합니다.
      </p>
    </footer>
  );
}

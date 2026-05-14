import type { SampleMeta } from "@/api/queries";
import { Skeleton } from "@/components/ui/skeleton";
import { useReveal } from "@/lib/useReveal";

import { SampleCard } from "./SampleCard";

type Props = {
  samples: SampleMeta[];
  isLoading: boolean;
};

function SampleCardSkeleton({ idx }: { idx: number }) {
  return (
    <div
      data-testid="sample-skeleton"
      className="bg-white border border-ink-100 p-6"
    >
      <div className="flex items-center justify-between mb-5">
        <div className="font-mono text-[10px] text-ink-300 tracking-widest">
          Case · 0{idx + 1}
        </div>
        <Skeleton className="h-4 w-12" />
      </div>
      <Skeleton className="h-6 w-44 mb-2" />
      <Skeleton className="h-3 w-40 mb-1" />
      <Skeleton className="h-3 w-28" />
    </div>
  );
}

export function SamplesSection({ samples, isLoading }: Props) {
  const h2 = useReveal<HTMLHeadingElement>({ delay: 0 });
  const sub = useReveal<HTMLParagraphElement>({ delay: 80 });

  if (!isLoading && samples.length === 0) return null;
  return (
    <section data-testid="samples-section" className="mt-32 sm:mt-44">
      <header className="mb-10">
        <h2
          ref={h2.ref}
          className={`${h2.className} text-[26px] sm:text-[32px] font-extrabold text-ink-900 tracking-[-0.02em] leading-tight break-keep`}
          style={h2.style}
          data-reveal={h2["data-reveal"]}
        >
          실제 계약서 3건으로 먼저 보기
        </h2>
        <p
          ref={sub.ref}
          className={`${sub.className} text-sm text-ink-500 mt-3 max-w-xl leading-relaxed break-keep`}
          style={sub.style}
          data-reveal={sub["data-reveal"]}
        >
          업로드 없이 분석 결과를 바로 확인할 수 있습니다. 정확히 어떤 차이를 어떻게 보여주는지 가늠해보세요.
        </p>
      </header>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => (
              <SampleCardSkeleton key={i} idx={i} />
            ))
          : samples
              .slice(0, 3)
              .map((s, i) => (
                <SampleCard
                  key={s.id}
                  sample={s}
                  delay={i === 0 ? 0 : i === 1 ? 120 : 240}
                />
              ))}
      </div>
    </section>
  );
}

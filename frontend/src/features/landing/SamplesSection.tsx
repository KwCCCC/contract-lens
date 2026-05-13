import type { SampleMeta } from "@/api/queries";
import { Skeleton } from "@/components/ui/skeleton";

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
  if (!isLoading && samples.length === 0) return null;
  return (
    <section data-testid="samples-section" className="mt-24">
      <header className="mb-10">
        <h2 className="text-[26px] sm:text-[32px] font-extrabold text-ink-900 tracking-[-0.02em] leading-tight break-keep">
          업로드 전에, 분석된 사례부터 살펴보세요.
        </h2>
        <p className="text-sm text-ink-500 mt-3 max-w-xl leading-relaxed break-keep">
          서로 다른 세 가지 계약서를 미리 돌려놓았습니다. 어떤 항목이 표준과
          어떻게 다른지, 카드를 눌러 그대로 확인해보세요.
        </p>
      </header>
      <div className="grid grid-cols-1 md:grid-cols-3 border border-ink-100 bg-white divide-y md:divide-y-0 md:divide-x divide-ink-100">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => (
              <SampleCardSkeleton key={i} idx={i} />
            ))
          : samples
              .slice(0, 3)
              .map((s, i) => <SampleCard key={s.id} sample={s} index={i} />)}
      </div>
    </section>
  );
}

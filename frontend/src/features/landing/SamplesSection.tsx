import type { SampleMeta } from "@/api/queries";
import { Skeleton } from "@/components/ui/skeleton";

import { SampleCard } from "./SampleCard";

type Props = {
  samples: SampleMeta[];
  isLoading: boolean;
};

function SampleCardSkeleton() {
  return (
    <div
      data-testid="sample-skeleton"
      className="bg-white border border-slate-200 rounded-lg p-5 shadow-card"
    >
      <Skeleton className="h-3 w-20 mb-2" />
      <Skeleton className="h-5 w-32 mb-1" />
      <Skeleton className="h-3 w-40" />
    </div>
  );
}

export function SamplesSection({ samples, isLoading }: Props) {
  if (!isLoading && samples.length === 0) return null;
  return (
    <section
      data-testid="samples-section"
      className="border-t border-slate-200 pt-8 mt-10"
    >
      <div className="text-center mb-5">
        <span className="text-xs text-slate-500 uppercase tracking-wider">
          또는 사전 분석된 샘플로 체험
        </span>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 max-w-3xl mx-auto">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => <SampleCardSkeleton key={i} />)
          : samples.map((s) => <SampleCard key={s.id} sample={s} />)}
      </div>
    </section>
  );
}

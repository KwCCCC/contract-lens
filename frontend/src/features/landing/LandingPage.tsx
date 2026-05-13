import { useState } from "react";

import { useConfig, useSamples } from "@/api/queries";

import { SamplesSection } from "./SamplesSection";
import { UploadModal } from "./UploadModal";

export function LandingPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const config = useConfig();
  const { data: samples, isLoading: isSamplesLoading } = useSamples();

  return (
    <main className="max-w-6xl mx-auto px-6 py-12" data-testid="page-landing">
      <Hero onUploadClick={() => setUploadOpen(true)} maxMb={config.max_upload_mb} maxPages={config.max_pages} extLabel={config.allowed_extensions.join(", ")} />
      <SamplesSection samples={samples ?? []} isLoading={isSamplesLoading} />
      <UploadModal open={uploadOpen} onClose={() => setUploadOpen(false)} config={config} />
    </main>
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
  return (
    <section className="text-center mb-10">
      <div className="text-xs font-semibold text-blue-700 uppercase tracking-wider mb-2">
        연고전 AI 해커톤 2026 · Business Track
      </div>
      <h1 className="text-3xl font-extrabold text-slate-900 mb-3">
        내 계약서, 표준과 얼마나 다를까?
      </h1>
      <p className="text-base text-slate-500 max-w-xl mx-auto mb-8">
        정부 표준계약서 · 시장 통계 · 판례 DB 와 비교해 차이점만 30초 안에 리포트. 위법 판단 없음.
      </p>

      <div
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
        className="max-w-xl mx-auto bg-white border-2 border-dashed border-blue-600 rounded-xl p-10 hover:bg-blue-50 cursor-pointer focus-within:ring-2 focus-within:ring-blue-600"
      >
        <div className="text-base font-semibold text-slate-900 mb-1">
          파일을 끌어 놓거나 클릭해 업로드
        </div>
        <p className="text-xs text-slate-500">
          {extLabel} · 최대 {maxMb}MB · {maxPages}페이지
        </p>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onUploadClick();
          }}
          className="mt-4 text-sm font-medium bg-blue-600 text-white px-6 py-2.5 rounded-md hover:bg-blue-700"
        >
          계약서 선택
        </button>
      </div>
    </section>
  );
}

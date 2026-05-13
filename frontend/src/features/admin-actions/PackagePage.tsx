import { useSearchParams } from "react-router-dom";
import { PackageSteps } from "./PackageSteps";

export function PackagePage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";

  if (!token) {
    return (
      <div className="p-8 text-center text-slate-600">
        <p>유효하지 않은 패키지 토큰입니다.</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[1fr_360px] gap-6 py-8">
      <main className="space-y-6">
        <header>
          <p className="font-mono text-[10px] uppercase tracking-[0.24em] text-slate-500">
            행정 진정 패키지
          </p>
          <h1 className="text-2xl font-extrabold text-slate-900 mt-1">
            임금체불 — 고용노동부 진정 4 단계
          </h1>
        </header>
        <PackageSteps token={token} />
        <footer className="text-xs text-slate-500 pt-4 border-t border-slate-200">
          본 패키지는 양식과 절차 안내만 제공합니다. 진정서 본문 자동 작성·대행은 제공하지 않으며 법률 판단을 내리지 않습니다 (행정사법 §35 / 변호사법 §109 / 공인노무사법 §27).
        </footer>
      </main>
      <aside className="lg:border-l lg:pl-6 lg:border-slate-200">
        <div className="p-6 bg-slate-50 border border-slate-200 rounded-lg">
          <p className="font-mono text-[10px] uppercase tracking-[0.24em] text-slate-500">
            SOLAR Q&A
          </p>
          <p className="text-sm text-slate-600 mt-2">챗봇 패널은 곧 연결됩니다.</p>
        </div>
      </aside>
    </div>
  );
}

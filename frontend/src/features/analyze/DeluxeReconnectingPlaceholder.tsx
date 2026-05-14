import { Loader2 } from "lucide-react";

export function DeluxeReconnectingPlaceholder() {
  return (
    <div
      data-testid="deluxe-reconnecting"
      className="bg-slate-50 border border-dashed border-slate-200 rounded-xl px-6 py-16 text-center"
    >
      <Loader2 className="w-7 h-7 text-blue-700 animate-spin mx-auto mb-3" />
      <div className="text-sm font-medium text-slate-700">다음 cell 시작 대기 중...</div>
      <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
        분석은 계속 진행 중이며, 곧 라이브 뷰가 복원됩니다.
      </p>
    </div>
  );
}

import { useState } from "react";
import { useNavigate } from "react-router-dom";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

type Props = {
  open: boolean;
  onClose: () => void;
};

export function PaymentModal({ open, onClose }: Props) {
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  async function confirm() {
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/packages/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ package_kind: "labor_grievance" }),
      });
      if (!res.ok) throw new Error("결제 처리 실패");
      const body = await res.json();
      navigate(`/package?token=${body.package_token}`);
    } catch {
      setError("결제 처리 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="payment-modal-title"
      className="fixed inset-0 bg-slate-900/40 flex items-center justify-center z-50 p-4"
      onClick={onClose}
    >
      <div
        data-testid="payment-modal"
        className="bg-white rounded-lg shadow-cardHover w-full max-w-sm p-6"
        onClick={e => e.stopPropagation()}
      >
        <header className="mb-4">
          <p className="font-mono text-[10px] uppercase tracking-[0.24em] text-slate-500">
            1회 결제
          </p>
          <h2 id="payment-modal-title" className="text-xl font-extrabold text-slate-900 mt-1">
            행정 진정 패키지
          </h2>
        </header>
        <div className="space-y-2 text-sm text-slate-700 mb-5">
          <p>
            <span className="text-2xl font-extrabold text-slate-900 tabular-nums">9,900</span>
            <span className="text-base text-slate-500">원</span>
          </p>
          <ul className="list-disc list-inside space-y-1 text-xs text-slate-600">
            <li>표준 양식 다운로드</li>
            <li>4 단계 절차 가이드 + 체크리스트</li>
            <li>SOLAR Q&A 도우미 50 메시지</li>
          </ul>
        </div>
        {error && <p className="text-xs text-rose-600 mb-3">{error}</p>}
        <button
          type="button"
          onClick={confirm}
          disabled={submitting}
          className="w-full bg-cta-500 hover:bg-cta-600 disabled:bg-slate-300 text-white font-bold py-2.5 rounded-md transition-colors"
        >
          {submitting ? "처리 중..." : "패키지 받기 · 9,900원"}
        </button>
        <button
          type="button"
          onClick={onClose}
          className="w-full text-slate-500 hover:text-slate-700 py-2 mt-2 text-sm transition-colors"
        >
          나중에
        </button>
        <p className="text-[11px] text-slate-500 mt-3">
          데모용 결제입니다. 실 PG 연동 없이 패키지 토큰이 즉시 발급됩니다.
        </p>
      </div>
    </div>
  );
}

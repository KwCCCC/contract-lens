import { useState } from "react";

import { adminFetch } from "./adminFetch";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "success"; deleted: number }
  | { kind: "error"; message: string };

const CONFIRM_MESSAGE =
  "응답 캐시 매핑을 모두 삭제합니다. 기존 보고서 URL은 유지되지만, 다음 분석은 캐시 미스로 진행됩니다. 진행할까요?";

export function CacheClearPanel() {
  const [state, setState] = useState<State>({ kind: "idle" });

  async function handleClick() {
    if (!window.confirm(CONFIRM_MESSAGE)) return;
    setState({ kind: "loading" });
    try {
      const res = await adminFetch<{ deleted: number }>("/api/v1/admin/cache/clear", {
        method: "POST",
      });
      setState({ kind: "success", deleted: res.deleted });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "캐시 초기화에 실패했습니다.";
      setState({ kind: "error", message });
    }
  }

  return (
    <section
      data-testid="cache-clear-panel"
      className="bg-white border border-slate-200 rounded-lg p-5"
    >
      <h3 className="text-sm font-semibold text-slate-700 uppercase tracking-wider mb-3">
        유지보수
      </h3>
      <p className="text-sm text-slate-600 mb-4">
        DB에 저장된 응답 캐시 매핑(sha256 -&gt; 보고서)을 모두 삭제합니다.
        기존 보고서 URL은 그대로 유지되며, 다음 분석은 캐시 미스로 진행됩니다.
      </p>
      <div className="flex items-center gap-3">
        <button
          type="button"
          data-testid="cache-clear-button"
          onClick={handleClick}
          disabled={state.kind === "loading"}
          className="text-sm font-medium px-3 py-2 rounded-md border border-red-300 text-red-700 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {state.kind === "loading" ? "초기화 중..." : "응답 캐시 초기화"}
        </button>
        {state.kind === "success" && (
          <span
            data-testid="cache-clear-result"
            className="text-sm text-emerald-700"
          >
            {state.deleted}건 삭제됨
          </span>
        )}
        {state.kind === "error" && (
          <span
            data-testid="cache-clear-error"
            className="text-sm text-red-700"
          >
            실패: {state.message}
          </span>
        )}
      </div>
    </section>
  );
}

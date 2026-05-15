import { useEffect, useState } from "react";

import { adminFetch } from "./adminFetch";

type CacheEntry = {
  sha256: string;
  report_id: string;
  hit_count: number;
  created_at: string;
};

type EntriesResponse = {
  items: CacheEntry[];
  total: number;
};

type ClearState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "success"; deleted: number }
  | { kind: "error"; message: string };

type ListState =
  | { kind: "loading" }
  | { kind: "loaded"; items: CacheEntry[]; total: number }
  | { kind: "error"; message: string };

const CONFIRM_CLEAR_ALL =
  "응답 캐시 매핑을 모두 삭제합니다. 기존 보고서 URL은 유지되지만, 다음 분석은 캐시 미스로 진행됩니다. 진행할까요?";

const CONFIRM_DELETE_ONE =
  "이 캐시 항목을 삭제할까요? 다음에 같은 파일을 분석하면 캐시 미스로 처리됩니다.";

function formatCreatedAt(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function CacheClearPanel() {
  const [clearState, setClearState] = useState<ClearState>({ kind: "idle" });
  const [listState, setListState] = useState<ListState>({ kind: "loading" });
  const [deletingShas, setDeletingShas] = useState<Set<string>>(new Set());

  async function loadEntries() {
    setListState({ kind: "loading" });
    try {
      const res = await adminFetch<EntriesResponse>(
        "/api/v1/admin/cache/entries",
      );
      setListState({ kind: "loaded", items: res.items, total: res.total });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "캐시 목록을 불러오지 못했습니다.";
      setListState({ kind: "error", message });
    }
  }

  useEffect(() => {
    void loadEntries();
  }, []);

  async function handleDeleteOne(sha256: string) {
    if (!window.confirm(CONFIRM_DELETE_ONE)) return;
    setDeletingShas((prev) => {
      const next = new Set(prev);
      next.add(sha256);
      return next;
    });
    try {
      await adminFetch<{ deleted: boolean }>(
        `/api/v1/admin/cache/entries/${sha256}`,
        { method: "DELETE" },
      );
      setListState((prev) => {
        if (prev.kind !== "loaded") return prev;
        return {
          kind: "loaded",
          items: prev.items.filter((e) => e.sha256 !== sha256),
          total: Math.max(0, prev.total - 1),
        };
      });
    } catch {
      /* 삭제 실패 시 행은 유지 — 사용자가 다시 시도 */
    } finally {
      setDeletingShas((prev) => {
        const next = new Set(prev);
        next.delete(sha256);
        return next;
      });
    }
  }

  async function handleClearAll() {
    if (!window.confirm(CONFIRM_CLEAR_ALL)) return;
    setClearState({ kind: "loading" });
    try {
      const res = await adminFetch<{ deleted: number }>(
        "/api/v1/admin/cache/clear",
        { method: "POST" },
      );
      setClearState({ kind: "success", deleted: res.deleted });
      await loadEntries();
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "캐시 초기화에 실패했습니다.";
      setClearState({ kind: "error", message });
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
        DB에 저장된 응답 캐시 매핑(sha256 -&gt; 보고서)을 항목별로, 또는 전체
        한꺼번에 삭제할 수 있습니다. 삭제 후 같은 파일을 다시 분석하면 캐시
        미스로 새로 처리됩니다.
      </p>
      <div className="flex items-center gap-3 mb-5">
        <button
          type="button"
          data-testid="cache-clear-button"
          onClick={handleClearAll}
          disabled={clearState.kind === "loading"}
          className="text-sm font-medium px-3 py-2 rounded-md border border-red-300 text-red-700 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {clearState.kind === "loading"
            ? "초기화 중..."
            : "응답 캐시 전체 초기화"}
        </button>
        {clearState.kind === "success" && (
          <span
            data-testid="cache-clear-result"
            className="text-sm text-emerald-700"
          >
            {clearState.deleted}건 삭제됨
          </span>
        )}
        {clearState.kind === "error" && (
          <span
            data-testid="cache-clear-error"
            className="text-sm text-red-700"
          >
            실패: {clearState.message}
          </span>
        )}
      </div>

      <div className="border-t border-slate-100 pt-4">
        <div className="flex items-baseline justify-between mb-2">
          <div className="text-sm font-semibold text-slate-700">캐시 엔트리</div>
          {listState.kind === "loaded" && (
            <div className="text-xs text-slate-500">
              최근 {listState.items.length}건 / 전체 {listState.total}건
            </div>
          )}
        </div>

        {listState.kind === "loading" && (
          <p className="text-sm text-slate-500">불러오는 중...</p>
        )}
        {listState.kind === "error" && (
          <p data-testid="cache-entries-error" className="text-sm text-red-700">
            목록 로드 실패: {listState.message}
          </p>
        )}
        {listState.kind === "loaded" && listState.items.length === 0 && (
          <p
            data-testid="cache-entries-empty"
            className="text-sm text-slate-500"
          >
            캐시 항목이 없습니다.
          </p>
        )}
        {listState.kind === "loaded" && listState.items.length > 0 && (
          <>
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-2 pr-3 font-medium">sha256</th>
                  <th className="py-2 pr-3 font-medium">생성일</th>
                  <th className="py-2 pr-3 font-medium text-right">hits</th>
                  <th className="py-2 pr-3 font-medium">보고서</th>
                  <th className="py-2 pl-3 font-medium text-right">&nbsp;</th>
                </tr>
              </thead>
              <tbody className="text-slate-700">
                {listState.items.map((e) => (
                  <tr
                    key={e.sha256}
                    data-testid="cache-entry-row"
                    className="border-b border-slate-100"
                  >
                    <td className="py-2 pr-3 font-mono text-slate-600">
                      {e.sha256.slice(0, 12)}
                      <span className="text-slate-400">…</span>
                    </td>
                    <td className="py-2 pr-3">
                      {formatCreatedAt(e.created_at)}
                    </td>
                    <td className="py-2 pr-3 text-right">{e.hit_count}</td>
                    <td className="py-2 pr-3">
                      <a
                        data-testid="cache-entry-report-link"
                        href={`/report/${e.report_id}`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-blue-600 hover:underline"
                      >
                        열기 ↗
                      </a>
                    </td>
                    <td className="py-2 pl-3 text-right">
                      <button
                        type="button"
                        data-testid="cache-entry-delete"
                        onClick={() => void handleDeleteOne(e.sha256)}
                        disabled={deletingShas.has(e.sha256)}
                        className="text-xs font-medium px-2.5 py-1 rounded border border-red-300 text-red-700 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        {deletingShas.has(e.sha256) ? "삭제 중..." : "삭제"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {listState.total > listState.items.length && (
              <p
                data-testid="cache-entries-overflow"
                className="text-xs text-slate-500 mt-3"
              >
                전체 {listState.total}건 중 최근 {listState.items.length}건을
                표시합니다. 더 많이 정리하려면 위의 "전체 초기화"를 사용하세요.
              </p>
            )}
          </>
        )}
      </div>
    </section>
  );
}

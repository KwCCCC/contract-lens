import { useEffect, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";

import {
  ADMIN_AUTH_RESET_EVENT,
  getAdminToken,
  setAdminToken as persistToken,
} from "./adminFetch";

export function AdminAuthGate({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getAdminToken());
  const [draft, setDraft] = useState("");

  useEffect(() => {
    const handler = () => setToken(null);
    window.addEventListener(ADMIN_AUTH_RESET_EVENT, handler);
    return () => window.removeEventListener(ADMIN_AUTH_RESET_EVENT, handler);
  }, []);

  if (token) {
    return <>{children}</>;
  }

  return (
    <div
      data-testid="admin-auth-gate"
      className="max-w-md mx-auto px-6 py-16 text-center"
    >
      <h2 className="text-lg font-semibold text-slate-900 mb-2">관리자 토큰 입력</h2>
      <p className="text-xs text-slate-500 mb-6">
        세션 스토리지에 저장됩니다. 탭을 닫으면 폐기됩니다.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!draft) return;
          persistToken(draft);
          setToken(draft);
        }}
        className="space-y-3"
      >
        <label className="block text-left text-xs text-slate-600">
          관리자 토큰
          <input
            type="password"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            data-testid="admin-token-input"
            aria-label="관리자 토큰"
            className="block w-full mt-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
        </label>
        <Button type="submit" disabled={!draft} data-testid="admin-token-submit">
          확인
        </Button>
      </form>
    </div>
  );
}

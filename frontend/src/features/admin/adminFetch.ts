import { ProblemError } from "@/api/problem";

const STORAGE_KEY = "admin_token";
const RESET_EVENT = "admin-auth-reset";

const baseUrl =
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://localhost:8000";

export function getAdminToken(): string | null {
  try {
    return sessionStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setAdminToken(token: string): void {
  try {
    sessionStorage.setItem(STORAGE_KEY, token);
  } catch {
    /* sessionStorage 제한 환경 무시 */
  }
}

export function clearAdminToken(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    /* sessionStorage 제한 환경 무시 */
  }
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(RESET_EVENT));
  }
}

export const ADMIN_AUTH_RESET_EVENT = RESET_EVENT;

export async function adminFetch<T = unknown>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const token = getAdminToken() ?? "";
  const url = path.startsWith("http") ? path : `${baseUrl}${path}`;
  const headers = new Headers(init.headers);
  headers.set("X-Admin-Token", token);
  const response = await fetch(url, { ...init, headers });
  if (response.status === 401) {
    clearAdminToken();
    throw new ProblemError({
      type: "about:blank",
      title: "관리자 토큰이 유효하지 않습니다",
      status: 401,
      code: "forbidden_admin",
    });
  }
  if (!response.ok) {
    throw new ProblemError({
      type: "about:blank",
      title: response.statusText || "요청 실패",
      status: response.status,
      code: "http_error",
    });
  }
  const ct = response.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) {
    return (await response.json()) as T;
  }
  return undefined as T;
}

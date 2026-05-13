import { useEffect } from "react";

export interface UseOptInGuardArgs {
  shouldGuard: boolean;
  jobId?: string;
}

export function useOptInGuard({ shouldGuard, jobId }: UseOptInGuardArgs): void {
  useEffect(() => {
    if (!shouldGuard) return;

    const beforeUnload = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };

    const pageHide = () => {
      if (!jobId) return;
      const base =
        (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://localhost:8000";
      const url = `${base}/api/v1/jobs/${jobId}/opt-in`;
      const blob = new Blob([JSON.stringify({ opt_in: false })], {
        type: "application/json",
      });
      navigator.sendBeacon(url, blob);
    };

    window.addEventListener("beforeunload", beforeUnload);
    window.addEventListener("pagehide", pageHide);
    return () => {
      window.removeEventListener("beforeunload", beforeUnload);
      window.removeEventListener("pagehide", pageHide);
    };
  }, [shouldGuard, jobId]);
}

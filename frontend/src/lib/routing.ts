import type { NavigateFunction } from "react-router-dom";

export type NavigateMode = "A" | "B" | "terminal";

export interface NavigateAfterModeArgs {
  mode: NavigateMode;
  to: string;
}

export type NavigateLike = NavigateFunction | ((to: string, opts: { replace: boolean }) => void);

export function navigateAfterMode(nav: NavigateLike, { mode, to }: NavigateAfterModeArgs): void {
  const replace = mode !== "A";
  (nav as (to: string, opts: { replace: boolean }) => void)(to, { replace });
}

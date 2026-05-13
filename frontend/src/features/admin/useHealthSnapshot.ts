import { useQuery } from "@tanstack/react-query";

import { adminFetch } from "./adminFetch";
import type { HealthSnapshot } from "./types";

export const HEALTH_SNAPSHOT_QUERY_KEY = ["admin", "health-snapshot"] as const;
export const HEALTH_SNAPSHOT_POLL_MS = 5000;

export function useHealthSnapshot() {
  return useQuery({
    queryKey: HEALTH_SNAPSHOT_QUERY_KEY,
    queryFn: () => adminFetch<HealthSnapshot>("/api/v1/admin/health-snapshot"),
    refetchInterval: HEALTH_SNAPSHOT_POLL_MS,
    retry: 0,
  });
}

import createClient from "openapi-fetch";

import { ProblemDetailsSchema, ProblemError } from "@/api/problem";
import type { paths } from "@/api/openapi";

const baseUrl =
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://localhost:8000";

export const api = createClient<paths>({
  baseUrl,
  credentials: "omit",
  fetch: (...args) => globalThis.fetch(...(args as Parameters<typeof globalThis.fetch>)),
});

api.use({
  async onResponse({ response }) {
    if (response.ok) return;
    const contentType = response.headers.get("content-type") ?? "";
    let detail;
    if (
      contentType.includes("application/problem+json") ||
      contentType.includes("application/json")
    ) {
      const parsed = ProblemDetailsSchema.safeParse(await response.clone().json());
      detail = parsed.success
        ? parsed.data
        : {
            type: "about:blank",
            title: response.statusText,
            status: response.status,
            code: "http_error",
          };
    } else {
      detail = {
        type: "about:blank",
        title: response.statusText,
        status: response.status,
        code: "http_error",
      };
    }
    throw new ProblemError(detail);
  },
});

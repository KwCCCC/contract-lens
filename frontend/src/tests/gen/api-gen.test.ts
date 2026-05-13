import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";

const API_DIR = path.resolve(__dirname, "../../api");

describe("pnpm gen artifacts (D-53 spec-12 §6.5)", () => {
  it("openapi.ts has paths typedef including /api/v1/jobs", () => {
    const src = fs.readFileSync(path.join(API_DIR, "openapi.ts"), "utf8");
    expect(src).toMatch(/export interface paths/);
    expect(src).toMatch(/\/api\/v1\/jobs/);
  });

  it("events.ts exports the 5 SSE event types", () => {
    const src = fs.readFileSync(path.join(API_DIR, "events.ts"), "utf8");
    expect(src).toMatch(/StageEvent/);
    expect(src).toMatch(/ProgressEvent/);
    expect(src).toMatch(/DoneEvent/);
    expect(src).toMatch(/ErrorEvent/);
    expect(src).toMatch(/CancelledEvent/);
  });

  it("events.zod.ts exposes a zod schema for runtime validation", () => {
    const src = fs.readFileSync(path.join(API_DIR, "events.zod.ts"), "utf8");
    expect(src).toMatch(/from "zod"/);
    expect(src).toMatch(/z\.(object|discriminatedUnion|any|union)/);
  });
});

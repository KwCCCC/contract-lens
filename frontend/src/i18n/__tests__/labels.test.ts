import { describe, expect, test } from "vitest";

import { AGENT_LABEL, LOOP_ROLE_LABEL } from "../agent-labels";
import { DISPLAY_STAGE_LABEL, DISPLAY_STAGE_ORDER, toDisplayStage } from "../stage-labels";

describe("display stages", () => {
  test("classifying and retrieving fold into 'matching'", () => {
    expect(toDisplayStage("classifying")).toBe("matching");
    expect(toDisplayStage("retrieving")).toBe("matching");
  });
  test("prep stages fold into 'prep'", () => {
    expect(toDisplayStage("queued")).toBe("prep");
    expect(toDisplayStage("format_conversion")).toBe("prep");
  });
  test("comparing maps to comparing", () => {
    expect(toDisplayStage("comparing")).toBe("comparing");
  });
  test("order excludes prep and done", () => {
    expect(DISPLAY_STAGE_ORDER).toEqual(["reading", "extracting", "matching", "comparing", "assembling"]);
    expect(DISPLAY_STAGE_LABEL.comparing).toBe("표준·판례 대조");
  });
});

describe("agent + loop labels", () => {
  test("agent display names are friendly", () => {
    expect(AGENT_LABEL.a.name).toBe("기준 검토");
    expect(AGENT_LABEL.judge.name).toBe("종합 검토");
  });
  test("loop role labels", () => {
    expect(LOOP_ROLE_LABEL.act).toBe("행동");
    expect(LOOP_ROLE_LABEL.improve).toBe("개선");
  });
});

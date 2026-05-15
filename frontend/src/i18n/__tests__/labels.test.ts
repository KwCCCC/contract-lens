import { describe, expect, test } from "vitest";

import { AGENT_LABEL, LOOP_ROLE_LABEL } from "../agent-labels";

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

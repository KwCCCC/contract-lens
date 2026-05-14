import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AgentIcon } from "../AgentIcon";

describe("AgentIcon", () => {
  test.each(["a", "b", "judge", "verifier"] as const)(
    "agent %s SVG 렌더 (data-testid 매칭)",
    (id) => {
      render(<AgentIcon agentId={id} />);
      expect(screen.getByTestId(`agent-icon-${id}`)).toBeInTheDocument();
    },
  );

  test("size prop 적용", () => {
    const { container } = render(<AgentIcon agentId="a" size={32} />);
    const svg = container.querySelector("svg");
    expect(svg?.getAttribute("width")).toBe("32");
    expect(svg?.getAttribute("height")).toBe("32");
  });

  test("default size = 18", () => {
    const { container } = render(<AgentIcon agentId="b" />);
    const svg = container.querySelector("svg");
    expect(svg?.getAttribute("width")).toBe("18");
  });

  test("verifier 는 path 2개 (shield + check)", () => {
    const { container } = render(<AgentIcon agentId="verifier" />);
    const paths = container.querySelectorAll("path");
    expect(paths.length).toBe(2);
  });
});

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from app.services.multiagent.sse import AgentId, MultiAgentBroadcaster


class AgentFinalResponseError(RuntimeError):
    pass


@dataclass(frozen=True)
class Phase:
    id: str
    label: str
    tools: list[str]
    max_turns: int


LlmCall = Callable[[list[dict], list[str]], Awaitable[dict[str, Any]]]


async def run_phase_loop(
    *,
    agent_id: AgentId,
    phases: list[Phase],
    seed_messages: list[dict[str, Any]],
    tool_registry: dict[str, Callable[..., Awaitable[Any]]],
    terminal_tool_name: str,
    terminal_schema: type[BaseModel],
    llm_call: LlmCall,
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
) -> BaseModel:
    messages = list(seed_messages)
    for phase in phases:
        await broadcaster.agent_subtask_started(
            cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id, label=phase.label,
        )
        started = time.monotonic()
        available_tools = list(phase.tools)
        if terminal_tool_name not in available_tools:
            available_tools.append(terminal_tool_name)

        for _ in range(phase.max_turns):
            response = await llm_call(messages, available_tools)
            kind = response.get("type")

            if kind == "terminal" and response.get("name") == terminal_tool_name:
                try:
                    parsed = terminal_schema.model_validate(response.get("args", {}))
                    await broadcaster.agent_subtask_done(
                        cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id,
                        duration_ms=int((time.monotonic() - started) * 1000),
                    )
                    return parsed
                except ValidationError as e:
                    messages.append({"role": "system", "content": f"submit args validation 실패: {e}. schema 맞춰 다시."})
                    continue

            if kind == "tool":
                tool_name = response.get("name")
                if tool_name not in tool_registry:
                    messages.append({"role": "system", "content": f"unknown tool: {tool_name}"})
                    continue
                args = response.get("args") or {}
                result = await tool_registry[tool_name](**args)
                messages.append({"role": "tool", "name": tool_name, "content": str(result)})
                continue

            messages.append({"role": "system", "content": "tool 또는 terminal 호출 필요."})

        await broadcaster.agent_subtask_done(
            cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id,
            duration_ms=int((time.monotonic() - started) * 1000),
        )

    messages.append({"role": "system", "content": "tool 사용 종료. 지금까지 정보로 terminal 호출만."})
    response = await llm_call(messages, [terminal_tool_name])
    if response.get("type") == "terminal" and response.get("name") == terminal_tool_name:
        try:
            return terminal_schema.model_validate(response.get("args", {}))
        except ValidationError as e:
            raise AgentFinalResponseError(f"graceful stop schema fail: {e}") from e
    raise AgentFinalResponseError("graceful stop: no terminal call")

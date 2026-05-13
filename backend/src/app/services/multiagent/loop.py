from __future__ import annotations

import inspect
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


def _describe_arg(pschema: dict[str, Any], defs: dict[str, Any]) -> str:
    """Pydantic JSON schema 의 한 property 를 LLM 친화 문자열로 변환."""
    if "$ref" in pschema:
        ref_name = pschema["$ref"].rsplit("/", 1)[-1]
        target = defs.get(ref_name, {})
        sub_props = target.get("properties", {}) or {}
        if sub_props:
            inner = ", ".join(
                f"{k}: {_describe_arg(v, defs)}" for k, v in sub_props.items()
            )
            return f"{{{inner}}}"
        return ref_name
    if pschema.get("enum"):
        vals = pschema["enum"]
        return "|".join(repr(v) for v in vals)
    type_str = pschema.get("type", "any")
    if type_str == "array":
        items = pschema.get("items", {}) or {}
        return f"[{_describe_arg(items, defs)}]"
    return type_str


def _format_tool_schemas(
    tool_names: list[str],
    tool_registry: dict[str, Callable[..., Awaitable[Any]]],
    terminal_tool_name: str,
    terminal_schema: type[BaseModel],
) -> str:
    lines: list[str] = ["## 호출 가능 tool 시그니처 (정확한 인자명 사용 필수)"]
    for name in tool_names:
        if name == terminal_tool_name:
            schema = terminal_schema.model_json_schema()
            props = schema.get("properties", {}) or {}
            required = set(schema.get("required", []) or [])
            defs = schema.get("$defs", {}) or {}
            arg_descs: list[str] = []
            for pname, pschema in props.items():
                desc = _describe_arg(pschema, defs)
                marker = "" if pname in required else "?"
                arg_descs.append(f"{pname}{marker}: {desc}")
            lines.append(f"- {name}({', '.join(arg_descs)})  # terminal: 결론 제출")
            continue
        fn = tool_registry.get(name)
        if fn is None:
            lines.append(f"- {name}(...)  # (미등록)")
            continue
        sig = inspect.signature(fn)
        params: list[str] = []
        for pname, p in sig.parameters.items():
            if p.default is inspect.Parameter.empty:
                params.append(f"{pname}")
            else:
                params.append(f"{pname}={p.default!r}")
        lines.append(f"- {name}({', '.join(params)})")
    return "\n".join(lines)


def _inject_tool_schemas(
    messages: list[dict[str, Any]],
    schema_block: str,
) -> list[dict[str, Any]]:
    """messages 끝에 schema_block 을 system 메시지로 추가. 매 turn 갱신."""
    return list(messages) + [{"role": "system", "content": schema_block}]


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
        try:
            available_tools = list(phase.tools)
            if terminal_tool_name not in available_tools:
                available_tools.append(terminal_tool_name)

            for _ in range(phase.max_turns):
                schema_block = _format_tool_schemas(
                    available_tools, tool_registry, terminal_tool_name, terminal_schema,
                )
                response = await llm_call(_inject_tool_schemas(messages, schema_block), available_tools)
                kind = response.get("type")

                if kind == "terminal" and response.get("name") == terminal_tool_name:
                    try:
                        parsed = terminal_schema.model_validate(response.get("args", {}))
                        return parsed  # finally 에서 agent_subtask_done 발행
                    except ValidationError as e:
                        messages.append({"role": "system", "content": f"submit args validation 실패: {e}. schema 맞춰 다시."})
                        continue

                if kind == "tool":
                    tool_name = response.get("name")
                    if tool_name not in tool_registry:
                        messages.append({"role": "system", "content": f"unknown tool: {tool_name}. 위 시그니처 목록의 tool 만 사용."})
                        continue
                    args = response.get("args") or {}
                    try:
                        result = await tool_registry[tool_name](**args)
                    except TypeError as e:
                        messages.append({"role": "system", "content": (
                            f"tool '{tool_name}' 인자 오류: {e}. "
                            f"위 시그니처에 적힌 정확한 인자명으로 다시 호출하세요."
                        )})
                        continue
                    except Exception as e:
                        messages.append({"role": "system", "content": (
                            f"tool '{tool_name}' 실행 실패: {type(e).__name__}: {e}. "
                            f"다른 tool 또는 terminal 호출."
                        )})
                        continue
                    messages.append({"role": "tool", "name": tool_name, "content": str(result)})
                    continue

                messages.append({"role": "system", "content": "tool 또는 terminal 호출 필요."})
        finally:
            await broadcaster.agent_subtask_done(
                cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id,
                duration_ms=int((time.monotonic() - started) * 1000),
            )

    messages.append({"role": "system", "content": "tool 사용 종료. 지금까지 정보로 terminal 호출만."})
    schema_block = _format_tool_schemas(
        [terminal_tool_name], tool_registry, terminal_tool_name, terminal_schema,
    )
    response = await llm_call(_inject_tool_schemas(messages, schema_block), [terminal_tool_name])
    if response.get("type") == "terminal" and response.get("name") == terminal_tool_name:
        try:
            return terminal_schema.model_validate(response.get("args", {}))
        except ValidationError as e:
            raise AgentFinalResponseError(f"graceful stop schema fail: {e}") from e
    raise AgentFinalResponseError("graceful stop: no terminal call")

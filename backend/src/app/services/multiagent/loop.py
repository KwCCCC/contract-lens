from __future__ import annotations

import inspect
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, get_type_hints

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
    manual: str = ""


LlmCall = Callable[[list[dict], list[dict]], Awaitable[dict[str, Any]]]


_PY_TO_JSON_TYPE = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


def _py_type_to_schema(tp: Any) -> dict[str, Any]:
    if tp in _PY_TO_JSON_TYPE:
        return {"type": _PY_TO_JSON_TYPE[tp]}
    origin = getattr(tp, "__origin__", None)
    if origin in (list, tuple):
        return {"type": "array"}
    if origin is dict:
        return {"type": "object"}
    return {"type": "string"}


def _fn_to_tool_schema(name: str, fn: Callable[..., Awaitable[Any]]) -> dict[str, Any]:
    sig = inspect.signature(fn)
    try:
        hints = get_type_hints(fn)
    except Exception:
        hints = {}
    props: dict[str, dict[str, Any]] = {}
    required: list[str] = []
    for pname, p in sig.parameters.items():
        if pname == "self":
            continue
        hint = hints.get(pname, str)
        props[pname] = _py_type_to_schema(hint)
        if p.default is inspect.Parameter.empty:
            required.append(pname)
    return {
        "type": "function",
        "function": {
            "name": name,
            "parameters": {
                "type": "object",
                "properties": props,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


def _terminal_to_tool_schema(
    name: str, terminal_schema: type[BaseModel]
) -> dict[str, Any]:
    schema = terminal_schema.model_json_schema()
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": "결론을 제출하고 종료합니다. args 를 다른 객체로 감싸지 말 것.",
            "parameters": {
                "type": schema.get("type", "object"),
                "properties": schema.get("properties", {}),
                "required": schema.get("required", []),
                "additionalProperties": False,
                **({"$defs": schema["$defs"]} if "$defs" in schema else {}),
            },
        },
    }


def _build_all_tool_schemas(
    tool_registry: dict[str, Callable[..., Awaitable[Any]]],
    terminal_tool_name: str,
    terminal_schema: type[BaseModel],
) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for name, fn in tool_registry.items():
        out[name] = _fn_to_tool_schema(name, fn)
    out[terminal_tool_name] = _terminal_to_tool_schema(terminal_tool_name, terminal_schema)
    return out


def _select_schemas(
    schemas_by_name: dict[str, dict[str, Any]], names: list[str]
) -> list[dict[str, Any]]:
    return [schemas_by_name[n] for n in names if n in schemas_by_name]


def _assistant_msg_from_response(
    response: dict[str, Any],
    valid_names: set[str] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    msg: dict[str, Any] = {"role": "assistant", "content": response.get("content") or ""}
    tcs = response.get("tool_calls") or []
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    for tc in tcs:
        if valid_names is not None and tc["name"] not in valid_names:
            dropped.append(tc)
            continue
        kept.append(tc)
    if kept:
        msg["tool_calls"] = [
            {
                "id": tc["id"],
                "type": "function",
                "function": {
                    "name": tc["name"],
                    "arguments": _to_json_str(tc.get("args") or {}),
                },
            }
            for tc in kept
        ]
    return msg, dropped


def _to_json_str(d: dict[str, Any]) -> str:
    import json

    return json.dumps(d, ensure_ascii=False)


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
    schemas_by_name = _build_all_tool_schemas(
        tool_registry, terminal_tool_name, terminal_schema
    )

    total_phases = len(phases)
    for phase_idx, phase in enumerate(phases, start=1):
        await broadcaster.agent_subtask_started(
            cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id, label=phase.label,
        )
        started = time.monotonic()
        try:
            available_tools = list(phase.tools)
            if terminal_tool_name not in available_tools:
                available_tools.append(terminal_tool_name)
            phase_schemas = _select_schemas(schemas_by_name, available_tools)
            valid_names = {s["function"]["name"] for s in phase_schemas}

            phase_brief = (
                f"[Phase {phase_idx}/{total_phases} · {phase.label}]\n"
                f"{phase.manual.strip()}" if phase.manual.strip()
                else f"[Phase {phase_idx}/{total_phases} · {phase.label}]"
            )
            messages.append({"role": "user", "content": phase_brief})

            for _ in range(phase.max_turns):
                response = await llm_call(messages, phase_schemas)
                raw_tool_calls = response.get("tool_calls") or []
                assistant_msg, dropped = _assistant_msg_from_response(response, valid_names)
                tool_calls = [tc for tc in raw_tool_calls if tc["name"] in valid_names]

                if not tool_calls:
                    messages.append(assistant_msg)
                    if dropped:
                        dropped_names = ", ".join(sorted({tc["name"] for tc in dropped}))
                        allowed_names = ", ".join(sorted(valid_names))
                        guide = (
                            f"호출하신 이름({dropped_names})은 등록된 함수가 아닙니다. "
                            f"이번 phase 에서 허용된 함수는 {allowed_names} 입니다. "
                            f"이 중 하나를 그대로 함수명으로 호출하세요."
                        )
                    else:
                        guide = (
                            "tool 호출이 필요합니다. 위 시그니처 중 하나를 호출하거나 "
                            "결론이 준비됐다면 terminal tool 을 호출하세요."
                        )
                    messages.append({"role": "user", "content": guide})
                    continue

                messages.append(assistant_msg)

                for tc in tool_calls:
                    if tc["name"] == terminal_tool_name:
                        try:
                            return terminal_schema.model_validate(tc["args"])
                        except ValidationError as e:
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tc["id"],
                                "content": f"terminal args schema 검증 실패: {e}. 정확한 스키마로 다시.",
                            })
                            continue

                    fn = tool_registry.get(tc["name"])
                    if fn is None:
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": f"unknown tool: {tc['name']}",
                        })
                        continue
                    try:
                        result = await fn(**tc["args"])
                    except TypeError as e:
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": f"인자 오류: {e}. 시그니처의 정확한 인자명으로 다시.",
                        })
                        continue
                    except Exception as e:
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": f"실행 실패 {type(e).__name__}: {e}",
                        })
                        continue
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": str(result),
                    })
        finally:
            await broadcaster.agent_subtask_done(
                cell_id=cell_id, agent_id=agent_id, subtask_id=phase.id,
                duration_ms=int((time.monotonic() - started) * 1000),
            )

    messages.append({
        "role": "user",
        "content": "더 이상 tool 사용 종료. 지금까지 정보로 terminal tool 만 호출해 결론 제출.",
    })
    final_schemas = _select_schemas(schemas_by_name, [terminal_tool_name])
    response = await llm_call(messages, final_schemas, force_tool=terminal_tool_name)
    for tc in (response.get("tool_calls") or []):
        if tc["name"] == terminal_tool_name:
            try:
                return terminal_schema.model_validate(tc["args"])
            except ValidationError as e:
                raise AgentFinalResponseError(f"graceful stop schema fail: {e}") from e
    raise AgentFinalResponseError("graceful stop: no terminal call")

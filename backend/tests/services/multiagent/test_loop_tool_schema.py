"""native function-calling 인터페이스 기준 loop 동작 검증.

기존 _format_tool_schemas / _inject_tool_schemas (text injection) 단계는 제거되었으며,
tool 시그니처는 OpenAI tools 파라미터로 직접 전달된다. 본 테스트는:
  1. tool schema 구조 (parameters/properties/required/$defs)
  2. unknown tool name 호출 시 echo 단계에서 dropped 처리 + 가이드 메시지
  3. tool 실행 중 generic Exception 발생 시 corrective retry + agent_subtask_done 이벤트
  4. Literal / nested array (CaseLawCite) schema 노출
을 검증한다.
"""
from collections.abc import Awaitable, Callable
from typing import Any, cast

import pytest
from pydantic import BaseModel

from app.services.multiagent.loop import (
    Phase,
    _build_all_tool_schemas,
    _terminal_to_tool_schema,
    run_phase_loop,
)
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Result(BaseModel):
    value: str


class _FakePublisher:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, job_id: str, event: Any) -> None:
        self.events.append(event)


def _async_seq() -> Callable[[], Awaitable[int]]:
    n = {"v": 0}

    async def factory() -> int:
        n["v"] += 1
        return n["v"]

    return factory


def _mk_bc() -> MultiAgentBroadcaster:
    return MultiAgentBroadcaster(publisher=_FakePublisher(), job_id="j1", seq_factory=_async_seq())


def _tc(name: str, args: dict[str, Any], idx: int = 0) -> dict[str, Any]:
    return {
        "content": "",
        "tool_calls": [{"id": f"call_{idx}", "name": name, "args": args}],
    }


def test_build_all_tool_schemas_includes_function_signature() -> None:
    async def lookup_x(query: str, limit: int = 3) -> str:
        return ""

    schemas = _build_all_tool_schemas(
        {"lookup_x": lookup_x},
        "submit",
        _Result,
    )
    fn = schemas["lookup_x"]["function"]
    assert fn["name"] == "lookup_x"
    assert "query" in fn["parameters"]["properties"]
    assert "limit" in fn["parameters"]["properties"]
    assert fn["parameters"]["required"] == ["query"]

    term = schemas["submit"]["function"]
    assert term["name"] == "submit"
    assert "value" in term["parameters"]["properties"]


@pytest.mark.asyncio
async def test_unknown_tool_name_is_dropped_with_guide_message() -> None:
    """LLM 이 등록되지 않은 함수명을 호출하면 echo 단계에서 dropped → 가이드 메시지로 정정 유도."""
    calls = {"n": 0}

    async def llm(messages: Any, tools: Any, **kwargs: Any) -> dict[str, Any]:
        calls["n"] += 1
        if calls["n"] == 1:
            return _tc("made_up_tool", {"q": "x"}, idx=1)
        return _tc("submit", {"value": "ok"}, idx=2)

    async def real_tool(query: str) -> str:
        return "ok"

    phases = [Phase(id="p", label="p", tools=["real_tool", "submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="a", phases=phases, seed_messages=[],
        tool_registry={"real_tool": real_tool},
        terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert cast(_Result, res).value == "ok"
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_general_exception_in_tool_emits_subtask_done() -> None:
    """tool 이 generic Exception 던져도 agent_subtask_done 발행 + corrective retry."""
    pub_events: list[Any] = []

    class _Pub:
        async def publish(self, jid: str, e: Any) -> None:
            pub_events.append(e)

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j", seq_factory=_async_seq())

    async def failing_tool(query: str) -> str:
        raise RuntimeError("network down")

    calls = {"n": 0}

    async def llm(messages: Any, tools: Any, **kwargs: Any) -> dict[str, Any]:
        calls["n"] += 1
        if calls["n"] == 1:
            return _tc("failing_tool", {"query": "x"}, idx=1)
        return _tc("submit", {"value": "ok"}, idx=2)

    phases = [Phase(id="p", label="p", tools=["failing_tool", "submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="a", phases=phases, seed_messages=[],
        tool_registry={"failing_tool": failing_tool},
        terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=bc, cell_id="c1",
    )
    assert cast(_Result, res).value == "ok"
    types = [e.type for e in pub_events]
    assert "agent_subtask_started" in types
    assert "agent_subtask_done" in types


def test_terminal_schema_exposes_enum_for_literal() -> None:
    """JudgeOut 의 consensus / severity Literal 이 enum 값으로 노출."""
    from app.services.multiagent.schemas import JudgeOut

    schema = _terminal_to_tool_schema("submit_judge", JudgeOut)
    props = schema["function"]["parameters"]["properties"]
    consensus_enum = props["consensus"].get("enum") or []
    severity_enum = props["severity"].get("enum") or []
    assert set(consensus_enum) == {"agree", "partial", "conflict"}
    assert set(severity_enum) == {"red", "amber", "green"}


def test_terminal_schema_exposes_nested_array_shape() -> None:
    """AnalyzerBOut.cited_cases: list[CaseLawCite] 가 $defs 로 노출."""
    from app.services.multiagent.schemas import AnalyzerBOut

    schema = _terminal_to_tool_schema("submit_b", AnalyzerBOut)
    params = schema["function"]["parameters"]
    defs = params.get("$defs", {})
    case_def = defs.get("CaseLawCite", {})
    case_props = case_def.get("properties", {})
    assert "case_no" in case_props
    assert "relevance" in case_props

import pytest
from pydantic import BaseModel

from app.services.multiagent.loop import (
    Phase,
    _format_tool_schemas,
    _inject_tool_schemas,
    run_phase_loop,
)
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Result(BaseModel):
    value: str


class _FakePublisher:
    def __init__(self) -> None:
        self.events: list = []

    async def publish(self, job_id: str, event) -> None:
        self.events.append(event)


def _async_seq():
    n = {"v": 0}

    async def factory() -> int:
        n["v"] += 1
        return n["v"]

    return factory


def _mk_bc() -> MultiAgentBroadcaster:
    return MultiAgentBroadcaster(publisher=_FakePublisher(), job_id="j1", seq_factory=_async_seq())


def test_format_tool_schemas_includes_function_signature():
    async def lookup_x(query: str, limit: int = 3) -> str:
        return ""

    block = _format_tool_schemas(
        ["lookup_x", "submit"],
        {"lookup_x": lookup_x},
        "submit",
        _Result,
    )
    assert "lookup_x(query, limit=3)" in block
    # terminal: value 인자가 포함되어야 함
    assert "submit(value" in block


def test_format_tool_schemas_unregistered_tool():
    block = _format_tool_schemas(
        ["ghost_tool", "submit"],
        {},
        "submit",
        _Result,
    )
    assert "ghost_tool(...)  # (미등록)" in block


def test_inject_tool_schemas_appends_system_message():
    base = [{"role": "system", "content": "원본"}]
    out = _inject_tool_schemas(base, "## SCHEMA")
    assert len(out) == 2
    assert out[-1]["role"] == "system"
    assert "SCHEMA" in out[-1]["content"]
    # 원본 불변
    assert base[0]["content"] == "원본"


def test_inject_tool_schemas_does_not_mutate_input():
    base = [{"role": "user", "content": "질문"}]
    out = _inject_tool_schemas(base, "## SCHEMA")
    assert len(base) == 1
    assert len(out) == 2


@pytest.mark.asyncio
async def test_tool_type_error_triggers_corrective_retry():
    """LLM 이 인자명 틀린 tool 호출 -> TypeError catch -> 다음 turn 정정."""
    calls = {"n": 0}

    async def real_tool(query: str, limit: int = 3) -> str:
        return f"ok {query} {limit}"

    async def llm(messages, tools):
        calls["n"] += 1
        if calls["n"] == 1:
            # dimension_keys 는 real_tool 의 인자가 아님
            return {"type": "tool", "name": "real_tool", "args": {"dimension_keys": ["x"]}}
        if calls["n"] == 2:
            # 정정 후 정확한 인자
            return {"type": "tool", "name": "real_tool", "args": {"query": "임금"}}
        return {"type": "terminal", "name": "submit", "args": {"value": "done"}}

    phases = [Phase(id="p1", label="phase 1", tools=["real_tool", "submit"], max_turns=4)]
    res = await run_phase_loop(
        agent_id="a",
        phases=phases,
        seed_messages=[],
        tool_registry={"real_tool": real_tool},
        terminal_tool_name="submit",
        terminal_schema=_Result,
        llm_call=llm,
        broadcaster=_mk_bc(),
        cell_id="c1",
    )
    assert res.value == "done"
    assert calls["n"] == 3  # 1: 잘못된 호출(catch) / 2: 정정 호출 / 3: terminal


@pytest.mark.asyncio
async def test_unknown_tool_name_triggers_corrective_retry():
    async def real_tool(query: str) -> str:
        return "ok"

    calls = {"n": 0}

    async def llm(messages, tools):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"type": "tool", "name": "made_up_tool", "args": {"q": "x"}}
        return {"type": "terminal", "name": "submit", "args": {"value": "ok"}}

    phases = [Phase(id="p", label="p", tools=["real_tool", "submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="a",
        phases=phases,
        seed_messages=[],
        tool_registry={"real_tool": real_tool},
        terminal_tool_name="submit",
        terminal_schema=_Result,
        llm_call=llm,
        broadcaster=_mk_bc(),
        cell_id="c1",
    )
    assert res.value == "ok"
    assert calls["n"] == 2


def test_format_tool_schemas_exposes_enum_for_literal():
    """JudgeOut 의 consensus / severity Literal 이 enum 값 그대로 노출."""
    from app.services.multiagent.schemas import JudgeOut

    block = _format_tool_schemas(
        ["submit_judge"], {}, "submit_judge", JudgeOut,
    )
    assert "agree" in block and "partial" in block and "conflict" in block
    assert "red" in block and "amber" in block and "green" in block


def test_format_tool_schemas_exposes_nested_array_shape():
    """AnalyzerBOut 의 cited_cases: list[CaseLawCite] 가 [{case_no, relevance}] 로 표기."""
    from app.services.multiagent.schemas import AnalyzerBOut

    block = _format_tool_schemas(
        ["submit_b"], {}, "submit_b", AnalyzerBOut,
    )
    assert "case_no" in block
    assert "relevance" in block


@pytest.mark.asyncio
async def test_general_exception_in_tool_does_not_skip_subtask_done():
    """tool 이 generic Exception 던져도 agent_subtask_done 발행 + corrective retry."""
    pub_events = []

    class _Pub:
        async def publish(self, jid, e):
            pub_events.append(e)

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j", seq_factory=_async_seq())

    async def failing_tool(query: str) -> str:
        raise RuntimeError("network down")

    calls = {"n": 0}

    async def llm(messages, tools):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"type": "tool", "name": "failing_tool", "args": {"query": "x"}}
        return {"type": "terminal", "name": "submit", "args": {"value": "ok"}}

    phases = [Phase(id="p", label="p", tools=["failing_tool", "submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="a", phases=phases, seed_messages=[],
        tool_registry={"failing_tool": failing_tool}, terminal_tool_name="submit",
        terminal_schema=_Result, llm_call=llm, broadcaster=bc, cell_id="c1",
    )
    assert res.value == "ok"
    types = [e.type for e in pub_events]
    assert "agent_subtask_started" in types
    assert "agent_subtask_done" in types


@pytest.mark.asyncio
async def test_schema_block_appended_to_messages_each_turn():
    """llm_call 에 전달되는 messages 의 마지막이 항상 schema system 메시지인지 확인."""
    received_last: list[dict] = []

    async def real_tool(query: str) -> str:
        return "result"

    async def llm(messages, tools):
        received_last.append(messages[-1])
        if len(received_last) == 1:
            return {"type": "tool", "name": "real_tool", "args": {"query": "x"}}
        return {"type": "terminal", "name": "submit", "args": {"value": "v"}}

    phases = [Phase(id="p", label="p", tools=["real_tool", "submit"], max_turns=3)]
    await run_phase_loop(
        agent_id="a",
        phases=phases,
        seed_messages=[],
        tool_registry={"real_tool": real_tool},
        terminal_tool_name="submit",
        terminal_schema=_Result,
        llm_call=llm,
        broadcaster=_mk_bc(),
        cell_id="c1",
    )
    for last in received_last:
        assert last["role"] == "system"
        assert "호출 가능 tool 시그니처" in last["content"]

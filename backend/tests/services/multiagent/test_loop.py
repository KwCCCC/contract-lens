from typing import Any

import pytest
from pydantic import BaseModel

from app.services.multiagent.loop import Phase, run_phase_loop
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Result(BaseModel):
    value: str


class _FakePublisher:
    def __init__(self) -> None:
        self.events: list = []
    async def publish(self, job_id: str, event) -> None:
        self.events.append(event)


def _async_seq(start: int = 0):
    counter = {"n": start}

    async def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    return factory


def _mk_bc() -> MultiAgentBroadcaster:
    return MultiAgentBroadcaster(publisher=_FakePublisher(), job_id="j1", seq_factory=_async_seq())


def _tc(name: str, args: dict[str, Any], idx: int = 0) -> dict[str, Any]:
    return {
        "content": "",
        "tool_calls": [{"id": f"call_{idx}", "name": name, "args": args}],
    }


@pytest.mark.asyncio
async def test_terminal_tool_on_first_turn_returns_schema():
    async def llm(messages, tools, **kwargs):
        return _tc("submit", {"value": "ok"})
    phases = [Phase(id="conclude", label="결론", tools=["submit"], max_turns=1)]
    res = await run_phase_loop(
        agent_id="a", phases=phases, seed_messages=[],
        tool_registry={}, terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert isinstance(res, _Result) and res.value == "ok"


@pytest.mark.asyncio
async def test_search_tool_then_terminal():
    calls = {"n": 0}
    async def llm(messages, tools, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return _tc("search", {"q": "hi"}, idx=1)
        return _tc("submit", {"value": "done"}, idx=2)
    async def search(q: str) -> str:
        return f"result for {q}"
    phases = [Phase(id="lookup", label="검색", tools=["search", "submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="b", phases=phases, seed_messages=[],
        tool_registry={"search": search}, terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert res.value == "done" and calls["n"] == 2


@pytest.mark.asyncio
async def test_schema_validation_retry_then_succeed():
    calls = {"n": 0}
    async def llm(messages, tools, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return _tc("submit", {"wrong": 1}, idx=1)
        return _tc("submit", {"value": "ok"}, idx=2)
    phases = [Phase(id="conclude", label="결론", tools=["submit"], max_turns=3)]
    res = await run_phase_loop(
        agent_id="judge", phases=phases, seed_messages=[],
        tool_registry={}, terminal_tool_name="submit", terminal_schema=_Result,
        llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
    )
    assert res.value == "ok" and calls["n"] == 2


@pytest.mark.asyncio
async def test_max_iter_exhausted_raises():
    from app.services.multiagent.loop import AgentFinalResponseError
    async def llm(messages, tools, **kwargs):
        return _tc("search", {})
    async def search() -> str:
        return "hi"
    phases = [Phase(id="lookup", label="검색", tools=["search"], max_turns=2)]
    with pytest.raises(AgentFinalResponseError):
        await run_phase_loop(
            agent_id="a", phases=phases, seed_messages=[],
            tool_registry={"search": search}, terminal_tool_name="submit", terminal_schema=_Result,
            llm_call=llm, broadcaster=_mk_bc(), cell_id="c1",
        )

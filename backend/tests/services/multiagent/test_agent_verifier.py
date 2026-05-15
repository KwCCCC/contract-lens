from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from app.services.multiagent.agent_verifier import rewrite_judge, run_agent_verifier
from app.services.multiagent.schemas import Highlight, JudgeOut, VerifierOut
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Pub:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, jid: str, e: Any) -> None:
        self.events.append(e)


def _async_seq(start: int = 0) -> Callable[[], Awaitable[int]]:
    counter = {"n": start}

    async def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    return factory


@pytest.mark.asyncio
async def test_verifier_pass_clean_judge_output() -> None:
    from tests.services.multiagent.conftest import scripted_llm

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    llm = scripted_llm([
        ("check_legal_terms", {"text": "표준과 차이"}),
        ("validate_case_id", {"case_no": "2024나1"}),
        ("validate_quote_in_context", {"quote": "1주 12시간 한도"}),
        ("submit_verifier_verdict", {"verdict": "pass", "flags": []}),
    ])

    judge = JudgeOut(consensus="agree", severity="amber", summary="표준과 차이", recommendation="명시 권장")
    out = await run_agent_verifier(
        cell={"id": "c1"}, judge_out=judge, a_out=None, b_out=None,
        standards_top3=["사용자는 ... 1주 12시간 한도 ..."],
        case_no_set={"2024나1"},
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert out.verdict == "pass"


@pytest.mark.asyncio
async def test_verifier_rejects_legal_terms_and_rewrite_path() -> None:
    from tests.services.multiagent.conftest import scripted_llm

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    llm = scripted_llm([
        ("check_legal_terms", {"text": "위법"}),
        ("submit_verifier_verdict", {"verdict": "rewrite", "flags": ["legal_term"]}),
    ])

    judge = JudgeOut(consensus="agree", severity="red", summary="이 조항은 위법입니다", recommendation="삭제")
    out = await run_agent_verifier(
        cell={"id": "c1"}, judge_out=judge, a_out=None, b_out=None,
        standards_top3=["..."], case_no_set=set(),
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert out.verdict == "rewrite"
    assert "legal_term" in out.flags


@pytest.mark.asyncio
async def test_rewrite_judge_includes_schema_in_prompt() -> None:
    """rewrite_judge 의 llm_call 메시지에 JudgeOut schema 가 포함."""
    captured: dict[str, Any] = {}

    async def llm(messages: Any, tools: Any, **kwargs: Any) -> dict[str, Any]:
        captured["messages"] = messages
        captured["tools"] = tools
        return {
            "content": "",
            "tool_calls": [{"id": "call_0", "name": "submit_judge", "args": {
                "consensus": "agree", "severity": "amber", "summary": "수정", "recommendation": "권장",
            }}],
        }

    judge = JudgeOut(consensus="agree", severity="amber", summary="원본", recommendation="원본")
    ver = VerifierOut(verdict="rewrite", flags=["legal_term"], rewritten=None)

    out = await rewrite_judge(judge_out=judge, ver_out=ver, llm_call=llm)
    assert out.summary == "수정"
    prompt = captured["messages"][0]["content"]
    assert "submit_judge" in prompt
    tool_names = [t["function"]["name"] for t in captured["tools"]]
    assert "submit_judge" in tool_names
    schema_props = captured["tools"][0]["function"]["parameters"]["properties"]
    assert "consensus" in schema_props
    assert "severity" in schema_props


@pytest.mark.asyncio
async def test_rewrite_judge_preserves_highlights() -> None:
    """rewrite 는 summary/recommendation 톤만 정정 — 본문에 grounded 된 highlights 는 보존."""

    async def llm(messages: Any, tools: Any, **kwargs: Any) -> dict[str, Any]:
        return {
            "content": "",
            "tool_calls": [{"id": "call_0", "name": "submit_judge", "args": {
                "consensus": "agree", "severity": "red",
                "summary": "표준과 차이가 있는 위약금 조항", "recommendation": "변호사 상담",
            }}],
        }

    judge = JudgeOut(
        consensus="agree", severity="red",
        summary="위법한 위약금 조항", recommendation="변호사 상담",
        highlights=[Highlight(text_span="위약금 300만원", severity="red", reason="표준 위반")],
    )
    ver = VerifierOut(verdict="rewrite", flags=["legal_term"], rewritten=None)
    cell = {"id": "c1", "clause_text": "계약 위반 시 위약금 300만원을 지급한다."}

    out = await rewrite_judge(judge_out=judge, ver_out=ver, llm_call=llm, cell=cell)
    assert out.summary == "표준과 차이가 있는 위약금 조항"
    assert len(out.highlights) == 1
    assert out.highlights[0].text_span == "위약금 300만원"


@pytest.mark.asyncio
async def test_rewrite_judge_drops_ungrounded_highlights() -> None:
    """cell.clause_text 에 없는 highlight (환각) 는 rewrite 시 제거된다."""

    async def llm(messages: Any, tools: Any, **kwargs: Any) -> dict[str, Any]:
        return {
            "content": "",
            "tool_calls": [{"id": "call_0", "name": "submit_judge", "args": {
                "consensus": "agree", "severity": "amber",
                "summary": "표준과 차이", "recommendation": "검토 권장",
            }}],
        }

    judge = JudgeOut(
        consensus="agree", severity="amber",
        summary="원본", recommendation="원본",
        highlights=[
            Highlight(text_span="위약금 300만원", severity="red", reason="§20"),
            Highlight(text_span="존재하지 않는 환각 구절", severity="red", reason="환각"),
        ],
    )
    ver = VerifierOut(verdict="rewrite", flags=["ungrounded_highlight"], rewritten=None)
    cell = {"id": "c1", "clause_text": "계약 위반 시 위약금 300만원을 지급한다."}

    out = await rewrite_judge(judge_out=judge, ver_out=ver, llm_call=llm, cell=cell)
    assert [h.text_span for h in out.highlights] == ["위약금 300만원"]

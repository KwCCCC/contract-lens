import pytest
from app.services.multiagent.agent_verifier import run_agent_verifier, rewrite_judge
from app.services.multiagent.schemas import JudgeOut, VerifierOut
from app.services.multiagent.sse import MultiAgentBroadcaster


class _Pub:
    def __init__(self): self.events = []
    async def publish(self, jid, e): self.events.append(e)


def _async_seq(start: int = 0):
    counter = {"n": start}

    async def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    return factory


@pytest.mark.asyncio
async def test_verifier_pass_clean_judge_output():
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    responses = iter([
        {"type": "tool", "name": "check_legal_terms", "args": {"text": "표준과 차이"}},
        {"type": "tool", "name": "validate_case_id", "args": {"case_no": "2024나1"}},
        {"type": "tool", "name": "validate_quote_in_context", "args": {"quote": "1주 12시간 한도"}},
        {"type": "terminal", "name": "submit_verifier_verdict",
         "args": {"verdict": "pass", "flags": []}},
    ])
    async def llm(messages, tools): return next(responses)

    judge = JudgeOut(consensus="agree", severity="amber", summary="표준과 차이", recommendation="명시 권장")
    out = await run_agent_verifier(
        cell={"id": "c1"}, judge_out=judge, a_out=None, b_out=None,
        standards_top3=["사용자는 ... 1주 12시간 한도 ..."],
        case_no_set={"2024나1"},
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert out.verdict == "pass"


@pytest.mark.asyncio
async def test_verifier_rejects_legal_terms_and_rewrite_path():
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    responses = iter([
        {"type": "tool", "name": "check_legal_terms", "args": {"text": "위법"}},
        {"type": "terminal", "name": "submit_verifier_verdict",
         "args": {"verdict": "rewrite", "flags": ["legal_term"]}},
    ])
    async def llm(messages, tools): return next(responses)

    judge = JudgeOut(consensus="agree", severity="red", summary="이 조항은 위법입니다", recommendation="삭제")
    out = await run_agent_verifier(
        cell={"id": "c1"}, judge_out=judge, a_out=None, b_out=None,
        standards_top3=["..."], case_no_set=set(),
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert out.verdict == "rewrite"
    assert "legal_term" in out.flags


@pytest.mark.asyncio
async def test_rewrite_judge_includes_schema_in_prompt():
    """rewrite_judge 의 llm_call 메시지에 JudgeOut schema 가 포함."""
    captured = {}

    async def llm(messages, tools):
        captured["messages"] = messages
        captured["tools"] = tools
        return {"type": "terminal", "name": "submit_judge", "args": {
            "consensus": "agree", "severity": "amber", "summary": "수정", "recommendation": "권장",
        }}

    judge = JudgeOut(consensus="agree", severity="amber", summary="원본", recommendation="원본")
    ver = VerifierOut(verdict="rewrite", flags=["legal_term"], rewritten=None)

    out = await rewrite_judge(judge_out=judge, ver_out=ver, llm_call=llm)
    assert out.summary == "수정"
    prompt = captured["messages"][0]["content"]
    assert "submit_judge" in prompt
    assert "agree" in prompt or "consensus" in prompt

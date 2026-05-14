from app.sse.events import AgentRewriteEvent, AgentVerdictEvent


def test_agent_verdict_event_shape() -> None:
    ev = AgentVerdictEvent(seq=3, cell_id="c1", verdict="rewrite", flags=["단정 표현"])
    assert ev.type == "agent_verdict"
    assert ev.verdict == "rewrite"
    assert ev.flags == ["단정 표현"]


def test_agent_rewrite_event_shape() -> None:
    ev = AgentRewriteEvent(seq=4, cell_id="c1", attempt=1)
    assert ev.type == "agent_rewrite"
    assert ev.attempt == 1

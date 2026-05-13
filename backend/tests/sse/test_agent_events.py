from datetime import datetime

from app.sse.events import (
    AgentDoneEvent,
    AgentMessageEvent,
    AgentStartedEvent,
    AgentSubtaskDoneEvent,
    AgentSubtaskProgressEvent,
    AgentSubtaskStartedEvent,
)


def test_agent_started_event_minimal():
    e = AgentStartedEvent(seq=1, cell_id="cell_3", agent_id="a", started_at=datetime.now())
    assert e.type == "agent_started"
    assert e.agent_id == "a"


def test_agent_subtask_started_with_total():
    e = AgentSubtaskStartedEvent(
        seq=2,
        cell_id="cell_3",
        agent_id="verifier",
        subtask_id="validate_cases",
        label="판례 인용 fixture 매칭",
        total=3,
    )
    assert e.total == 3


def test_agent_subtask_progress_event():
    e = AgentSubtaskProgressEvent(
        seq=3,
        cell_id="cell_3",
        agent_id="verifier",
        subtask_id="validate_cases",
        current=2,
        total=3,
    )
    assert (e.current, e.total) == (2, 3)


def test_agent_message_event_body_dict():
    e = AgentMessageEvent(
        seq=4,
        cell_id="cell_3",
        agent_id="judge",
        body={"consensus": "agree", "severity": "amber"},
        ts=datetime.now(),
    )
    assert e.body["severity"] == "amber"


def test_agent_done_event_status():
    e = AgentDoneEvent(
        seq=5,
        cell_id="cell_3",
        agent_id="a",
        duration_ms=1234,
        status="ok",
    )
    assert e.status == "ok"

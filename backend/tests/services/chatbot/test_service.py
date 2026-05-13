from __future__ import annotations

import pytest

from app.upstage.chat import ChatResponse


@pytest.mark.anyio
async def test_chatbot_reply_masks_pii_before_solar(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}

    async def fake_chat(messages: list, **kw: object) -> ChatResponse:
        captured["messages"] = messages
        return ChatResponse(content="일반적으로 ...", usage={"prompt_tokens": 100, "completion_tokens": 50})

    monkeypatch.setattr("app.services.chatbot.service.solar_chat", fake_chat)
    monkeypatch.setattr("app.services.chatbot.service.insert_cost_event", _noop_cost)

    from app.services.chatbot.service import chatbot_reply

    result = await chatbot_reply(
        user_message="제 계좌 110-123-4567 으로 받기로 했습니다",
        package_id="pkg_xxx",
    )

    user_msg = next(m for m in captured["messages"] if m["role"] == "user")
    assert "110-123-4567" not in user_msg["content"]
    assert "일반적으로" in result["content"]
    assert result["usage"]["prompt_tokens"] == 100


@pytest.mark.anyio
async def test_chatbot_reply_logs_cost_event_with_package_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_events: list[dict] = []

    async def fake_chat(messages: list, **kw: object) -> ChatResponse:
        return ChatResponse(content="일반적으로 ...", usage={"prompt_tokens": 100, "completion_tokens": 50})

    async def capturing_insert(event: dict) -> None:
        captured_events.append(event)

    monkeypatch.setattr("app.services.chatbot.service.solar_chat", fake_chat)
    monkeypatch.setattr("app.services.chatbot.service.insert_cost_event", capturing_insert)

    from app.services.chatbot.service import chatbot_reply

    await chatbot_reply(user_message="근로기준법 §36 이 뭔가요?", package_id="pkg_a")

    assert len(captured_events) == 1
    ev = captured_events[0]
    assert ev["stage"] == "chatbot"
    assert ev["package_id"] == "pkg_a"


async def _noop_cost(event: dict) -> None:
    pass

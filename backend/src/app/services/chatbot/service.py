from __future__ import annotations

import time
from typing import Any

from app.pii.masker import pre_mask_for_external
from app.upstage.chat import chat as solar_chat
from app.upstage.pricing import _price, insert_cost_event

from .guardrails import SYSTEM_PROMPT


async def chatbot_reply(*, user_message: str, package_id: str) -> dict[str, Any]:
    masked, _ = pre_mask_for_external(user_message)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": masked},
    ]
    started = time.perf_counter()
    response = await solar_chat(messages=messages, model="solar-pro2", max_tokens=1024)
    latency_ms = int((time.perf_counter() - started) * 1000)

    usage = dict(response.usage)
    cost_usd = float(_price("chat", usage))

    event: dict[str, Any] = {
        "stage": "chatbot",
        "mode": "live",
        "api": "chat",
        "model": "solar-pro2",
        "input_tokens": int(usage.get("prompt_tokens", 0)),
        "output_tokens": int(usage.get("completion_tokens", 0)),
        "cost_usd": cost_usd,
        "latency_ms": latency_ms,
        "package_id": package_id,
    }
    await insert_cost_event(event)
    return {"content": response.content, "usage": usage}

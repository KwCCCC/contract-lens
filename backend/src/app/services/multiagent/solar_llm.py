from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from typing import Any

from app.upstage.chat import chat, json_mode_response_format

logger = logging.getLogger(__name__)

_TOOL_CALL_SYSTEM_SUFFIX = (
    "\n\n## 응답 형식\n"
    "당신은 매 turn 에서 다음 형식의 JSON 객체 하나만 출력합니다:\n"
    '{"type": "tool" | "terminal", "name": <tool_name>, "args": {<key>: <value>}}\n'
    "- type='tool' : 정보 수집 tool 호출 (해당 turn 의 사용 가능 tool 목록에서 선택)\n"
    "- type='terminal' : 결론 제출 (terminal tool name 호출)\n"
    "- args 는 tool 의 입력 인자 (없으면 {})\n"
    "JSON 외 다른 텍스트 출력 금지. chain-of-thought 노출 금지.\n"
)


def make_solar_chat_caller(timeout_sec: float) -> Callable:
    """messages, tools -> {"type": "tool|terminal", "name": str, "args": dict}"""

    async def llm_call(messages: list[dict[str, Any]], tools: list[str]) -> dict[str, Any]:
        tool_hint = "\n사용 가능 tool: " + ", ".join(tools)
        augmented = list(messages)
        if augmented and augmented[0].get("role") == "system":
            augmented[0] = {
                **augmented[0],
                "content": augmented[0]["content"] + _TOOL_CALL_SYSTEM_SUFFIX + tool_hint,
            }
        else:
            augmented.insert(0, {"role": "system", "content": _TOOL_CALL_SYSTEM_SUFFIX + tool_hint})

        try:
            response = await asyncio.wait_for(
                chat(
                    messages=augmented,
                    model="solar-pro3",
                    response_format=json_mode_response_format(),
                    max_tokens=4096,
                    stage="comparing",
                ),
                timeout=timeout_sec,
            )
        except asyncio.TimeoutError:
            logger.warning("solar_chat_caller timeout %.1fs", timeout_sec)
            return {"type": "system", "name": "timeout", "args": {}}

        try:
            parsed = json.loads(response.content)
        except json.JSONDecodeError:
            logger.warning("solar response not valid JSON: %s", response.content[:120])
            return {"type": "system", "name": "bad_json", "args": {}}

        if not isinstance(parsed, dict) or "type" not in parsed:
            return {"type": "system", "name": "bad_shape", "args": {}}

        return parsed

    return llm_call

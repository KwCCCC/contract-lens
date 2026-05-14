from __future__ import annotations

from collections.abc import Callable
from typing import Any


def make_tool_response(name: str, args: dict[str, Any], idx: int = 0) -> dict[str, Any]:
    return {
        "content": "",
        "tool_calls": [{"id": f"call_{idx}", "name": name, "args": args}],
    }


def scripted_llm(steps: list[tuple[str, dict[str, Any]]]) -> Callable[..., Any]:
    """list of (tool_name, args) → async llm_call returning native function-calling responses."""

    counter = {"n": 0}

    async def llm(messages: Any, tools: Any, **kwargs: Any) -> dict[str, Any]:
        i = counter["n"]
        counter["n"] += 1
        if i >= len(steps):
            raise StopIteration(f"scripted_llm exhausted at call {i}")
        name, args = steps[i]
        return make_tool_response(name, args, idx=i)

    return llm

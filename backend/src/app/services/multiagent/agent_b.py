from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from app.services.multiagent.loop import run_phase_loop
from app.services.multiagent.phases import ANALYZER_B_PHASES
from app.services.multiagent.schemas import AnalyzerBOut
from app.services.multiagent.sse import MultiAgentBroadcaster


SYSTEM_PROMPT_B = (
    "당신은 한국 근로계약서 조항을 *실무 통계 + 판례* 시각에서 분석하는 도우미입니다.\n"
    "- 위법 / 무효 / 처벌 / 불법 단어 사용 금지.\n"
    "- 통계 수치 (sample_size, sample_match_pct) 는 prompt 또는 tool 결과 그대로 인용.\n"
    "- cited_cases 의 case_no 는 fixture 에 있는 값만 사용. 추측 금지.\n"
)


async def run_agent_b(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: Callable,
    chroma=None,
) -> AnalyzerBOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="b")
    started = time.monotonic()
    try:
        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_B},
            {"role": "user", "content": _format_cell_prompt(cell, context)},
        ]
        tool_registry = _build_tool_registry(context, chroma)
        result = await run_phase_loop(
            agent_id="b",
            phases=ANALYZER_B_PHASES,
            seed_messages=seed_messages,
            tool_registry=tool_registry,
            terminal_tool_name="submit_analyzer_b",
            terminal_schema=AnalyzerBOut,
            llm_call=llm_call,
            broadcaster=broadcaster,
            cell_id=cell_id,
        )
        assert isinstance(result, AnalyzerBOut)
        await broadcaster.agent_message(cell_id=cell_id, agent_id="b", body=result.model_dump())
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="b",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="ok",
        )
        return result
    except Exception:
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="b",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="failed",
        )
        raise


def _format_cell_prompt(cell: dict[str, Any], context: dict[str, Any]) -> str:
    import json
    return json.dumps({
        "cell": {"clause_text": cell["clause_text"], "dimension_keys": cell["dimension_keys"]},
        "stats_seed": [s.get("document_text", "") for s in context.get("stats", [])],
        "precedents_seed": [p.get("document_text", "") for p in context.get("precedents", [])],
    }, ensure_ascii=False)


def _build_tool_registry(context: dict[str, Any], chroma: Any) -> dict[str, Callable]:
    async def lookup_statistics(query: str, limit: int = 3) -> str:
        if chroma is None:
            return "\n".join(s.get("document_text", "") for s in context.get("stats", []))
        return ""

    async def lookup_case_law(query: str, limit: int = 3) -> str:
        if chroma is None:
            return "\n".join(p.get("document_text", "") for p in context.get("precedents", []))
        return ""

    async def lookup_case_by_id(case_no: str) -> str:
        if chroma is None:
            for p in context.get("precedents", []):
                if case_no in p.get("document_text", "") or case_no in str(p.get("metadata", {})):
                    return p.get("document_text", "")
            return ""
        return ""

    return {
        "lookup_statistics": lookup_statistics,
        "lookup_case_law": lookup_case_law,
        "lookup_case_by_id": lookup_case_by_id,
    }

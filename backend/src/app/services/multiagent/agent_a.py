from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.multiagent.loop import LlmCall, run_phase_loop
from app.services.multiagent.phases import ANALYZER_A_PHASES
from app.services.multiagent.schemas import AnalyzerAOut
from app.services.multiagent.sse import MultiAgentBroadcaster

SYSTEM_PROMPT_A = (
    "당신은 한국 근로계약서 조항을 *표준계약서* 와 비교하는 법무 분석 도우미입니다.\n"
    "- 위법 / 무효 / 처벌 / 불법 단어 사용 금지. '표준과 차이', '위반 의심' 만 사용.\n"
    "- standard_quote 는 본문 그대로 1~2 문장 발췌. paraphrase 금지.\n"
    "- 비교 사실만 제공. 법적 판정 금지.\n"
    "- 각 phase 에서 사용 가능한 tool 을 적극 호출. 충분히 정보 모은 후 submit_analyzer_a 호출.\n"
    "- diff, rationale 은 각 150자 이내로 간결하게.\n"
)


async def run_agent_a(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: LlmCall,
    chroma: Any = None,
) -> AnalyzerAOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="a")
    started = time.monotonic()
    try:
        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_A},
            {"role": "user", "content": _format_cell_prompt(cell, context)},
        ]
        tool_registry = _build_tool_registry(context, chroma)
        result = await run_phase_loop(
            agent_id="a",
            phases=ANALYZER_A_PHASES,
            seed_messages=seed_messages,
            tool_registry=tool_registry,
            terminal_tool_name="submit_analyzer_a",
            terminal_schema=AnalyzerAOut,
            llm_call=llm_call,
            broadcaster=broadcaster,
            cell_id=cell_id,
        )
        assert isinstance(result, AnalyzerAOut)
        await broadcaster.agent_message(cell_id=cell_id, agent_id="a", body=result.model_dump())
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="a",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="ok",
        )
        return result
    except Exception:
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="a",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="failed",
        )
        raise


def _format_cell_prompt(cell: dict[str, Any], context: dict[str, Any]) -> str:
    import json
    return json.dumps({
        "cell": {"clause_text": cell["clause_text"], "dimension_keys": cell["dimension_keys"]},
        "standards_seed": [s.get("document_text", "") for s in context.get("standards", [])],
    }, ensure_ascii=False)


def _build_tool_registry(
    context: dict[str, Any], chroma: Any
) -> dict[str, Callable[..., Awaitable[Any]]]:
    from app.services.multiagent.collection_query import get_by_id, query_collection

    async def lookup_standard_clause(query: str, limit: int = 3) -> str:
        seed = [s.get("document_text", "") for s in context.get("standards", [])]
        if chroma is None or chroma.standards is None:
            return "\n---\n".join(seed)
        hits = await query_collection(chroma.standards, query, top_k=max(1, min(limit, 5)))
        if not hits:
            return "\n---\n".join(seed)
        lines = [f"[{h['metadata'].get('id','?')}] {h['document_text']}" for h in hits]
        return "\n---\n".join(lines)

    async def lookup_standard_section(section_id: str) -> str:
        seed = "\n---\n".join(s.get("document_text", "") for s in context.get("standards", []))
        if chroma is None or chroma.standards is None:
            return seed
        rec = await get_by_id(chroma.standards, section_id)
        if rec is None:
            return seed
        return str(rec["document_text"])

    return {
        "lookup_standard_clause": lookup_standard_clause,
        "lookup_standard_section": lookup_standard_section,
    }

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.multiagent.law_index import LawIndex
from app.services.multiagent.loop import LlmCall, run_phase_loop
from app.services.multiagent.phases import JUDGE_PHASES
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, JudgeOut
from app.services.multiagent.sse import MultiAgentBroadcaster

SYSTEM_PROMPT_JUDGE = (
    "당신은 한국 노동법 전문가이자 노동 실무 컨설턴트입니다.\n"
    "- 법률 전문가 시각: Analyzer A 가 추출한 표준계약서 차이를 검토합니다\n"
    "- 실무 컨설턴트 시각: Analyzer B 의 통계·판례 수치를 현실적 빈도로 해석합니다\n"
    "- 필요 시 lookup_law_article tool 로 법률 조문을 직접 확인합니다\n"
    "- 둘을 종합하여 사용자가 행동 가능한 권장을 제시합니다\n"
    "- 변호사법 §109 회피: '위법', '무효' 단어 사용 금지. '표준과 차이', '위반 의심' 만 사용\n"
    "- consensus 충돌 시 보수 우선 (severity 한 단 위)\n"
    "- highlights: cell.clause_text 에서 위험 근거가 되는 핵심 구절을 그대로 발췌해 짚어줍니다\n"
)


async def run_agent_judge(
    *,
    cell: dict[str, Any],
    a_out: AnalyzerAOut,
    b_out: AnalyzerBOut,
    law_index: LawIndex | None,
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: LlmCall,
) -> JudgeOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="judge")
    started = time.monotonic()
    try:
        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_JUDGE},
            {"role": "user", "content": _format_judge_prompt(cell, a_out, b_out)},
        ]
        tool_registry = _build_tool_registry(law_index, cell)
        result = await run_phase_loop(
            agent_id="judge",
            phases=JUDGE_PHASES,
            seed_messages=seed_messages,
            tool_registry=tool_registry,
            terminal_tool_name="submit_judge",
            terminal_schema=JudgeOut,
            llm_call=llm_call,
            broadcaster=broadcaster,
            cell_id=cell_id,
        )
        assert isinstance(result, JudgeOut)
        await broadcaster.agent_message(cell_id=cell_id, agent_id="judge", body=result.model_dump())
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="judge",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="ok",
        )
        return result
    except Exception:
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="judge",
            duration_ms=int((time.monotonic() - started) * 1000),
            status="failed",
        )
        raise


def _format_judge_prompt(cell: dict[str, Any], a_out: AnalyzerAOut, b_out: AnalyzerBOut) -> str:
    import json
    return json.dumps({
        "cell": {"clause_text": cell["clause_text"], "dimension_keys": cell["dimension_keys"]},
        "analyzer_a": a_out.model_dump(),
        "analyzer_b": b_out.model_dump(),
    }, ensure_ascii=False)


def _build_tool_registry(
    law_index: LawIndex | None, cell: dict[str, Any]
) -> dict[str, Callable[..., Awaitable[Any]]]:
    async def lookup_law_article(article_id: str) -> str:
        if law_index is None:
            return ""
        art = law_index.lookup(article_id)
        if art is None:
            return ""
        return f"{art.law_name} {art.article_number} ({art.label}): {art.body}"

    async def search_law_article(query: str, dimension_key: str | None = None) -> str:
        if law_index is None:
            return ""
        ids = law_index.search(query, dimension_key=dimension_key)
        return ",".join(ids)

    return {
        "lookup_law_article": lookup_law_article,
        "search_law_article": search_law_article,
    }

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
    "- severity 기준 — green: 표준·법과 실질적으로 부합 (정상 계약서 조항의 대다수가 여기).\n"
    "  amber: 근로자에게 불리할 수 있는 실제 차이. red: 명백한 법 위반 의심.\n"
    "- Analyzer 의 '차이' 지적을 그대로 믿지 말고 검증하십시오. 다음은 차이가 아니므로\n"
    "  green 으로 봅니다: 법정 사항(상한·한도·산정 기준)을 계약서가 재기술 안 한 것,\n"
    "  용어·표현 차이, 계좌입금 등 적법 관행, 본문에 실제로 있는데 '누락' 이라 한 지적.\n"
    "- severity 는 summary 와 반드시 일치해야 합니다 (자기모순 금지):\n"
    "  · summary 에 '차이 없음'/'부합'/'일치'/'위반 의심 없음'/'green 수준' 이라 쓰면\n"
    "    severity 는 green. 사소한 단서를 이유로 amber 로 올리지 마십시오.\n"
    "  · summary 가 명백한 법 위반(강행규정 위반, 법정 상한·한도 초과, 예고 없는 즉시\n"
    "    해고, 최저임금 미달, 위약금 예정 등)을 기술하면 severity 는 red. 심각한 위반을\n"
    "    amber 로 낮추지 마십시오.\n"
    "- 통계 표본이 작거나 없다는 사실 자체는 위험이 아닙니다 — severity 를 올리지 마십시오.\n"
    "- consensus 충돌 시 보수 우선 (severity 한 단 위)\n"
    "- highlights: amber/red 조항에서만 위험 근거 구절을 cell.clause_text 그대로 발췌해\n"
    "  짚습니다. green 이면 highlights 는 빈 배열.\n"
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

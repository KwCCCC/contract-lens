from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.multiagent.loop import LlmCall, run_phase_loop
from app.services.multiagent.phases import ANALYZER_B_PHASES
from app.services.multiagent.schemas import AnalyzerBOut
from app.services.multiagent.sse import MultiAgentBroadcaster

SYSTEM_PROMPT_B = (
    "당신은 한국 근로계약서 조항을 *실무 통계 + 판례* 시각에서 분석하는 도우미입니다.\n"
    "- 위법 / 무효 / 처벌 / 불법 단어 사용 금지.\n"
    "- 통계 수치 (sample_size, sample_match_pct) 는 prompt 또는 tool 결과 그대로 인용.\n"
    "- placeholder (예: X%, N건, ?% 등) 절대 금지. 인용할 수치가 없으면 sample_match_pct=0 + diff_text='통계 자료 부족' 으로 반환.\n"
    "- dim_guides 의 narrative_type 에 따라 서술 각도를 분기:\n"
    "  * distribution → 사용자 계약 수치 vs 시장 분포 (예: '시장 중앙값 60일 대비 30일 길음')\n"
    "  * prevalence  → 조항의 보편/예외 (예: '전체 근로자의 11.8% 만 이 조항을 채택')\n"
    "  * risk        → 조항이 만든 위험 (예: '위약금 약정의 78.5% 가 법원에서 효력 인정 받지 못함')\n"
    "- cited_cases 의 case_no 는 fixture 에 있는 값만 사용. 추측 금지.\n"
    "- rationale 은 150자 이내로 간결하게.\n"
    "- cited_cases 는 최대 3건.\n"
)


async def run_agent_b(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: LlmCall,
    chroma: Any = None,
) -> AnalyzerBOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="b")
    started = time.monotonic()
    try:
        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_B},
            {"role": "user", "content": _format_cell_prompt(cell, context)},
        ]
        tool_context = {**context, "dimension_keys_focus": cell.get("dimension_keys", [])}
        tool_registry = _build_tool_registry(tool_context, chroma)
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

    from app.domain.dim_stat_guide import get_guide

    dim_guides: dict[str, dict[str, Any]] = {}
    for dim in cell.get("dimension_keys", []):
        g = get_guide(dim)
        if g is not None:
            dim_guides[dim] = dict(g)

    return json.dumps({
        "cell": {"clause_text": cell["clause_text"], "dimension_keys": cell["dimension_keys"]},
        "dim_guides": dim_guides,
        "stats_seed": [s.get("document_text", "") for s in context.get("stats", [])],
        "precedents_seed": [p.get("document_text", "") for p in context.get("precedents", [])],
    }, ensure_ascii=False)


def _build_tool_registry(
    context: dict[str, Any], chroma: Any
) -> dict[str, Callable[..., Awaitable[Any]]]:
    from app.services.multiagent.collection_query import query_collection

    async def lookup_statistics(query: str, limit: int = 3) -> str:
        from app.domain.dim_stat_guide import get_guide

        seed_docs = [s.get("document_text", "") for s in context.get("stats", [])]
        if chroma is None or chroma.stats is None:
            body = "\n---\n".join(seed_docs)
        else:
            hits = await query_collection(chroma.stats, query, top_k=max(1, min(limit, 5)))
            if not hits:
                body = "\n---\n".join(seed_docs)
            else:
                body = "\n---\n".join(h["document_text"] for h in hits)

        focus_dims = context.get("dimension_keys_focus") or []
        guide_lines: list[str] = []
        for dim in focus_dims:
            g = get_guide(dim)
            if g is not None:
                guide_lines.append(
                    f"[dim={dim}] narrative_type={g['narrative_type']} "
                    f"primary={g['label']}({g['primary_key']}) 단위={g['unit']}"
                )
        if guide_lines:
            return "[GUIDE]\n" + "\n".join(guide_lines) + "\n[DATA]\n" + body
        return body

    async def lookup_case_law(query: str, limit: int = 3) -> str:
        seed = [p.get("document_text", "") for p in context.get("precedents", [])]
        if chroma is None or chroma.precedents is None:
            return "\n---\n".join(seed)
        hits = await query_collection(chroma.precedents, query, top_k=max(1, min(limit, 5)))
        if not hits:
            return "\n---\n".join(seed)
        lines = []
        for h in hits:
            cn = h["metadata"].get("case_no") or _extract_case_no(h["document_text"])
            lines.append(f"[case_no={cn}] {h['document_text']}")
        return "\n---\n".join(lines)

    async def lookup_case_by_id(case_no: str) -> str:
        for p in context.get("precedents", []):
            text: str = p.get("document_text", "")
            meta = p.get("metadata", {})
            if case_no in text or meta.get("case_no") == case_no:
                return text
        if chroma is not None and chroma.precedents is not None:
            hits = await query_collection(chroma.precedents, case_no, top_k=5)
            for h in hits:
                hit_text: str = h["document_text"]
                meta = h["metadata"]
                if case_no in hit_text or meta.get("case_no") == case_no:
                    return hit_text
        return ""

    return {
        "lookup_statistics": lookup_statistics,
        "lookup_case_law": lookup_case_law,
        "lookup_case_by_id": lookup_case_by_id,
    }


_CASE_NO_RE = None


def _extract_case_no(text: str) -> str | None:
    import re
    global _CASE_NO_RE
    if _CASE_NO_RE is None:
        _CASE_NO_RE = re.compile(r"\d{4}[가-힣]+\d+")
    m = _CASE_NO_RE.search(text)
    return m.group(0) if m else None

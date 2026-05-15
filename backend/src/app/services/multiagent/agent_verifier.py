from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.multiagent.loop import LlmCall, run_phase_loop
from app.services.multiagent.phases import VERIFIER_PHASES
from app.services.multiagent.schemas import JudgeOut, VerifierOut
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.multiagent.tools import (
    check_legal_terms,
    validate_case_id,
    validate_quote_in_context,
)

SYSTEM_PROMPT_VERIFIER = (
    "당신은 법적 해석이 사용자에게 직접 전달되는 것을 막는 검증 도우미입니다.\n"
    "다음 6 phase 를 순서대로 진행하세요:\n"
    "1. 금지 단어 사전 로드 (check_legal_terms)\n"
    "2. 비교 사실 외 단정 표현 스캔 (도구 없이 본인 추론)\n"
    "3. 판례 인용 fixture 매칭 (validate_case_id, cited_cases 마다 호출)\n"
    "4. 표준 인용 fixture 매칭 (validate_quote_in_context)\n"
    "5. highlight 본문 grounding·관련성 검증 (validate_highlight_grounding, highlight 마다 호출)\n"
    "6. verdict 결정 + submit_verifier_verdict\n"
    "verdict='pass' = 통과 / 'rewrite' = 정정 필요 / 'fail' = 통과 불가\n"
    "highlight 검증 — 둘 중 하나라도 걸리면 verdict='rewrite':\n"
    "  · 환각: text_span 이 cell.clause_text 에 없음\n"
    "  · 의도 불일치: text_span 은 본문에 있으나 reason 이 지적하는 위험과 무관한 구절\n"
)


async def run_agent_verifier(
    *,
    cell: dict[str, Any],
    judge_out: JudgeOut,
    a_out: Any | None,
    b_out: Any | None,
    standards_top3: list[str],
    case_no_set: set[str],
    broadcaster: MultiAgentBroadcaster,
    cell_id: str,
    llm_call: LlmCall,
) -> VerifierOut:
    await broadcaster.agent_started(cell_id=cell_id, agent_id="verifier")
    started = time.monotonic()
    try:
        async def _check_legal_terms(text: str) -> list[str]:
            return check_legal_terms(text)

        async def _validate_case_id(case_no: str) -> bool:
            return validate_case_id(case_no, case_no_set)

        async def _validate_quote(quote: str) -> bool:
            return validate_quote_in_context(quote, standards_top3)

        clause_text = str(cell.get("clause_text", ""))

        async def _validate_highlight_grounding(text_span: str) -> bool:
            """judge highlight 의 text_span 이 cell.clause_text 에 실재하는지 (환각 검출)."""
            return validate_quote_in_context(text_span, [clause_text])

        tool_registry: dict[str, Callable[..., Awaitable[Any]]] = {
            "check_legal_terms": _check_legal_terms,
            "validate_case_id": _validate_case_id,
            "validate_quote_in_context": _validate_quote,
            "validate_highlight_grounding": _validate_highlight_grounding,
        }

        seed_messages = [
            {"role": "system", "content": SYSTEM_PROMPT_VERIFIER},
            {"role": "user", "content": _format_verifier_prompt(cell, judge_out, a_out, b_out)},
        ]

        result = await run_phase_loop(
            agent_id="verifier",
            phases=VERIFIER_PHASES,
            seed_messages=seed_messages,
            tool_registry=tool_registry,
            terminal_tool_name="submit_verifier_verdict",
            terminal_schema=VerifierOut,
            llm_call=llm_call,
            broadcaster=broadcaster,
            cell_id=cell_id,
        )
        assert isinstance(result, VerifierOut)
        await broadcaster.agent_message(cell_id=cell_id, agent_id="verifier", body=result.model_dump())
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="verifier",
            duration_ms=int((time.monotonic() - started) * 1000), status="ok",
        )
        return result
    except Exception:
        await broadcaster.agent_done(
            cell_id=cell_id, agent_id="verifier",
            duration_ms=int((time.monotonic() - started) * 1000), status="failed",
        )
        raise


async def rewrite_judge(
    *,
    judge_out: JudgeOut,
    ver_out: VerifierOut,
    llm_call: LlmCall,
    cell: dict[str, Any] | None = None,
) -> JudgeOut:
    from app.services.multiagent.loop import _terminal_to_tool_schema

    # 본문에 grounding 안 된 highlight (환각) 는 제거. cell 미전달이면 전체 보존.
    clause_text = str(cell.get("clause_text", "")) if cell else ""
    if clause_text:
        grounded = [
            h for h in judge_out.highlights
            if validate_quote_in_context(h.text_span, [clause_text])
        ]
    else:
        grounded = list(judge_out.highlights)

    tool_schema = _terminal_to_tool_schema("submit_judge", JudgeOut)
    prompt = (
        "다음 본문에 법적 판정 어휘가 포함되어 reject 됐습니다. flags 를 반영해 "
        "'표준과 차이', '위반 의심' 같은 톤으로 정정해 submit_judge tool 로 다시 출력하세요.\n"
        f"flags: {ver_out.flags}\n"
        f"summary: {judge_out.summary}\n"
        f"recommendation: {judge_out.recommendation}\n"
    )
    response = await llm_call(
        [{"role": "user", "content": prompt}], [tool_schema], force_tool="submit_judge",
    )
    for tc in (response.get("tool_calls") or []):
        if tc.get("name") != "submit_judge":
            continue
        args = tc.get("args") or {}
        try:
            return JudgeOut.model_validate({
                "consensus": args.get("consensus", judge_out.consensus),
                "severity": args.get("severity", judge_out.severity),
                "summary": args.get("summary", judge_out.summary),
                "recommendation": args.get("recommendation", judge_out.recommendation),
                "highlights": [h.model_dump() for h in grounded],
            })
        except Exception:
            return judge_out.model_copy(update={"highlights": grounded})
    return judge_out.model_copy(update={"highlights": grounded})


def _format_verifier_prompt(
    cell: dict[str, Any],
    judge_out: JudgeOut,
    a_out: Any | None,
    b_out: Any | None,
) -> str:
    import json
    return json.dumps({
        "judge": judge_out.model_dump(),
        "a": a_out.model_dump() if a_out else None,
        "b": b_out.model_dump() if b_out else None,
    }, ensure_ascii=False)

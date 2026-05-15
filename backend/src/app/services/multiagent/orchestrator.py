from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.services.multiagent.agent_a import run_agent_a
from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.agent_judge import run_agent_judge
from app.services.multiagent.agent_verifier import rewrite_judge, run_agent_verifier
from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.loop import AgentFinalResponseError, LlmCall
from app.services.multiagent.sse import MultiAgentBroadcaster

logger = logging.getLogger(__name__)


class CellFailedError(RuntimeError):
    pass


async def _attempt_cell(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    llm_call: LlmCall,
) -> dict[str, Any] | None:
    cell_id = cell["id"]
    try:
        a_task = asyncio.create_task(run_agent_a(
            cell=cell, context=context, broadcaster=broadcaster,
            cell_id=cell_id, llm_call=llm_call,
            chroma=context.get("chroma"),
        ))
        b_task = asyncio.create_task(run_agent_b(
            cell=cell, context=context, broadcaster=broadcaster,
            cell_id=cell_id, llm_call=llm_call,
            chroma=context.get("chroma"),
        ))
        a_out, b_out = await asyncio.gather(a_task, b_task, return_exceptions=True)

        if isinstance(a_out, BaseException) or isinstance(b_out, BaseException):
            raise CellFailedError("analyzer_fail")

        judge_out = await run_agent_judge(
            cell=cell, a_out=a_out, b_out=b_out, law_index=context.get("law_index"),
            broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
        )

        ver_out = await run_agent_verifier(
            cell=cell, judge_out=judge_out, a_out=a_out, b_out=b_out,
            standards_top3=[s.get("document_text", "") for s in context.get("standards", [])],
            case_no_set=context.get("case_no_set", set()),
            broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
        )
        await broadcaster.agent_verdict(
            cell_id=cell_id, verdict=ver_out.verdict, flags=list(ver_out.flags),
        )

        rewrite_attempts = 0
        while ver_out.verdict == "rewrite" and rewrite_attempts < 2:
            rewrite_attempts += 1
            await broadcaster.agent_rewrite_started(
                cell_id=cell_id, attempt=rewrite_attempts,
            )
            judge_out = await rewrite_judge(
                judge_out=judge_out, ver_out=ver_out, llm_call=llm_call, cell=cell,
            )
            await broadcaster.agent_message(
                cell_id=cell_id, agent_id="judge", body=judge_out.model_dump(),
            )
            ver_out = await run_agent_verifier(
                cell=cell, judge_out=judge_out, a_out=a_out, b_out=b_out,
                standards_top3=[s.get("document_text", "") for s in context.get("standards", [])],
                case_no_set=context.get("case_no_set", set()),
                broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
            )
            await broadcaster.agent_verdict(
                cell_id=cell_id, verdict=ver_out.verdict, flags=list(ver_out.flags),
            )

        # Verifier 가 pass 를 못 내도 셀을 버리지 않는다 — 마지막 judge_out 은 rewrite 를
        # 거쳐 highlight 가 결정적으로 grounding 됐고 톤도 정정됐다. Verifier 는 표현을
        # 소독하는 역할이지, 위험 판정을 무효화(=green)할 권한은 없다.
        if ver_out.verdict != "pass":
            logger.warning(
                "verifier did not pass after rewrites; degrading gracefully",
                extra={
                    "cell_id": cell_id,
                    "verdict": ver_out.verdict,
                    "flags": ver_out.flags,
                    "severity": judge_out.severity,
                },
            )

        return to_legacy_output(judge_out=judge_out, a_out=a_out, b_out=b_out)
    except (CellFailedError, AgentFinalResponseError) as e:
        logger.warning(
            "multiagent cell failed",
            extra={"cell_id": cell_id, "error": f"{type(e).__name__}: {e}"},
        )
        return None
    except Exception as e:
        logger.warning(
            "multiagent cell raised unexpected error",
            extra={"cell_id": cell_id, "error": f"{type(e).__name__}: {e}"},
        )
        return None


async def compare_cell_multi(
    *,
    cell: dict[str, Any],
    context: dict[str, Any],
    broadcaster: MultiAgentBroadcaster,
    cell_sem: asyncio.Semaphore,
    llm_call: LlmCall,
) -> dict[str, Any] | None:
    cell_id = cell["id"]
    async with cell_sem:
        result = await _attempt_cell(
            cell=cell, context=context, broadcaster=broadcaster, llm_call=llm_call,
        )
        if result is None:
            # 타임아웃·malformed LLM 출력은 비결정적이라 재시도로 복구되는 경우가 많다.
            logger.info("retrying failed multiagent cell once", extra={"cell_id": cell_id})
            result = await _attempt_cell(
                cell=cell, context=context, broadcaster=broadcaster, llm_call=llm_call,
            )
        if result is None:
            logger.error(
                "multiagent cell failed after retry", extra={"cell_id": cell_id}
            )
        return result

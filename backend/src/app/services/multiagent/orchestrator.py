from __future__ import annotations

import asyncio
from typing import Any

from app.services.multiagent.agent_a import run_agent_a
from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.agent_judge import run_agent_judge
from app.services.multiagent.agent_verifier import rewrite_judge, run_agent_verifier
from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.loop import AgentFinalResponseError, LlmCall
from app.services.multiagent.sse import MultiAgentBroadcaster


class CellFailedError(RuntimeError):
    pass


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
                    judge_out=judge_out, ver_out=ver_out, llm_call=llm_call,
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

            if ver_out.verdict != "pass":
                raise CellFailedError("verifier_fail")

            return to_legacy_output(judge_out=judge_out, a_out=a_out, b_out=b_out)
        except (CellFailedError, AgentFinalResponseError):
            return None
        except Exception:
            return None

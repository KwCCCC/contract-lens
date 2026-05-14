from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.api.schemas.report import ReportResponse
from app.config import get_settings
from app.models.job import JobStage
from app.pii.masker import pre_mask_for_external_many
from app.services.assemble import assemble_report
from app.services.classify import (
    ClassifiedClause,
    ExtractedClause,
    classify_dimensions,
    filter_to_cards,
)
from app.services.clauses import flatten_clauses
from app.services.comparison import SolarComparisonOutput, run_comparing
from app.services.multiagent.runner import run_comparing_multi
from app.services.multiagent.solar_llm import make_solar_chat_caller
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.retrieval import ChromaCollections, run_retrieving
from app.services.retrieval.bm25_index import Bm25Indexes
from app.upstage.extract import extract
from app.upstage.parse import parse
from app.upstage.text_cleanup import clean_document

StageEnterHook = Callable[[JobStage], Awaitable[None]]
RetrieveItemHook = Callable[[ClassifiedClause], Awaitable[None]]
RetrieveItemDoneHook = Callable[[ClassifiedClause, int, int], Awaitable[None]]
CompareItemHook = Callable[[ClassifiedClause], Awaitable[None]]
CompareItemDoneHook = Callable[[ClassifiedClause, int, int], Awaitable[None]]


@dataclass(frozen=True)
class AnalysisResult:
    report: ReportResponse
    parties: dict[str, str]


def _cell_dict(card: ClassifiedClause) -> dict[str, Any]:
    return {
        "id": card.clause.id,
        "clause_text": card.clause.clause_text,
        "dimension_keys": list(card.dimension_keys),
    }


def _fail_placeholder() -> SolarComparisonOutput:
    return SolarComparisonOutput(
        comparable=False,
        severity="green",
        summary="",
        commentary="",
        comparisons={
            "standard": {"relevant": False},
            "precedent": {"relevant": False},
            "stat": {"relevant": False},
        },
        highlights=[],
    )


async def analyze_to_clean_report(
    pdf_path: Path,
    bm25: Bm25Indexes,
    chroma: ChromaCollections,
    *,
    original_filename: str,
    on_stage_enter: StageEnterHook | None = None,
    on_retrieve_item_start: RetrieveItemHook | None = None,
    on_retrieve_item_done: RetrieveItemDoneHook | None = None,
    on_compare_item_start: CompareItemHook | None = None,
    on_compare_item_done: CompareItemDoneHook | None = None,
    law_index: Any = None,
    case_no_set: frozenset[str] | None = None,
    broadcaster: MultiAgentBroadcaster | None = None,
) -> AnalysisResult:
    if on_stage_enter is not None:
        await on_stage_enter(JobStage.PARSING)
    parse_result = await parse(pdf_path)
    parse_result = await clean_document(parse_result)
    raw_clauses = flatten_clauses(parse_result)

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.EXTRACTING)
    extracted = await extract(pdf_path)
    name_whitelist = [
        name
        for key in ("employer_name", "employee_name")
        if isinstance(name := extracted.fields.get(key), str)
    ]

    masked_texts, parties = pre_mask_for_external_many(
        [c.clause_text for c in raw_clauses],
        name_whitelist=name_whitelist,
    )
    masked_clauses = [
        ExtractedClause(
            id=c.id,
            clause_text=t,
            clause_order=c.clause_order,
            page=c.page,
        )
        for c, t in zip(raw_clauses, masked_texts, strict=True)
    ]

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.CLASSIFYING)
    classified = await classify_dimensions(masked_clauses)
    cards = filter_to_cards(classified)

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.RETRIEVING)
    retrieved = await run_retrieving(
        cards,
        bm25,
        chroma,
        on_item_start=on_retrieve_item_start,
        on_item_done=on_retrieve_item_done,
    )

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.COMPARING)
    failed_card_ids: frozenset[str] = frozenset()
    if broadcaster is not None:
        settings = get_settings()
        llm_call = make_solar_chat_caller(timeout_sec=settings.multi_agent_agent_timeout_sec)
        multi_outputs = await run_comparing_multi(
            cells=[_cell_dict(card) for card in cards],
            cards=cards,
            retrieved=retrieved,
            law_index=law_index,
            case_no_set=case_no_set if case_no_set is not None else frozenset(),
            broadcaster=broadcaster,
            llm_call=llm_call,
            cell_inflight_cap=settings.multi_agent_cell_inflight,
            chroma=chroma,
            on_compare_item_start=on_compare_item_start,
            on_compare_item_done=on_compare_item_done,
        )
        # None = 재시도까지 실패한 셀. assemble 가 green 으로 숨기지 않고 amber 로 노출한다.
        failed_card_ids = frozenset(
            cards[i].clause.id for i, o in enumerate(multi_outputs) if o is None
        )
        solar_outputs = [
            SolarComparisonOutput.model_validate(o) if o is not None else _fail_placeholder()
            for o in multi_outputs
        ]
    else:
        solar_outputs = await run_comparing(
            cards,
            retrieved,
            on_item_start=on_compare_item_start,
            on_item_done=on_compare_item_done,
        )

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.ASSEMBLING)
    report = assemble_report(
        masked_clauses, cards, retrieved, solar_outputs, failed_card_ids
    )
    report = report.model_copy(update={"original_filename": original_filename})
    return AnalysisResult(report=report, parties=parties)


__all__ = [
    "AnalysisResult",
    "CompareItemDoneHook",
    "CompareItemHook",
    "RetrieveItemDoneHook",
    "RetrieveItemHook",
    "StageEnterHook",
    "_cell_dict",
    "_fail_placeholder",
    "analyze_to_clean_report",
]

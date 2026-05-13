from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from app.api.schemas.report import ReportResponse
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
from app.services.comparison import run_comparing
from app.services.retrieval import ChromaCollections, run_retrieving
from app.services.retrieval.bm25_index import Bm25Indexes
from app.upstage.classify import classify
from app.upstage.extract import extract
from app.upstage.parse import parse
from app.upstage.schemas import ContractType, build_extract_schema

_CONTRACT_TYPE_LABEL: dict[ContractType, str] = {
    ContractType.LABOR_REGULAR: "근로계약서 (정규직)",
    ContractType.LABOR_FIXED_TERM: "근로계약서 (기간제)",
    ContractType.LABOR_PART_TIME: "근로계약서 (단시간)",
}


StageEnterHook = Callable[[JobStage], Awaitable[None]]
RetrieveItemHook = Callable[[ClassifiedClause], Awaitable[None]]
RetrieveItemDoneHook = Callable[[ClassifiedClause, int, int], Awaitable[None]]


@dataclass(frozen=True)
class AnalysisResult:
    report: ReportResponse
    parties: dict[str, str]


async def analyze_to_clean_report(
    pdf_path: Path,
    bm25: Bm25Indexes,
    chroma: ChromaCollections,
    *,
    on_stage_enter: StageEnterHook | None = None,
    on_retrieve_item_start: RetrieveItemHook | None = None,
    on_retrieve_item_done: RetrieveItemDoneHook | None = None,
) -> AnalysisResult:
    if on_stage_enter is not None:
        await on_stage_enter(JobStage.PARSING)
    parse_result = await parse(pdf_path)
    raw_clauses = flatten_clauses(parse_result)

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.EXTRACTING)
    contract_type = await classify(pdf_path)
    schema = build_extract_schema(contract_type)
    await extract(pdf_path, schema)

    masked_texts, parties = pre_mask_for_external_many(
        [c.clause_text for c in raw_clauses]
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
    solar_outputs = await run_comparing(cards, retrieved)

    if on_stage_enter is not None:
        await on_stage_enter(JobStage.ASSEMBLING)
    report = assemble_report(masked_clauses, cards, retrieved, solar_outputs)
    report = report.model_copy(
        update={"contract_type_label": _CONTRACT_TYPE_LABEL[contract_type]}
    )
    return AnalysisResult(report=report, parties=parties)


__all__ = [
    "AnalysisResult",
    "RetrieveItemDoneHook",
    "RetrieveItemHook",
    "StageEnterHook",
    "analyze_to_clean_report",
]

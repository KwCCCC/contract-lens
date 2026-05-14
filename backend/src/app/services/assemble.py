from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from typing import Literal
from uuid import uuid4

from app.api.schemas.report import (
    ClauseCard,
    ClauseMetadata,
    Comparisons,
    Mark,
    Paragraph,
    PrecedentCell,
    ReportResponse,
    RiskSummary,
    StandardCell,
    StatCell,
)
from app.services.classify import ClassifiedClause, ExtractedClause
from app.services.comparison import (
    SolarComparisonCell,
    SolarComparisonOutput,
    SolarComparisons,
    SolarHighlight,
)
from app.services.retrieval import CollectionHit, RetrievedHits

logger = logging.getLogger(__name__)


def _split_paragraphs(source_text: str) -> list[str]:
    return [line.strip() for line in source_text.split("\n") if line.strip()]


def _locate_marks(
    paragraphs: list[str], highlights: list[SolarHighlight]
) -> list[list[Mark]]:
    by_para: list[list[Mark]] = [[] for _ in paragraphs]
    for h in highlights:
        located = False
        for i, p in enumerate(paragraphs):
            if h.text_span in p:
                by_para[i].append(
                    Mark(text_span=h.text_span, severity=h.severity, reason=h.reason)
                )
                located = True
                break
        if not located:
            logger.warning(
                "solar highlight span not found in paragraphs",
                extra={"text_span": h.text_span[:50]},
            )
    return by_para


def _assemble_standard(
    hit: CollectionHit | None, solar: SolarComparisonCell
) -> StandardCell:
    if hit is None or not solar.relevant:
        return StandardCell(
            relevant=False,
            reason=solar.reason or ("해당 표준조항 미가용" if hit is None else None),
        )
    return StandardCell(
        relevant=True,
        diff_text=solar.diff_text,
        source_id=hit.metadata.get("base_id"),
        source_url=hit.metadata.get("source_url"),
        source_title=hit.metadata.get("source_title"),
        contract_type=hit.metadata.get("contract_type"),
    )


def _assemble_precedent(
    hit: CollectionHit | None, solar: SolarComparisonCell
) -> PrecedentCell:
    if hit is None or not solar.relevant:
        return PrecedentCell(
            relevant=False,
            reason=solar.reason or ("관련 판례 미가용" if hit is None else None),
        )
    decided_iso = hit.metadata.get("decided_at_iso")
    return PrecedentCell(
        relevant=True,
        diff_text=solar.diff_text,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        court=hit.metadata.get("court"),
        decided_at=date.fromisoformat(decided_iso) if decided_iso else None,
        case_number=hit.metadata.get("case_number"),
    )


def _assemble_stat(hit: CollectionHit | None, solar: SolarComparisonCell) -> StatCell:
    if hit is None or not solar.relevant:
        return StatCell(
            relevant=False,
            reason=solar.reason or ("공식 통계 미가용" if hit is None else None),
        )
    return StatCell(
        relevant=True,
        diff_text=solar.diff_text,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        value_label=hit.metadata.get("value_label"),
        industry=hit.metadata.get("industry_or_total"),
        year=hit.metadata.get("year"),
    )


def _assemble_comparisons(
    hit: RetrievedHits, solar_cmp: SolarComparisons
) -> Comparisons:
    return Comparisons(
        standard=_assemble_standard(hit.standard, solar_cmp.standard),
        precedent=_assemble_precedent(hit.precedent, solar_cmp.precedent),
        stat=_assemble_stat(hit.stat, solar_cmp.stat),
    )


def _assemble_unanalyzed(ie: ExtractedClause) -> ClauseCard:
    paragraphs_text = _split_paragraphs(ie.clause_text)
    return ClauseCard(
        id=uuid4().hex,
        clause_order=ie.clause_order,
        page=ie.page,
        dimension_keys=[],
        severity="green",
        summary="",
        source_text=ie.clause_text,
        paragraphs=[Paragraph(text=t, marks=[]) for t in paragraphs_text],
        commentary_text="",
        comparisons=Comparisons(
            standard=StandardCell(relevant=False),
            precedent=PrecedentCell(relevant=False),
            stat=StatCell(relevant=False),
        ),
        metadata=ClauseMetadata(),
    )


def _assemble_clause(
    card: ClassifiedClause,
    hit: RetrievedHits,
    solar: SolarComparisonOutput,
) -> ClauseCard:
    source_text = card.clause.clause_text
    paragraphs_text = _split_paragraphs(source_text)
    marks_by_para = _locate_marks(paragraphs_text, solar.highlights)
    return ClauseCard(
        id=uuid4().hex,
        clause_order=card.clause.clause_order,
        page=card.clause.page,
        dimension_keys=card.dimension_keys,
        severity=solar.severity,
        summary=solar.summary,
        source_text=source_text,
        paragraphs=[
            Paragraph(text=t, marks=marks_by_para[i])
            for i, t in enumerate(paragraphs_text)
        ],
        commentary_text=solar.commentary,
        comparisons=_assemble_comparisons(hit, solar.comparisons),
        metadata=ClauseMetadata(),
    )


def _weighted_overall(red: int, amber: int) -> Literal["low", "medium", "high"]:
    score = red * 3 + amber * 1
    if score == 0:
        return "low"
    if score <= 3:
        return "medium"
    return "high"


def compute_risk_summary(
    assembled_cards: list[ClauseCard], total_clauses: int
) -> RiskSummary:
    red = sum(1 for c in assembled_cards if c.severity == "red")
    amber = sum(1 for c in assembled_cards if c.severity == "amber")
    green = sum(1 for c in assembled_cards if c.severity == "green")
    level = _weighted_overall(red, amber)
    return RiskSummary(
        level=level,
        total_clauses=total_clauses,
        red_count=red,
        amber_count=amber,
        green_count=green,
        score=red * 3 + amber * 1,
        lawyer_cta=level != "low",
    )


def assemble_report(
    ie_clauses: list[ExtractedClause],
    cards: list[ClassifiedClause],
    retrieved: list[RetrievedHits],
    solar_outputs: list[SolarComparisonOutput],
) -> ReportResponse:
    if not (len(cards) == len(retrieved) == len(solar_outputs)):
        raise ValueError(
            "assemble_report: cards/retrieved/solar_outputs length mismatch"
        )

    analyzed_by_id: dict[str, ClauseCard] = {}
    for card, hit, solar in zip(cards, retrieved, solar_outputs, strict=True):
        if not solar.comparable:
            logger.info(
                "clause dropped (not comparable)",
                extra={"clause_id": card.clause.id},
            )
            continue
        analyzed_by_id[card.clause.id] = _assemble_clause(card, hit, solar)

    full_clauses: list[ClauseCard] = [
        analyzed_by_id[ie.id]
        if ie.id in analyzed_by_id
        else _assemble_unanalyzed(ie)
        for ie in ie_clauses
    ]
    risk_summary = compute_risk_summary(
        list(analyzed_by_id.values()), total_clauses=len(ie_clauses)
    )

    return ReportResponse(
        id=uuid4().hex,
        created_at=datetime.now(UTC),
        contract_type_label="근로계약서",
        risk_summary=risk_summary,
        clauses=full_clauses,
    )


__all__ = [
    "_assemble_clause",
    "_assemble_comparisons",
    "_locate_marks",
    "_split_paragraphs",
    "_weighted_overall",
    "assemble_report",
    "compute_risk_summary",
]

from __future__ import annotations

import logging
import re
from datetime import UTC, date, datetime
from typing import Literal
from uuid import uuid4

from app.api.schemas.report import (
    ClauseCard,
    ClauseMetadata,
    Comparisons,
    DistributionPoint,
    Mark,
    Paragraph,
    PrecedentCell,
    ReportResponse,
    RiskSummary,
    StandardCell,
    StatCell,
)
from app.domain.dim_distribution import get_distribution_rule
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


def _norm_index(text: str) -> tuple[str, list[int]]:
    """공백을 제거한 문자열과, 각 비공백 문자의 원본 인덱스 매핑을 돌려준다."""
    chars: list[str] = []
    pos_map: list[int] = []
    for idx, ch in enumerate(text):
        if not ch.isspace():
            chars.append(ch)
            pos_map.append(idx)
    return "".join(chars), pos_map


def _locate_marks(
    paragraphs: list[str], highlights: list[SolarHighlight]
) -> list[list[Mark]]:
    """Solar highlight 를 문단에 배치한다.

    공백 차이(PDF wrap 잔여 공백, Judge 의 띄어쓰기 교정)를 무시하고 매칭하며,
    문단 경계(`\\n`)를 가로지르는 highlight 는 문단별 Mark 로 쪼갠다. Mark.text_span
    은 정규화 전 원본 부분문자열이라 프론트의 substring 렌더링과 일치한다.
    """
    by_para: list[list[Mark]] = [[] for _ in paragraphs]
    pos_maps: list[list[int]] = []
    char_meta: list[tuple[int, int]] = []  # 정규화 문자 → (문단 idx, 문단 내 idx)
    norm_parts: list[str] = []
    for p_idx, p in enumerate(paragraphs):
        norm, pos_map = _norm_index(p)
        pos_maps.append(pos_map)
        norm_parts.append(norm)
        char_meta.extend((p_idx, k) for k in range(len(norm)))
    norm_all = "".join(norm_parts)

    for h in highlights:
        norm_span = "".join(h.text_span.split())
        start = norm_all.find(norm_span) if norm_span else -1
        if start < 0:
            logger.warning(
                "solar highlight span not found in paragraphs",
                extra={"text_span": h.text_span[:50]},
            )
            continue
        by_group: dict[int, list[int]] = {}
        for p_idx, local in char_meta[start : start + len(norm_span)]:
            by_group.setdefault(p_idx, []).append(local)
        for p_idx, locals_ in by_group.items():
            pos_map = pos_maps[p_idx]
            orig = paragraphs[p_idx][pos_map[locals_[0]] : pos_map[locals_[-1]] + 1]
            by_para[p_idx].append(
                Mark(text_span=orig, severity=h.severity, reason=h.reason)
            )
    return by_para


def _assemble_standard(
    hit: CollectionHit | None, solar: SolarComparisonCell
) -> StandardCell:
    if hit is None:
        return StandardCell(
            relevant=False,
            reason=solar.reason or "해당 표준조항 미가용",
        )
    return StandardCell(
        relevant=True,
        diff_text=solar.diff_text or solar.reason or hit.document_text,
        source_id=hit.metadata.get("base_id"),
        source_url=hit.metadata.get("source_url"),
        source_title=hit.metadata.get("source_title"),
        contract_type=hit.metadata.get("contract_type"),
    )


_CASE_NO_RE = re.compile(r"\d{4}[가-힣]+\d+")


def _extract_case_nos_from_reason(reason: str | None, limit: int = 3) -> list[str]:
    if not reason:
        return []
    matches = _CASE_NO_RE.findall(reason)
    out: list[str] = []
    for m in matches:
        if m not in out:
            out.append(m)
        if len(out) >= limit:
            break
    return out


def _assemble_precedent(
    hit: CollectionHit | None,
    solar: SolarComparisonCell,
    extra_hits: list[CollectionHit] | None = None,
) -> PrecedentCell:
    similar_cases: list[str] | None = None
    if extra_hits:
        collected: list[str] = []
        for h in extra_hits[:3]:
            cn = h.metadata.get("case_number") or h.metadata.get("case_no")
            if cn:
                collected.append(cn)
        similar_cases = collected or None
    if similar_cases is None:
        fallback = _extract_case_nos_from_reason(solar.reason)
        if hit is not None:
            primary = hit.metadata.get("case_number") or hit.metadata.get("case_no")
            fallback = [c for c in fallback if c != primary]
        similar_cases = fallback or None

    if hit is None:
        return PrecedentCell(
            relevant=False,
            reason=solar.reason or "관련 판례 미가용",
            similar_cases=similar_cases,
        )
    decided_iso = hit.metadata.get("decided_at_iso")
    diff = solar.diff_text or solar.reason
    if not diff:
        parts = hit.document_text.split("\n", 1)
        diff = parts[1] if len(parts) > 1 else hit.document_text
    return PrecedentCell(
        relevant=True,
        diff_text=diff,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        court=hit.metadata.get("court"),
        decided_at=date.fromisoformat(decided_iso) if decided_iso else None,
        case_number=hit.metadata.get("case_number"),
        similar_cases=similar_cases,
    )


def _build_distribution(
    dim: str | None, clause_severity: str
) -> tuple[list[DistributionPoint] | None, str | None]:
    rule = get_distribution_rule(dim) if dim else None
    if rule is None:
        return None, None
    distribution = [
        DistributionPoint(
            label=b["label"],
            value_pct=b["value_pct"],
            severity=b["severity"],
            is_user_position=(b["severity"] == clause_severity),
        )
        for b in rule["buckets"]
    ]
    return distribution, rule["meta_note"]


def _assemble_stat(
    hit: CollectionHit | None,
    solar: SolarComparisonCell,
    clause_severity: str,
    clause_dims: list[str] | None = None,
) -> StatCell:
    dim = hit.metadata.get("dimension_key") if hit is not None else None
    if dim is None and clause_dims:
        dim = clause_dims[0]
    distribution, meta_note = _build_distribution(dim, clause_severity)
    if hit is None:
        return StatCell(
            relevant=bool(distribution),
            reason=solar.reason or "공식 통계 미가용",
            distribution=distribution,
            meta_note=meta_note,
        )
    return StatCell(
        relevant=True,
        diff_text=solar.diff_text or solar.reason or hit.document_text,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        value_label=hit.metadata.get("value_label"),
        industry=hit.metadata.get("industry_or_total"),
        year=hit.metadata.get("year"),
        distribution=distribution,
        meta_note=meta_note,
    )


def _assemble_comparisons(
    hit: RetrievedHits,
    solar_cmp: SolarComparisons,
    severity: str,
    clause_dims: list[str] | None = None,
) -> Comparisons:
    extras = getattr(hit, "precedent_extras", None) or []
    return Comparisons(
        standard=_assemble_standard(hit.standard, solar_cmp.standard),
        precedent=_assemble_precedent(hit.precedent, solar_cmp.precedent, extra_hits=extras),
        stat=_assemble_stat(
            hit.stat, solar_cmp.stat, clause_severity=severity, clause_dims=clause_dims,
        ),
    )


_FAILED_SUMMARY = "자동 분석을 완료하지 못했습니다. 직접 확인이 필요합니다."
_FAILED_COMMENTARY = (
    "이 조항은 자동 분석 중 오류로 비교 결과를 생성하지 못했습니다. "
    "내용을 직접 확인하시고, 우려가 있으면 변호사 상담을 권합니다."
)


def _assemble_failed(card: ClassifiedClause) -> ClauseCard:
    """카드로 선정됐으나 분석이 실패한 조항.

    분석 대상이 아니었던 조항(_assemble_unanalyzed)과 달리, 실패는 green 으로
    숨기지 않고 amber 로 노출해 사용자가 직접 확인하도록 한다.
    """
    source_text = card.clause.clause_text
    paragraphs_text = _split_paragraphs(source_text)
    return ClauseCard(
        id=uuid4().hex,
        clause_order=card.clause.clause_order,
        page=card.clause.page,
        dimension_keys=card.dimension_keys,
        severity="amber",
        summary=_FAILED_SUMMARY,
        source_text=source_text,
        paragraphs=[Paragraph(text=t, marks=[]) for t in paragraphs_text],
        commentary_text=_FAILED_COMMENTARY,
        comparisons=Comparisons(
            standard=StandardCell(relevant=False),
            precedent=PrecedentCell(relevant=False),
            stat=StatCell(relevant=False),
        ),
        metadata=ClauseMetadata(),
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
        comparisons=_assemble_comparisons(
            hit,
            solar.comparisons,
            severity=solar.severity,
            clause_dims=card.dimension_keys,
        ),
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
    )


def assemble_report(
    ie_clauses: list[ExtractedClause],
    cards: list[ClassifiedClause],
    retrieved: list[RetrievedHits],
    solar_outputs: list[SolarComparisonOutput],
    failed_card_ids: frozenset[str] = frozenset(),
) -> ReportResponse:
    if not (len(cards) == len(retrieved) == len(solar_outputs)):
        raise ValueError(
            "assemble_report: cards/retrieved/solar_outputs length mismatch"
        )

    analyzed_by_id: dict[str, ClauseCard] = {}
    for card, hit, solar in zip(cards, retrieved, solar_outputs, strict=True):
        if card.clause.id in failed_card_ids:
            analyzed_by_id[card.clause.id] = _assemble_failed(card)
            continue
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
        risk_summary=risk_summary,
        clauses=full_clauses,
    )


__all__ = [
    "_assemble_clause",
    "_assemble_comparisons",
    "_assemble_failed",
    "_locate_marks",
    "_split_paragraphs",
    "_weighted_overall",
    "assemble_report",
    "compute_risk_summary",
]

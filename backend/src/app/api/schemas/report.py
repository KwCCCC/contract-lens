from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

type DimensionKey = str


class Mark(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text_span: str
    severity: Literal["red", "amber", "green"]
    reason: str


class Paragraph(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    marks: list[Mark] = []


class ClauseMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    has_table: bool = False
    has_stamp: bool = False
    has_handwriting: bool = False


class DistributionPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    value_pct: float
    severity: Literal["green", "amber", "red"]
    is_user_position: bool = False


class StandardCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    source_title: str | None = None
    contract_type: str | None = None


class PrecedentCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    court: str | None = None
    decided_at: date | None = None
    case_number: str | None = None
    similar_cases: list[str] | None = None


class StatCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    value_label: str | None = None
    industry: str | None = None
    year: int | None = None
    distribution: list[DistributionPoint] | None = None
    meta_note: str | None = None


class Comparisons(BaseModel):
    model_config = ConfigDict(extra="forbid")

    standard: StandardCell
    precedent: PrecedentCell
    stat: StatCell


class ClauseCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    clause_order: int
    page: int
    dimension_keys: list[DimensionKey]
    severity: Literal["red", "amber", "green"]
    summary: str
    source_text: str
    paragraphs: list[Paragraph]
    commentary_text: str
    comparisons: Comparisons
    metadata: ClauseMetadata


class RiskSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level: Literal["low", "medium", "high"]
    total_clauses: int
    red_count: int
    amber_count: int
    green_count: int
    score: int


class ReportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    created_at: datetime
    original_filename: str | None = None
    risk_summary: RiskSummary
    clauses: list[ClauseCard]

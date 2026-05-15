from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CaseLawCite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_no: str
    relevance: str


class AnalyzerAOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    standard_ref: str
    standard_quote: str
    diff: str
    rationale: str


class AnalyzerBOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_size: int
    sample_match_pct: float
    cited_cases: list[CaseLawCite] = Field(default_factory=list)
    stat_rationale: str
    precedent_rationale: str


class Highlight(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text_span: str
    severity: Literal["red", "amber", "green"]
    reason: str


class JudgeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consensus: Literal["agree", "partial", "conflict"]
    severity: Literal["red", "amber", "green"]
    summary: str
    recommendation: str
    highlights: list[Highlight] = Field(default_factory=list)


class VerifierOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verdict: Literal["pass", "rewrite", "fail"]
    flags: list[str] = Field(default_factory=list)
    rewritten: JudgeOut | None = None


class LawArticle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    article_id: str
    law_name: str
    article_number: str
    label: str
    body: str
    source_url: str
    dimension_keys: list[str]
    category: str

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from rank_bm25 import BM25Okapi

from app.config import get_settings
from app.domain.seed_loader import load_cases, load_standards, load_stats
from app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed


def _tokenize(text: str) -> list[str]:
    return text.split()


@dataclass
class Bm25Indexes:
    standards: BM25Okapi | None = None
    precedents: BM25Okapi | None = None
    stats: BM25Okapi | None = None
    standards_ids: list[str] = field(default_factory=list)
    precedents_ids: list[str] = field(default_factory=list)
    stats_ids: list[str] = field(default_factory=list)
    standards_base_to_chroma: dict[str, list[str]] = field(default_factory=dict)


def _load_standards() -> list[StandardSeed]:
    return load_standards(Path(get_settings().seeds_dir) / "standard.json")


def _load_precedents() -> list[CaseSeed]:
    return load_cases(Path(get_settings().seeds_dir) / "precedents.json")


def _load_stats() -> list[StatSeed]:
    return load_stats(Path(get_settings().seeds_dir) / "stat.json")


def build_bm25_indexes() -> Bm25Indexes:
    standards = _load_standards()
    if not standards:
        raise RuntimeError("no standard rows for bm25")
    precedents = _load_precedents()
    stats = _load_stats()

    std_texts = [_tokenize(f"{s.title}\n{s.text}") for s in standards]
    case_texts = [_tokenize(f"{p.court} {p.case_no}\n{p.summary}") for p in precedents]
    stat_texts = [
        _tokenize(f"{s.dimension_key} {s.industry or '전체'} ({s.year})") for s in stats
    ]

    return Bm25Indexes(
        standards=BM25Okapi(std_texts) if std_texts else None,
        precedents=BM25Okapi(case_texts) if case_texts else None,
        stats=BM25Okapi(stat_texts) if stat_texts else None,
        standards_ids=[s.base_id for s in standards],
        precedents_ids=[p.id for p in precedents],
        stats_ids=[s.id for s in stats],
        standards_base_to_chroma={
            s.base_id: [f"{s.base_id}__{dim}" for dim in s.dimension_keys]
            for s in standards
        },
    )

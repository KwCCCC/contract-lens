from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi

from app.config import get_settings
from app.domain.seed_loader import load_standards
from app.domain.seed_schemas import StandardSeed


def _tokenize(text: str) -> list[str]:
    return text.split()


class BM25Wrapper:
    def __init__(self, corpus: list[dict[str, Any]]) -> None:
        self._corpus = corpus
        self._tokens = [_tokenize(r["text"]) for r in corpus]
        self._bm25 = BM25Okapi(self._tokens) if self._tokens else None

    def search(self, query: str, *, top_k: int) -> list[dict[str, Any]]:
        if not self._corpus or self._bm25 is None:
            return []
        scores = self._bm25.get_scores(_tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [self._corpus[i] for i in ranked[:top_k]]


@dataclass
class Bm25Indexes:
    standards: BM25Wrapper


def _load_standards_for_bm25() -> list[StandardSeed]:
    return load_standards(Path(get_settings().seeds_dir) / "standard.json")


def build_indexes() -> Bm25Indexes:
    rows = _load_standards_for_bm25()
    if not rows:
        raise RuntimeError("no standard rows for bm25")
    corpus: list[dict[str, Any]] = [
        {
            "id": r.id,
            "base_id": r.base_id,
            "text": r.text,
            "title": r.title,
            "dimension_keys": r.dimension_keys,
            "contract_type": r.contract_type,
        }
        for r in rows
    ]
    return Bm25Indexes(standards=BM25Wrapper(corpus))

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.services.multiagent.schemas import LawArticle


@dataclass(frozen=True)
class LawIndex:
    by_id: dict[str, LawArticle]

    def lookup(self, article_id: str) -> LawArticle | None:
        return self.by_id.get(article_id)

    def search(self, query: str, dimension_key: str | None = None) -> list[str]:
        q = query.strip()
        hits: list[str] = []
        for art in self.by_id.values():
            if dimension_key is not None and dimension_key not in art.dimension_keys:
                continue
            if q and q not in art.body and q not in art.label:
                continue
            hits.append(art.article_id)
        return hits


def load_law_index(path: Path) -> LawIndex:
    raw = json.loads(path.read_text(encoding="utf-8"))
    arts = [LawArticle.model_validate(rec) for rec in raw]
    return LawIndex(by_id={a.article_id: a for a in arts})

from __future__ import annotations

from app.services.classify import ExtractedClause
from app.upstage.parse import ParsedDocument


def flatten_clauses(doc: ParsedDocument) -> list[ExtractedClause]:
    clauses: list[ExtractedClause] = []
    order = 0
    for page_idx, page in enumerate(doc.pages, start=1):
        for paragraph in page.paragraphs:
            raw = paragraph.get("text")
            text = raw.strip() if isinstance(raw, str) else ""
            if not text:
                continue
            order += 1
            clauses.append(
                ExtractedClause(
                    id=f"c-{page_idx}-{order}",
                    clause_text=text,
                    clause_order=order,
                    page=page_idx,
                )
            )
    return clauses


__all__ = ["flatten_clauses"]

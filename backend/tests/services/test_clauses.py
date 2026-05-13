from __future__ import annotations

from app.services.classify import ExtractedClause
from app.services.clauses import flatten_clauses
from app.upstage.parse import Page, ParsedDocument


def _doc(pages: list[Page]) -> ParsedDocument:
    return ParsedDocument(
        pages=pages,
        has_table=any(p.has_table for p in pages),
        has_stamp=False,
        has_handwriting=False,
        raw={},
    )


def test_flatten_single_page_clauses() -> None:
    doc = _doc(
        [
            Page(
                paragraphs=[
                    {"text": "제1조 임금"},
                    {"text": "제2조 해고"},
                ]
            )
        ]
    )
    clauses = flatten_clauses(doc)
    assert clauses == [
        ExtractedClause(id="c-1-1", clause_text="제1조 임금", clause_order=1, page=1),
        ExtractedClause(id="c-1-2", clause_text="제2조 해고", clause_order=2, page=1),
    ]


def test_flatten_multi_page_continues_order() -> None:
    doc = _doc(
        [
            Page(paragraphs=[{"text": "page1-a"}]),
            Page(paragraphs=[{"text": "page2-a"}, {"text": "page2-b"}]),
        ]
    )
    clauses = flatten_clauses(doc)
    assert len(clauses) == 3
    assert clauses[0].page == 1
    assert clauses[0].clause_order == 1
    assert clauses[1].page == 2
    assert clauses[1].clause_order == 2
    assert clauses[2].page == 2
    assert clauses[2].clause_order == 3


def test_flatten_skips_empty_text() -> None:
    doc = _doc(
        [
            Page(
                paragraphs=[
                    {"text": "ok"},
                    {"text": ""},
                    {"text": "   "},
                    {"text": "more"},
                ]
            )
        ]
    )
    clauses = flatten_clauses(doc)
    assert [c.clause_text for c in clauses] == ["ok", "more"]


def test_flatten_handles_missing_text_field() -> None:
    doc = _doc(
        [
            Page(
                paragraphs=[
                    {"category": "paragraph"},  # text 없음
                    {"text": "valid"},
                ]
            )
        ]
    )
    clauses = flatten_clauses(doc)
    assert [c.clause_text for c in clauses] == ["valid"]


def test_flatten_empty_doc_returns_empty() -> None:
    assert flatten_clauses(_doc([])) == []

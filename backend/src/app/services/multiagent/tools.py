from __future__ import annotations

import re
from collections.abc import Iterable

LEGAL_TERMS: frozenset[str] = frozenset({"위법", "무효", "불법", "처벌"})

_PUNCT_WS_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def normalize_for_substring(text: str) -> str:
    return _PUNCT_WS_RE.sub("", text)


def check_legal_terms(text: str) -> list[str]:
    return [term for term in LEGAL_TERMS if term in text]


def validate_quote_in_context(quote: str, contexts: Iterable[str]) -> bool:
    needle = normalize_for_substring(quote)
    if not needle:
        return False
    for ctx in contexts:
        if needle in normalize_for_substring(ctx):
            return True
    return False


def validate_case_id(case_no: str, fixture_set: Iterable[str]) -> bool:
    return case_no in set(fixture_set)

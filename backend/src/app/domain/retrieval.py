from __future__ import annotations

from typing import Any


def _post_standards(
    raw: list[dict[str, Any]], dimension_filter: str
) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for row in raw:
        if row["metadata"]["dimension_key"] != dimension_filter:
            continue
        base_id = row["metadata"]["base_id"]
        if base_id in seen:
            continue
        seen.add(base_id)
        out.append(row)
    return out


def _post_precedents(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return raw[:1]


def _post_stats(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(raw, key=lambda r: int(r["metadata"]["year"]), reverse=True)

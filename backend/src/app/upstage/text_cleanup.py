from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from app.upstage.chat import ChatResponse, chat, json_mode_response_format
from app.upstage.parse import ParsedDocument, _pages_from_elements

logger = logging.getLogger(__name__)

ChatFn = Callable[..., Awaitable[ChatResponse]]

_NEWLINE_TOKEN = "⏎"
_SKIP_CATEGORIES = {"table", "header", "footer"}

_SYSTEM_PROMPT = """당신은 PDF 파싱 텍스트를 정리하는 도구입니다. 입력은 요소(element) 배열이며
각 요소에 category 와 text 가 있습니다. text 안의 ⏎ 는 PDF 페이지 폭 때문에
생긴 줄바꿈 표시입니다. category 에 따라 아래 작업만 하고 그 외에는 글자 하나도
바꾸지 않습니다.

[category 가 paragraph / list / heading 등]
⏎ 를 다음 규칙으로 정리합니다.
1. ⏎ 가 한 단어를 끊었으면 공백 없이 이어 붙인다. 예: "근속연수를 곱⏎한" -> "근속연수를 곱한"
2. ⏎ 가 단어와 단어 사이면 공백 하나로 이어 붙인다. 예: "보험료⏎중 사용자" -> "보험료 중 사용자"
3. 글자, 숫자, 기호, 조사, 어순을 절대 바꾸지 않는다. 맞춤법 교정, 표현 변경, 요약,
   내용 추가, 삭제, 로마자 변환 모두 금지. 오직 ⏎ 와 공백만 조정한다.
4. 번호 목록("1.", "2." 등) 항목 사이의 ⏎ 는 ⏎ 그대로 유지한다.

출력 형식: {"cleaned": ["...", ...]} — 정리된 text 문자열 배열. 객체 아님.
입력 N개 → 출력 정확히 N개, 순서 동일. 한 요소는 한 문자열 (표/목록 여러 줄도 ⏎ 로 이어 하나로).
설명 없이 JSON 객체만."""


def table_to_bullets(md: str) -> str:
    """마크다운 표를 결정적으로 불렛 리스트로 변환한다.

    `| a | b |` 구조가 이미 있어 환각 여지가 없으므로 LLM 없이 변환한다.
    표가 아니면(파이프 행이 2줄 미만) 입력을 그대로 돌려준다.
    """
    rows: list[list[str]] = []
    for raw_line in md.replace(_NEWLINE_TOKEN, "\n").splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        rows.append([c.strip() for c in line.strip("|").split("|")])
    if len(rows) < 2:
        return md
    header, out = rows[0], []
    for row in rows[1:]:
        label = row[0] if row else ""
        if len(header) <= 2:
            out.append(f"- {label}: {row[1] if len(row) > 1 else ''}")
        else:
            parts = [
                f"{header[i] if i < len(header) else ''} {row[i]}".strip()
                for i in range(1, len(row))
            ]
            out.append(f"- {label}: " + ", ".join(parts))
    return "\n".join(out)


def _encode(text: str) -> str:
    return text.replace("\n", _NEWLINE_TOKEN)


def _decode(text: str) -> str:
    return text.replace(_NEWLINE_TOKEN, "\n")


def _strip_for_guard(text: str) -> str:
    return text.replace(_NEWLINE_TOKEN, "").replace("\n", "").replace(" ", "")


def _guard(original_encoded: str, cleaned: str) -> bool:
    """cleaned 가 원문에서 ⏎/공백만 조정했는지 검증한다 (내용 변경이면 False)."""
    return _strip_for_guard(original_encoded) == _strip_for_guard(cleaned)


async def _llm_clean(payload: list[dict[str, str]], chat_fn: ChatFn) -> list[str] | None:
    """문서당 1회 배치 호출. 실패하거나 형식이 어긋나면 None (전체 fallback)."""
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
    try:
        resp = await chat_fn(
            messages,
            response_format=json_mode_response_format(),
            stage="parsing",
        )
    except Exception:
        logger.warning("text cleanup LLM 호출 실패 — 결정적 fallback", exc_info=True)
        return None
    try:
        data = json.loads(resp.content)
    except (json.JSONDecodeError, TypeError):
        logger.warning("text cleanup 응답 JSON 파싱 실패 — 결정적 fallback")
        return None
    cleaned = data.get("cleaned") if isinstance(data, dict) else None
    if not isinstance(cleaned, list) or not all(isinstance(c, str) for c in cleaned):
        logger.warning("text cleanup 응답 형식 불일치 — 결정적 fallback")
        return None
    return cleaned


async def _build_overrides(
    elements: list[dict[str, Any]], chat_fn: ChatFn
) -> dict[int, str]:
    """element index → 정리된 text. table 은 결정적, 그 외는 LLM 배치 + 가드."""
    overrides: dict[int, str] = {}
    llm_indices: list[int] = []
    llm_payload: list[dict[str, str]] = []
    for idx, el in enumerate(elements):
        if not isinstance(el, dict):
            continue
        category = str(el.get("category") or "")
        content = el.get("content")
        if not isinstance(content, dict):
            continue
        if category in {"header", "footer"}:
            continue
        if category == "table":
            md = content.get("markdown")
            if isinstance(md, str) and md.strip():
                overrides[idx] = table_to_bullets(md)
            continue
        text = content.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        llm_indices.append(idx)
        llm_payload.append({"category": category, "text": _encode(text)})

    if not llm_payload:
        return overrides

    cleaned = await _llm_clean(llm_payload, chat_fn)
    if cleaned is None or len(cleaned) != len(llm_payload):
        if cleaned is not None:
            logger.warning("text cleanup 개수 불일치 — 결정적 fallback")
        return overrides

    for idx, item, sent in zip(llm_indices, cleaned, llm_payload, strict=True):
        if _guard(sent["text"], item):
            overrides[idx] = _decode(item)
        else:
            logger.warning("text cleanup 가드 실패 — 결정적 fallback (element %d)", idx)
    return overrides


async def clean_document(
    doc: ParsedDocument, *, chat_fn: ChatFn = chat
) -> ParsedDocument:
    """parse() 결과의 PDF wrap 줄바꿈을 정리해 하류 substring 매칭을 복구한다.

    table 은 결정적 변환, paragraph/list 등은 Solar 배치 클리닝(⏎ 인코딩 + 가드).
    LLM 이 실패하거나 내용을 바꾸면 결정적 `_normalize_element_text` 로 fallback.
    elements 경로가 아니면(테스트 stub 등) 원본 doc 을 그대로 돌려준다.
    """
    elements = doc.raw.get("elements")
    if not isinstance(elements, list) or not elements:
        return doc
    overrides = await _build_overrides(elements, chat_fn)
    if not overrides:
        return doc
    new_pages = _pages_from_elements(elements, text_overrides=overrides)
    return doc.model_copy(update={"pages": new_pages})


__all__ = ["clean_document", "table_to_bullets"]

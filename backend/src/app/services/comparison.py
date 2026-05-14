from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.config import get_settings
from app.domain.constants import DIMENSION_META
from app.services.classify import ClassifiedClause
from app.services.retrieval import CollectionHit, RetrievedHits
from app.upstage.chat import chat, json_mode_response_format

CompareItemHook = Callable[[ClassifiedClause], Awaitable[None]]
CompareItemDoneHook = Callable[[ClassifiedClause, int, int], Awaitable[None]]

Severity = Literal["red", "amber", "green"]
_VALID_SEVERITIES: set[str] = {"red", "amber", "green"}


def _coerce_severity(value: Any) -> Any:
    if not isinstance(value, str):
        return "green"
    normalized = value.strip().lower()
    if normalized not in _VALID_SEVERITIES:
        return "green"
    return normalized


class SolarComparisonCell(BaseModel):
    model_config = ConfigDict(extra="ignore")
    relevant: bool = False
    diff_text: str | None = None
    reason: str | None = None

    @field_validator("relevant", mode="before")
    @classmethod
    def _coerce_null_relevant(cls, value: Any) -> Any:
        if value is None:
            return False
        return value

    @field_validator("diff_text", "reason", mode="before")
    @classmethod
    def _coerce_str_or_none(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, list):
            joined = "\n".join(str(item) for item in value if item is not None)
            return joined or None
        if not isinstance(value, str):
            return str(value)
        return value


class SolarHighlight(BaseModel):
    model_config = ConfigDict(extra="ignore")
    text_span: str = ""
    severity: Severity = "green"
    reason: str = ""

    @field_validator("severity", mode="before")
    @classmethod
    def _normalize_severity(cls, value: Any) -> Any:
        return _coerce_severity(value)

    @field_validator("text_span", "reason", mode="before")
    @classmethod
    def _coerce_null_str(cls, value: Any) -> Any:
        if value is None:
            return ""
        if isinstance(value, list):
            return "\n".join(str(item) for item in value if item is not None)
        if not isinstance(value, str):
            return str(value)
        return value


class SolarComparisons(BaseModel):
    model_config = ConfigDict(extra="ignore")
    standard: SolarComparisonCell
    precedent: SolarComparisonCell
    stat: SolarComparisonCell

    @field_validator("standard", "precedent", "stat", mode="before")
    @classmethod
    def _coerce_null_cell(cls, value: Any) -> Any:
        if value is None:
            return {"relevant": False}
        return value

    @model_validator(mode="before")
    @classmethod
    def _fill_missing_cells(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        for key in ("standard", "precedent", "stat"):
            data.setdefault(key, {"relevant": False})
        return data


class SolarComparisonOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    comparable: bool = False
    severity: Severity = "green"
    summary: str = ""
    commentary: str = ""
    comparisons: SolarComparisons
    highlights: list[SolarHighlight] = []

    @field_validator("severity", mode="before")
    @classmethod
    def _normalize_severity(cls, value: Any) -> Any:
        return _coerce_severity(value)

    @field_validator("summary", "commentary", mode="before")
    @classmethod
    def _coerce_str(cls, value: Any) -> Any:
        if value is None:
            return ""
        if isinstance(value, list):
            return "\n".join(str(item) for item in value if item is not None)
        if not isinstance(value, str):
            return str(value)
        return value

    @model_validator(mode="before")
    @classmethod
    def _fill_missing(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        if data.get("comparable") is None:
            data["comparable"] = False
        if data.get("severity") is None:
            data["severity"] = "green"
        if data.get("highlights") is None:
            data["highlights"] = []
        comparisons = data.get("comparisons")
        if comparisons is None or not isinstance(comparisons, dict):
            data["comparisons"] = {
                "standard": None,
                "precedent": None,
                "stat": None,
            }
        return data


def _build_compare_system_prompt() -> str:
    dim_lines = "\n".join(
        f"- {key} = {meta['label_ko']}"
        + (" (risk-critical)" if meta["risk_critical"] else "")
        for key, meta in DIMENSION_META.items()
    )
    return (
        "당신은 한국 근로계약서 조항을 표준계약서/판례/통계와 *비교*만 수행하는 분석 도우미입니다.\n"
        "변호사법 §109 회피를 위해 다음 톤 규칙을 절대 준수합니다.\n"
        "\n"
        "## 톤 규칙 (10)\n"
        "1. 금지 단어: '위법', '법률 위반', '불법'. 대체 표현 '표준과 차이', '판례와 어긋남', '위반 의심' 만 사용한다.\n"
        "2. 비교 사실만 제공 — 법률 판단·단정·추측 금지. 근거는 입력된 표준/판례/통계 자료에서만 인용한다.\n"
        "3. 입력 자료 외 외부 자료 인용 금지 (hallucination 방지).\n"
        "4. 우려 사항은 변호사 상담 권고로 마무리한다 (commentary 끝부분).\n"
        "5. risk-critical dimension (위약/해고/경업) 의 카드는 표준 정합 근거가 명확하지 않으면 green 판정 금지, 최소 amber.\n"
        "6. severity 경계: red = 명문 법령 위반 의심 (예: 위약금 명시·30일 미만 해고예고·24개월+ 경업), amber = 표준 대비 불리하나 즉시 위반은 아님, green = 표준 부합.\n"
        "7. comparable=false 판단 = 후보 자료 전부 미가용 또는 dimension 만 같고 카드 맥락과 무관.\n"
        "8. commentary 길이 100-200자. markdown bold/list 허용, heading 금지.\n"
        "9. highlights.text_span 은 원문 substring 그대로 (paraphrase 금지). PII placeholder (`[PERSON_1]` 등) 는 원형 유지.\n"
        "10. JSON 필드 순서: comparable → severity → summary → commentary → comparisons → highlights. chain-of-thought 노출 금지.\n"
        "\n"
        "## dimension 정의\n"
        f"{dim_lines}\n"
        "\n"
        "## 출력 스키마\n"
        '{"comparable": bool, "severity": "red"|"amber"|"green", "summary": str, "commentary": str, '
        '"comparisons": {"standard": cell, "precedent": cell, "stat": cell}, "highlights": [highlight]}\n'
        "- cell = {\"relevant\": bool, \"diff_text\": str|null, \"reason\": str|null}\n"
        "- highlight = {\"text_span\": str, \"severity\": \"red\"|\"amber\"|\"green\", \"reason\": str}\n"
    )


COMPARE_SYSTEM_PROMPT: str = _build_compare_system_prompt()


def _serialize_hit(hit: CollectionHit | None) -> dict[str, Any] | None:
    if hit is None:
        return None
    return {
        "chroma_id": hit.chroma_id,
        "base_id": hit.base_id,
        "metadata": hit.metadata,
        "document_text": hit.document_text,
    }


def _build_compare_user_prompt(card: ClassifiedClause, hit: RetrievedHits) -> str:
    return json.dumps(
        {
            "card": {
                "clause_text": card.clause.clause_text,
                "dimensions": [
                    {
                        "key": d,
                        "label_ko": DIMENSION_META[d]["label_ko"],
                        "risk_critical": DIMENSION_META[d]["risk_critical"],
                    }
                    for d in card.dimension_keys
                ],
            },
            "candidates": {
                "standard": _serialize_hit(hit.standard),
                "precedent": _serialize_hit(hit.precedent),
                "stat": _serialize_hit(hit.stat),
            },
        },
        ensure_ascii=False,
    )


async def run_comparing(
    cards: list[ClassifiedClause],
    retrieved: list[RetrievedHits],
    *,
    on_item_start: CompareItemHook | None = None,
    on_item_done: CompareItemDoneHook | None = None,
) -> list[SolarComparisonOutput]:
    if not cards:
        return []
    if len(cards) != len(retrieved):
        raise ValueError(
            f"run_comparing: cards({len(cards)}) vs retrieved({len(retrieved)}) length mismatch"
        )

    settings = get_settings()
    sem = asyncio.Semaphore(settings.upstage_chat_cap)
    total = len(cards)
    items_done = 0

    async def compare_one(
        card: ClassifiedClause, hit: RetrievedHits
    ) -> SolarComparisonOutput:
        nonlocal items_done
        if on_item_start is not None:
            await on_item_start(card)
        async with sem:
            response = await chat(
                messages=[
                    {"role": "system", "content": COMPARE_SYSTEM_PROMPT},
                    {"role": "user", "content": _build_compare_user_prompt(card, hit)},
                ],
                model="solar-pro3",
                response_format=json_mode_response_format(),
                seed=settings.compare_seed,
                max_tokens=16384,
                stage="comparing",
            )
        payload = json.loads(response.content)
        result = SolarComparisonOutput.model_validate(payload)
        items_done += 1
        if on_item_done is not None:
            await on_item_done(card, items_done, total)
        return result

    return await asyncio.gather(
        *[compare_one(c, h) for c, h in zip(cards, retrieved, strict=True)]
    )


__all__ = [
    "COMPARE_SYSTEM_PROMPT",
    "Severity",
    "SolarComparisonCell",
    "SolarComparisonOutput",
    "SolarComparisons",
    "SolarHighlight",
    "_build_compare_user_prompt",
    "run_comparing",
]

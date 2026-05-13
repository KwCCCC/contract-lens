from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.domain.constants import DIMENSION_META, RISK_CRITICAL_KEYS
from app.upstage.chat import chat, json_mode_response_format

logger = logging.getLogger(__name__)

DimensionKey = str

DIMENSION_KEYS_TUPLE: tuple[str, ...] = tuple(DIMENSION_META)


@dataclass(frozen=True)
class ExtractedClause:
    id: str
    clause_text: str
    clause_order: int
    page: int


@dataclass(frozen=True)
class ClassifiedClause:
    clause: ExtractedClause
    dimension_keys: list[DimensionKey]


class NoClausesError(Exception):
    error_code = "analysis_no_clauses"


def filter_to_cards(classified: list[ClassifiedClause]) -> list[ClassifiedClause]:
    cards = [c for c in classified if c.dimension_keys]
    if not cards:
        raise NoClausesError(
            "근로계약서 조항을 인식하지 못했습니다. 다른 파일을 업로드해주세요."
        )
    return cards


class ClassifyInputClause(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    clause_text: str
    clause_order: int
    page: int


class ClassifyOutputClause(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    dimension_keys_raw: list[str] = Field(default_factory=list)

    def normalized(self) -> tuple[list[DimensionKey], list[str]]:
        valid: list[DimensionKey] = []
        dropped: list[str] = []
        for k in self.dimension_keys_raw:
            if k in DIMENSION_KEYS_TUPLE:
                valid.append(k)
            else:
                dropped.append(k)
        return valid, dropped


class ClassifyOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clauses: list[ClassifyOutputClause]


def parse_classify_output(response: dict[str, Any]) -> dict[str, list[DimensionKey]]:
    parsed = ClassifyOutput.model_validate(response)
    by_id: dict[str, list[DimensionKey]] = {}
    for c in parsed.clauses:
        valid, dropped = c.normalized()
        if dropped:
            logger.warning(
                "solar dim_classify hallucinated keys dropped",
                extra={"clause_id": c.id, "dropped": dropped, "kept": valid},
            )
        by_id[c.id] = valid
    return by_id


def _build_system_prompt() -> str:
    dim_lines: list[str] = []
    for key, meta in DIMENSION_META.items():
        marker = " (risk-critical)" if meta["risk_critical"] else ""
        dim_lines.append(f"- {key} = {meta['label_ko']}{marker}")
    risk_keywords = "위약금·손해배상·해고예고·경업금지·동종업계"
    return (
        "당신은 한국 근로계약서 조항을 10개의 dimension 중 하나 이상에 매핑하는 분류기입니다.\n"
        "\n"
        "## dimension 목록\n"
        + "\n".join(dim_lines)
        + "\n"
        "\n"
        "## 규칙\n"
        "1. 다중 매핑 허용 — 한 조항이 여러 dimension 에 해당하면 모두 나열한다.\n"
        "2. 매핑되지 않는 사실 기술 조항(근무장소·업무내용 등)은 빈 list 를 반환한다.\n"
        "3. PII placeholder (예: <HOST_0>) 는 원형 그대로 유지하며 해석하지 않는다.\n"
        "4. 출력은 JSON 만, 추론 과정은 노출하지 않는다.\n"
        f"5. risk-critical dimension 우선 매핑 — 조항에 다음 키워드가 등장하면 해당 dimension 을 반드시 매핑한다: {risk_keywords}. "
        "다른 dimension 의 토큰 분포가 더 강하더라도 risk-critical 매핑 누락은 금지한다.\n"
        "\n"
        "## 출력 스키마\n"
        '{"clauses": [{"id": "<clause id>", "dimension_keys_raw": ["<key1>", "<key2>"]}]}\n'
    )


CLASSIFY_SYSTEM_PROMPT = _build_system_prompt()


def _build_classify_user_prompt(clauses: list[ExtractedClause]) -> str:
    items = [
        ClassifyInputClause(
            id=c.id, clause_text=c.clause_text, clause_order=c.clause_order, page=c.page
        ).model_dump()
        for c in clauses
    ]
    return (
        "다음 조항들을 dimension 으로 매핑하고 위 출력 스키마대로만 JSON 으로 응답하세요.\n"
        + json.dumps(items, ensure_ascii=False)
    )


async def classify_dimensions(
    clauses: list[ExtractedClause],
    *,
    seed: int | None = None,
) -> list[ClassifiedClause]:
    if not clauses:
        return []
    response = await chat(
        messages=[
            {"role": "system", "content": CLASSIFY_SYSTEM_PROMPT},
            {"role": "user", "content": _build_classify_user_prompt(clauses)},
        ],
        response_format=json_mode_response_format(),
        seed=seed,
        model="solar-pro2",
        max_tokens=16384,
        stage="classifying",
    )
    payload = json.loads(response.content)
    by_id = parse_classify_output(payload)
    return [
        ClassifiedClause(clause=c, dimension_keys=by_id.get(c.id, []))
        for c in clauses
    ]


__all__ = [
    "CLASSIFY_SYSTEM_PROMPT",
    "DIMENSION_KEYS_TUPLE",
    "RISK_CRITICAL_KEYS",
    "ClassifiedClause",
    "ClassifyInputClause",
    "ClassifyOutput",
    "ClassifyOutputClause",
    "DimensionKey",
    "ExtractedClause",
    "NoClausesError",
    "classify_dimensions",
    "filter_to_cards",
    "parse_classify_output",
]

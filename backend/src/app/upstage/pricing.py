import asyncio
import logging
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from sqlmodel import Session

from app.db import engine
from app.models.cost_event import CostEvent

logger = logging.getLogger(__name__)

_PARSE_PAGE_PRICE = Decimal("0.01")
_EXTRACT_PAGE_PRICE = Decimal("0.04")
_CLASSIFY_CALL_PRICE = Decimal("0.004")
_CHAT_PROMPT_TOKEN_PRICE = Decimal("0.00000015")
_CHAT_COMPLETION_TOKEN_PRICE = Decimal("0.0000006")
_EMBED_PER_1K_PRICE = Decimal("0.0001")


def _price_parse(usage: dict[str, Any]) -> Decimal:
    return Decimal(int(usage.get("pages", 1))) * _PARSE_PAGE_PRICE


def _price_extract(usage: dict[str, Any]) -> Decimal:
    return Decimal(int(usage.get("pages", 1))) * _EXTRACT_PAGE_PRICE


def _price_classify(usage: dict[str, Any]) -> Decimal:
    return Decimal(int(usage.get("calls", 1))) * _CLASSIFY_CALL_PRICE


def _price_chat(usage: dict[str, Any]) -> Decimal:
    prompt = Decimal(int(usage.get("prompt_tokens", 0)))
    completion = Decimal(int(usage.get("completion_tokens", 0)))
    return prompt * _CHAT_PROMPT_TOKEN_PRICE + completion * _CHAT_COMPLETION_TOKEN_PRICE


def _price_embed(usage: dict[str, Any]) -> Decimal:
    tokens = Decimal(int(usage.get("prompt_tokens", 0)))
    return tokens / Decimal(1000) * _EMBED_PER_1K_PRICE


PRICE_TABLE: dict[str, Callable[[dict[str, Any]], Decimal]] = {
    "parse": _price_parse,
    "extract": _price_extract,
    "classify": _price_classify,
    "chat": _price_chat,
    "embed": _price_embed,
}


def _price(api: str, usage: dict[str, Any]) -> Decimal:
    pricer = PRICE_TABLE.get(api)
    if pricer is None:
        raise ValueError(f"unknown api: {api}")
    return pricer(usage)


def _extract_usage(api: str, response: dict[str, Any]) -> dict[str, Any]:
    if api == "parse":
        pages = response.get("pages", [])
        return {"pages": len(pages) if isinstance(pages, list) else 1}
    if api == "extract":
        pages = response.get("pages")
        if isinstance(pages, int):
            return {"pages": pages}
        if isinstance(pages, list):
            return {"pages": len(pages)}
        return {"pages": 1}
    if api == "classify":
        return {"calls": 1}
    if api == "chat":
        usage = response.get("usage", {}) or {}
        return dict(usage)
    if api == "embed":
        usage = response.get("usage", {}) or {}
        return {"prompt_tokens": int(usage.get("prompt_tokens", 0))}
    raise ValueError(f"unknown api: {api}")


async def record_cost(
    api: str,
    *,
    stage: str,
    response_json: dict[str, Any],
    latency_ms: int,
    mode: str = "live",
    job_id: str | None = None,
    model: str = "",
) -> None:
    try:
        usage = _extract_usage(api, response_json)
        cost = _price(api, usage)
        await insert_cost_event(
            {
                "api": api,
                "stage": stage,
                "mode": mode,
                "job_id": job_id,
                "model": model,
                "input_tokens": int(usage.get("prompt_tokens", 0)),
                "output_tokens": int(usage.get("completion_tokens", 0)),
                "cost_usd": float(cost),
                "latency_ms": latency_ms,
            }
        )
    except Exception as e:
        logger.warning("cost record failed: %s", e)


async def insert_cost_event(event: dict[str, Any]) -> None:
    def _do() -> None:
        with Session(engine) as session:
            session.add(
                CostEvent(
                    job_id=event.get("job_id"),
                    stage=str(event["stage"]),
                    mode=str(event["mode"]),
                    api=str(event["api"]),
                    model=str(event.get("model", "")),
                    input_tokens=int(event.get("input_tokens", 0)),
                    output_tokens=int(event.get("output_tokens", 0)),
                    cost_usd=float(event["cost_usd"]),
                    latency_ms=int(event.get("latency_ms", 0)),
                )
            )
            session.commit()

    try:
        await asyncio.to_thread(_do)
    except Exception as e:
        logger.warning("cost_event insert failed: %s", e)

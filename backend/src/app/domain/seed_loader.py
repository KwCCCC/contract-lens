import json
from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.domain.seed_schemas import (
    CaseSeed,
    SeedValidationError,
    StandardSeed,
    StatSeed,
)


def _load_rows[Row: BaseModel](path: Path, model: type[Row]) -> list[Row]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SeedValidationError(f"JSON 파싱 실패: {path}: {exc}") from exc
    except OSError as exc:
        raise SeedValidationError(f"seed 파일 읽기 실패: {path}: {exc}") from exc

    if not isinstance(raw, list):
        raise SeedValidationError(f"seed 파일은 list 여야 합니다: {path}")
    if not raw:
        raise SeedValidationError(f"seed 파일이 비어 있습니다: {path}")

    rows: list[Row] = []
    seen_ids: set[str] = set()
    for i, item in enumerate(raw):
        try:
            row = model.model_validate(item)
        except SeedValidationError:
            raise
        except ValidationError as exc:
            cause = exc.errors()[0].get("ctx", {}).get("error") if exc.errors() else None
            if isinstance(cause, SeedValidationError):
                raise cause from exc
            raise SeedValidationError(
                f"row {i} 검증 실패 ({model.__name__}): {exc}"
            ) from exc

        row_id: str = row.id  # type: ignore[attr-defined]
        if row_id in seen_ids:
            raise SeedValidationError(f"duplicate id: {row_id}")
        seen_ids.add(row_id)
        rows.append(row)
    return rows


def load_standards(path: Path) -> list[StandardSeed]:
    return _load_rows(path, StandardSeed)


def load_cases(path: Path) -> list[CaseSeed]:
    return _load_rows(path, CaseSeed)


def load_stats(path: Path) -> list[StatSeed]:
    return _load_rows(path, StatSeed)

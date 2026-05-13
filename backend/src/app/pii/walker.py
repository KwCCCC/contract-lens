import re
from typing import Any

_PLACEHOLDER_RE = re.compile(r"<[A-Z_]+_\d+>")


def _restore_text(text: str, mapping: dict[str, str]) -> str:
    return _PLACEHOLDER_RE.sub(lambda m: mapping.get(m.group(0), m.group(0)), text)


def _walk(value: Any, mapping: dict[str, str]) -> Any:
    if isinstance(value, str):
        return _restore_text(value, mapping)
    if isinstance(value, list):
        return [_walk(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: _walk(val, mapping) for key, val in value.items()}
    return value


def restore_for_live(clean_report: dict[str, Any], parties: dict[str, str]) -> dict[str, Any]:
    if not parties:
        return dict(clean_report)
    result = _walk(clean_report, parties)
    assert isinstance(result, dict)
    return result

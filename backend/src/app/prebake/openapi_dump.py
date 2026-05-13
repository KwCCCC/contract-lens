from __future__ import annotations

import json
import sys
from pathlib import Path

from pydantic import TypeAdapter

from app.main import create_app
from app.sse.events import SseEvent


def _dump_json(data: object, path: Path) -> None:
    path.write_text(
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    try:
        app = create_app()
        openapi_spec = app.openapi()
        sse_schema = TypeAdapter(SseEvent).json_schema(by_alias=True)
    except Exception as exc:
        print(f"openapi_dump: failed to build schemas: {exc!r}", file=sys.stderr)
        return 1

    cwd = Path.cwd()
    _dump_json(openapi_spec, cwd / "openapi.json")
    _dump_json(sse_schema, cwd / "sse_schema.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

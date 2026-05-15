"""mock 혼합 상태인 시드 JSON 을 _mock/ 디렉토리로 백업하고 실 *.json 을 빈 array 로 reset.

사용자 명령 시에만 1회 실행 (자동 백업 없음).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

FILES: tuple[tuple[str, str], ...] = (
    ("precedents.json", "precedents.mock.json"),
    ("stat.json", "stat.mock.json"),
    ("standard.json", "standard.mock.json"),
)


def backup_seeds(seed_dir: Path) -> dict[str, int]:
    """seed_dir 안의 *.json 을 _mock/*.mock.json 으로 이전하고 *.json 은 [] 로 reset.

    Returns:
        자료별 백업된 row 수.

    Raises:
        FileExistsError: _mock/ 이미 존재 (덮어쓰기 방지).
        FileNotFoundError: 대상 *.json 누락.
    """
    mock_dir = seed_dir / "_mock"
    if mock_dir.exists():
        raise FileExistsError(f"{mock_dir} 가 이미 존재. 백업은 1회만 실행 가능")

    mock_dir.mkdir()

    counts: dict[str, int] = {}
    for src_name, dst_name in FILES:
        src = seed_dir / src_name
        if not src.exists():
            raise FileNotFoundError(f"{src} 없음")
        rows: Any = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError(f"{src} 가 JSON array 가 아님")
        (mock_dir / dst_name).write_text(
            json.dumps(rows, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        src.write_text("[]\n", encoding="utf-8")
        kind = src_name.replace(".json", "")
        counts[kind] = len(rows)

    _write_readme(mock_dir, counts)
    return counts


def _write_readme(mock_dir: Path, counts: dict[str, int]) -> None:
    timestamp = datetime.now(UTC).isoformat()
    content = f"""# 시드 mock 백업 ({timestamp})

`backend/seed/*.json` 가 mock 합성 row 와 섞여 있던 상태의 스냅샷.

## 백업 시점 row 수

| 파일 | row 수 |
|---|---|
| precedents.mock.json | {counts['precedents']} |
| stat.mock.json | {counts['stat']} |
| standard.mock.json | {counts['standard']} |

## mock row 식별 방법

- `standard.mock.json`: `id` 또는 `base_id` 에 `-mock-` infix 포함 (예: `std-labor_fixed_term-wage-mock-002`)
- `precedents.mock.json` / `stat.mock.json`: 명시적 mock 마커 없음. README §2 시드 가이드와 git history 참조

## 복원 방법

```bash
# 실 *.json 덮어쓰기 (모든 진행 사항 폐기)
cp backend/seed/_mock/precedents.mock.json backend/seed/precedents.json
cp backend/seed/_mock/stat.mock.json backend/seed/stat.json
cp backend/seed/_mock/standard.mock.json backend/seed/standard.json
```

## 본 디렉토리는

- gitignore 대상 아님 (commit 대상)
- indexer / fetch 스크립트가 source 로 사용하지 않음 (실 *.json 만 사용)
- 시연 후 보존 또는 삭제는 별도 결정
"""
    (mock_dir / "README.md").write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(prog="backup_mock")
    parser.add_argument(
        "--seed-dir",
        type=Path,
        default=Path("backend/seed"),
        help="시드 디렉토리 (기본 backend/seed)",
    )
    args = parser.parse_args()

    try:
        counts = backup_seeds(args.seed_dir)
    except (FileExistsError, FileNotFoundError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"backup OK: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# 시드 실데이터 수집 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** mock 혼합된 `backend/seed/{precedents,stat,standard}.json` 을 백업하고 실데이터만으로 재구성한다.

**Architecture:** 1) 사용자 트리거 백업 → `_mock/*.mock.json`, 2) `scripts/seed_collect/` 의 fetch 스크립트 + Claude sub-agent 병렬 수집, 3) 별도 검수 sub-agent 가 source 재 fetch 대조, 4) `verify_seed.py` 8룰 자동 게이트 + 사람 spot-check, 5) `init-db.sh` 재실행 → Chroma + SQLite 재빌드, 6) 4 PDF dry-run 회귀.

**Tech Stack:** Python 3.12 / Pydantic (기존 `seed_schemas.py` 재사용) / httpx (기존 `check_url_liveness.py`) / 법제처 LawSearch OpenAPI (key `upstage_hack_0512`) / Claude `Agent` tool (sub-agent dispatch) / pytest + ruff + mypy --strict.

**Spec:** `docs/superpowers/specs/2026-05-15-real-seed-collection-design.md`

---

## File Structure

**신규 디렉토리·파일**:
```
scripts/seed_collect/
├── __init__.py
├── backup_mock.py            — 1회성 백업 (사용자 명령 시)
├── verify_seed.py            — 8룰 자동 검수 게이트
├── fetch_stats.py            — 가용 6 dim dataset URL → row JSON
├── fetch_standards.py        — 고용노동부 4종 표준양식 fetch
└── PROMPTS.md                — sub-agent 디스패치 prompt 템플릿

backend/seed/_mock/
├── README.md                 — 백업 메타 (시점·복원·mock 식별)
├── precedents.mock.json
├── stat.mock.json
└── standard.mock.json

backend/tests/scripts/
├── test_backup_mock.py
└── test_verify_seed.py

docs/seed-collection-report.md
```

**수정**:
```
scripts/fetch_precedents.py                       — DIMENSION_KEYWORDS dim당 ≥3 keyword 확장
backend/src/app/domain/seed_schemas.py            — ContractTypeLiteral 4종 추가
backend/seed/{precedents,stat,standard}.json      — 백업 후 reset → 수집 후 채움
```

**역할 분리 원칙**: 수집 sub-agent ≠ 검수 sub-agent (confirmation bias 방지). 메인 세션이 controller.

---

## Task 1: 디렉토리 스켈레톤 + ContractTypeLiteral 확장

**Files:**
- Create: `scripts/seed_collect/__init__.py`
- Modify: `backend/src/app/domain/seed_schemas.py:43`
- Test: `backend/tests/test_models.py` (기존 파일에 추가)

- [ ] **Step 1: 디렉토리 + 빈 __init__.py 생성**

```bash
mkdir -p scripts/seed_collect
: > scripts/seed_collect/__init__.py
```

- [ ] **Step 2: 기존 ContractTypeLiteral 확인**

```bash
grep -n "ContractTypeLiteral" backend/src/app/domain/seed_schemas.py
```
Expected: `43:ContractTypeLiteral = Literal["labor_regular", "labor_fixed_term", "labor_part_time"]`

- [ ] **Step 3: 실패하는 테스트 작성**

Edit `backend/tests/test_models.py` — 파일 끝에 추가:
```python
from app.domain.seed_schemas import StandardSeed, ContractTypeLiteral, SeedValidationError


def test_standard_seed_accepts_foreign_worker_type():
    row = StandardSeed(
        id="std-labor_foreign_worker-wage-001",
        base_id="std-labor_foreign_worker-wage",
        contract_type="labor_foreign_worker",
        dimension_keys=["wage_weekly_rest"],
        title="외국인근로자 임금",
        text="사용자는 외국인근로자에게...",
        source="https://www.moel.go.kr/some/path",
    )
    assert row.contract_type == "labor_foreign_worker"


def test_standard_seed_accepts_construction_daily_type():
    row = StandardSeed(
        id="std-labor_construction_daily-wage-001",
        base_id="std-labor_construction_daily-wage",
        contract_type="labor_construction_daily",
        dimension_keys=["wage_weekly_rest"],
        title="건설일용근로자 임금",
        text="...",
        source="https://www.moel.go.kr/x",
    )
    assert row.contract_type == "labor_construction_daily"


def test_standard_seed_accepts_minor_and_simple_labor():
    for ct in ("labor_minor", "labor_simple_labor"):
        row = StandardSeed(
            id=f"std-{ct}-wage-001",
            base_id=f"std-{ct}-wage",
            contract_type=ct,
            dimension_keys=["wage_weekly_rest"],
            title="t",
            text="x",
            source="https://www.moel.go.kr/x",
        )
        assert row.contract_type == ct
```

- [ ] **Step 4: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/test_models.py -v -k "foreign_worker or construction_daily or minor"
```
Expected: FAIL — `Input should be 'labor_regular', 'labor_fixed_term' or 'labor_part_time'`

- [ ] **Step 5: ContractTypeLiteral 확장**

Edit `backend/src/app/domain/seed_schemas.py:43`:
```python
ContractTypeLiteral = Literal[
    "labor_regular",
    "labor_fixed_term",
    "labor_part_time",
    "labor_foreign_worker",
    "labor_construction_daily",
    "labor_minor",
    "labor_simple_labor",
]
```

- [ ] **Step 6: 테스트 통과 확인**

```bash
cd backend && uv run pytest tests/test_models.py -v -k "foreign_worker or construction_daily or minor"
```
Expected: 4 PASS

- [ ] **Step 7: 기존 테스트 회귀 확인**

```bash
cd backend && uv run pytest tests/test_models.py -v
```
Expected: 모든 기존 test 도 PASS (기존 3종 contract_type 동작 보존)

---

## Task 2: verify_seed.py — 8룰 자동 검수 게이트 (TDD)

**Files:**
- Create: `scripts/seed_collect/verify_seed.py`
- Create: `backend/tests/scripts/test_verify_seed.py`

**자동 검수 8룰** (spec §7.1):
1. 필수 필드 NOT NULL (Pydantic schema 재사용)
2. source URL host suffix `.go.kr` / `.or.kr` (Pydantic 안에 이미)
3. source URL liveness — HTTP 200 (`check_urls` 재사용)
4. dimension_key 화이트리스트 (Pydantic 안에 이미)
5. id 형식 정규식
6. id 중복 금지 (자료 내 unique)
7. dedupe 튜플 키
8. dim별 floor — 판례 ≥1, stat 가용 6 dim 각 ≥3, 전체 dim 합산 ≥3

- [ ] **Step 1: 실패하는 테스트 작성 — id 형식 검사**

Create `backend/tests/scripts/test_verify_seed.py`:
```python
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.seed_collect.verify_seed import (
    verify_id_formats,
    verify_dedupe,
    verify_dim_floor,
    VerifyResult,
)


def test_verify_id_format_precedents_pass():
    rows = [{"id": "case_616255", "dimension_key": "dismissal"}]
    result = verify_id_formats(rows, kind="precedents")
    assert result.ok
    assert result.rejected == []


def test_verify_id_format_precedents_fail():
    rows = [{"id": "wrong-format", "dimension_key": "dismissal"}]
    result = verify_id_formats(rows, kind="precedents")
    assert not result.ok
    assert result.rejected[0]["reason"] == "id format mismatch (expected ^case_\\d+$)"


def test_verify_id_format_stat_pass():
    rows = [{"id": "stat-dismissal_arrears-2025"}]
    result = verify_id_formats(rows, kind="stat")
    assert result.ok


def test_verify_id_format_standard_pass():
    rows = [{"id": "std-labor_regular-wage-001"}]
    result = verify_id_formats(rows, kind="standard")
    assert result.ok


def test_verify_dedupe_precedents_by_case_no():
    rows = [
        {"id": "case_1", "case_no": "2024나1234"},
        {"id": "case_2", "case_no": "2024나1234"},
    ]
    result = verify_dedupe(rows, kind="precedents")
    assert not result.ok
    assert len(result.rejected) == 1


def test_verify_dim_floor_precedents():
    rows = [
        {"id": "case_1", "dimension_key": "dismissal"},
        {"id": "case_2", "dimension_key": "wage_weekly_rest"},
    ]
    result = verify_dim_floor(rows, kind="precedents")
    assert not result.ok
    missing = {d["dim"] for d in result.failures}
    assert "annual_leave" in missing
    assert "probation" in missing


def test_verify_dim_floor_stat_excludes_absent_dims():
    rows = [
        {"id": f"stat-wage_weekly_rest-202{i}", "dimension_key": "wage_weekly_rest", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-annual_leave-202{i}", "dimension_key": "annual_leave", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-contract_period-202{i}", "dimension_key": "contract_period", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-social_insurance-202{i}", "dimension_key": "social_insurance", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-severance_pay-202{i}", "dimension_key": "severance_pay", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-dismissal-202{i}", "dimension_key": "dismissal", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    result = verify_dim_floor(rows, kind="stat")
    assert result.ok, result.failures
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_verify_seed.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.seed_collect.verify_seed'`

- [ ] **Step 3: verify_seed.py 코어 함수 작성**

Create `scripts/seed_collect/verify_seed.py`:
```python
"""시드 자료 자동 검수 게이트.

Pydantic schema (backend/src/app/domain/seed_schemas.py) 가 처리하는 검사:
- 필수 필드 NOT NULL
- source URL host suffix
- dimension_key 화이트리스트

본 모듈이 추가로 처리하는 검사:
- id 형식 정규식
- id 중복
- dedupe 튜플
- dim별 floor
- URL liveness (별도 함수, 네트워크 필요)
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Literal

Kind = Literal["precedents", "stat", "standard"]

ID_PATTERNS: dict[Kind, re.Pattern[str]] = {
    "precedents": re.compile(r"^case_\d+$"),
    "stat": re.compile(r"^stat-[a-z_]+-\d{4}$"),
    "standard": re.compile(r"^std-[a-z_]+-[a-z_]+-\d{3}$"),
}

ALL_DIMS: tuple[str, ...] = (
    "wage_weekly_rest", "annual_leave", "probation",
    "penalty_predetermined", "dismissal", "contract_period",
    "non_compete", "overtime_premium", "social_insurance",
    "severance_pay",
)

STAT_ABSENT_DIMS: frozenset[str] = frozenset({
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
})


@dataclass
class VerifyResult:
    ok: bool
    rejected: list[dict[str, Any]] = field(default_factory=list)
    failures: list[dict[str, Any]] = field(default_factory=list)


def verify_id_formats(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    pattern = ID_PATTERNS[kind]
    rejected: list[dict[str, Any]] = []
    for r in rows:
        if not pattern.match(r["id"]):
            rejected.append({
                "row": r,
                "reason": f"id format mismatch (expected {pattern.pattern})",
            })
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_dedupe(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    seen: dict[tuple[Any, ...], dict[str, Any]] = {}
    rejected: list[dict[str, Any]] = []
    for r in rows:
        if kind == "precedents":
            key = ("case_no", r.get("case_no"))
        elif kind == "stat":
            key = (
                r.get("dimension_key"),
                r.get("industry"),
                r.get("year"),
                r.get("source"),
            )
        else:
            key = (r.get("contract_type"), r.get("base_id"))
        if key in seen:
            rejected.append({"row": r, "reason": f"dedupe collision: {key}"})
        else:
            seen[key] = r
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_dim_floor(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    counts: Counter[str] = Counter()
    for r in rows:
        if kind == "standard":
            for d in r.get("dimension_keys", []):
                counts[d] += 1
        else:
            counts[r["dimension_key"]] += 1

    failures: list[dict[str, Any]] = []
    for dim in ALL_DIMS:
        if kind == "precedents":
            if counts[dim] < 1:
                failures.append({"dim": dim, "have": counts[dim], "need": 1, "kind": kind})
        elif kind == "stat":
            if dim in STAT_ABSENT_DIMS:
                continue
            if counts[dim] < 3:
                failures.append({"dim": dim, "have": counts[dim], "need": 3, "kind": kind})
        # standard 는 dim 보강 목적 아님 — 자체 floor 없음

    return VerifyResult(ok=not failures, failures=failures)


def verify_id_unique(rows: list[dict[str, Any]]) -> VerifyResult:
    counts = Counter(r["id"] for r in rows)
    rejected = [
        {"row": r, "reason": f"duplicate id: {r['id']}"}
        for r in rows if counts[r["id"]] > 1
    ]
    return VerifyResult(ok=not rejected, rejected=rejected)
```

- [ ] **Step 4: 테스트 통과 확인**

```bash
cd backend && uv run pytest tests/scripts/test_verify_seed.py -v
```
Expected: 7 PASS

- [ ] **Step 5: URL liveness 통합 함수 추가**

Append to `scripts/seed_collect/verify_seed.py`:
```python
def verify_url_liveness(rows: list[dict[str, Any]]) -> VerifyResult:
    """모든 row 의 source URL HTTP HEAD/GET 검사.

    backend/scripts/check_url_liveness.py 의 check_urls 재사용.
    네트워크 필요. CI 에서 skip 대상.
    """
    try:
        from backend.scripts.check_url_liveness import check_urls
    except ImportError:
        # PYTHONPATH=backend 일 때
        from scripts.check_url_liveness import check_urls  # type: ignore[no-redef]

    urls = list({r["source"] for r in rows})
    results = check_urls(urls)
    dead = {r["url"] for r in results if not r["ok"]}
    rejected = [
        {"row": r, "reason": f"source URL dead: {r['source']}"}
        for r in rows if r["source"] in dead
    ]
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_pydantic(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    """Pydantic schema 검증 (필수 필드, URL suffix, dim 키)."""
    try:
        from backend.src.app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed, SeedValidationError
    except ImportError:
        from app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed, SeedValidationError  # type: ignore[no-redef]
    from pydantic import ValidationError

    model = {"precedents": CaseSeed, "stat": StatSeed, "standard": StandardSeed}[kind]
    rejected: list[dict[str, Any]] = []
    for r in rows:
        try:
            model.model_validate(r)
        except (ValidationError, SeedValidationError) as exc:
            rejected.append({"row": r, "reason": f"schema fail: {exc}"})
    return VerifyResult(ok=not rejected, rejected=rejected)
```

- [ ] **Step 6: 메인 CLI 추가**

Append to `scripts/seed_collect/verify_seed.py`:
```python
def run_all(
    rows: list[dict[str, Any]],
    *,
    kind: Kind,
    check_liveness: bool = False,
) -> dict[str, VerifyResult]:
    return {
        "pydantic": verify_pydantic(rows, kind=kind),
        "id_format": verify_id_formats(rows, kind=kind),
        "id_unique": verify_id_unique(rows),
        "dedupe": verify_dedupe(rows, kind=kind),
        "dim_floor": verify_dim_floor(rows, kind=kind),
        **({"liveness": verify_url_liveness(rows)} if check_liveness else {}),
    }


def main() -> int:
    import argparse
    import json
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(prog="verify_seed")
    parser.add_argument("file", type=Path, help="자료 JSON 경로")
    parser.add_argument("--kind", choices=["precedents", "stat", "standard"], required=True)
    parser.add_argument("--liveness", action="store_true", help="URL liveness 검사 (네트워크 필요)")
    args = parser.parse_args()

    rows = json.loads(args.file.read_text(encoding="utf-8"))
    results = run_all(rows, kind=args.kind, check_liveness=args.liveness)

    failed: list[str] = []
    for name, res in results.items():
        if not res.ok:
            failed.append(name)
            print(f"[FAIL] {name}: {len(res.rejected) + len(res.failures)} issue(s)", file=sys.stderr)
            for item in (res.rejected[:5] + res.failures[:5]):
                print(f"  - {item}", file=sys.stderr)
    if failed:
        print(f"\nFAILED checks: {failed}", file=sys.stderr)
        return 1
    print(f"all checks PASS ({args.kind}, {len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 7: 전체 테스트 통과 확인**

```bash
cd backend && uv run pytest tests/scripts/test_verify_seed.py -v
```
Expected: 7 PASS

- [ ] **Step 8: lint + type check**

```bash
cd backend && uv run ruff check ../scripts/seed_collect/ && uv run mypy --strict ../scripts/seed_collect/verify_seed.py
```
Expected: 0 errors

---

## Task 3: backup_mock.py — 백업 스크립트 (TDD)

**Files:**
- Create: `scripts/seed_collect/backup_mock.py`
- Create: `backend/tests/scripts/test_backup_mock.py`

- [ ] **Step 1: 실패하는 테스트 작성**

Create `backend/tests/scripts/test_backup_mock.py`:
```python
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.seed_collect.backup_mock import backup_seeds


def test_backup_moves_files_to_mock_dir(tmp_path: Path) -> None:
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    (seed_dir / "precedents.json").write_text('[{"id":"case_1"}]', encoding="utf-8")
    (seed_dir / "stat.json").write_text('[{"id":"stat-x-2025"}]', encoding="utf-8")
    (seed_dir / "standard.json").write_text('[{"id":"std-x-y-001"}]', encoding="utf-8")

    result = backup_seeds(seed_dir)

    mock_dir = seed_dir / "_mock"
    assert mock_dir.exists()
    assert json.loads((mock_dir / "precedents.mock.json").read_text("utf-8")) == [{"id": "case_1"}]
    assert json.loads((mock_dir / "stat.mock.json").read_text("utf-8")) == [{"id": "stat-x-2025"}]
    assert json.loads((mock_dir / "standard.mock.json").read_text("utf-8")) == [{"id": "std-x-y-001"}]
    assert (mock_dir / "README.md").exists()

    assert json.loads((seed_dir / "precedents.json").read_text("utf-8")) == []
    assert json.loads((seed_dir / "stat.json").read_text("utf-8")) == []
    assert json.loads((seed_dir / "standard.json").read_text("utf-8")) == []

    assert result["precedents"] == 1
    assert result["stat"] == 1
    assert result["standard"] == 1


def test_backup_refuses_if_mock_dir_already_exists(tmp_path: Path) -> None:
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    (seed_dir / "_mock").mkdir()
    (seed_dir / "precedents.json").write_text("[]", "utf-8")
    (seed_dir / "stat.json").write_text("[]", "utf-8")
    (seed_dir / "standard.json").write_text("[]", "utf-8")

    with pytest.raises(FileExistsError):
        backup_seeds(seed_dir)
```

- [ ] **Step 2: 테스트 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_backup_mock.py -v
```
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: backup_mock.py 구현**

Create `scripts/seed_collect/backup_mock.py`:
```python
"""mock 혼합 상태인 시드 JSON 을 _mock/ 디렉토리로 백업하고 실 *.json 을 빈 array 로 reset.

사용자 명령 시에만 1회 실행 (자동 백업 없음).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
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
        rows = json.loads(src.read_text(encoding="utf-8"))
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
    timestamp = datetime.now(timezone.utc).isoformat()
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
    import argparse
    import sys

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
```

- [ ] **Step 4: 테스트 통과 확인**

```bash
cd backend && uv run pytest tests/scripts/test_backup_mock.py -v
```
Expected: 2 PASS

- [ ] **Step 5: lint + type check**

```bash
cd backend && uv run ruff check ../scripts/seed_collect/backup_mock.py && uv run mypy --strict ../scripts/seed_collect/backup_mock.py
```
Expected: 0 errors

---

## Task 4: 사용자 백업 트리거 (operational)

**Files:** 없음 (운영 단계)

**전제**: 사용자가 "백업해줘" 명령. 자동 실행 금지.

- [ ] **Step 1: 사용자 명령 대기**

사용자 메시지가 "백업해줘" 또는 동등한 trigger 일 때만 다음 step 진행.

- [ ] **Step 2: 백업 실행**

```bash
cd /mnt/c/Users/TaeHyounKim/Documents/HACKERTON/upstage2026/contract-lens
PYTHONPATH=backend uv run --directory backend python -m scripts.seed_collect.backup_mock --seed-dir backend/seed
```

Expected:
- exit 0
- stdout: `backup OK: {'precedents': 121, 'stat': 84, 'standard': 30}`
- `backend/seed/_mock/` 디렉토리 생성, 4 파일 (3 *.mock.json + README.md)
- `backend/seed/{precedents,stat,standard}.json` 내용이 `[]\n`

- [ ] **Step 3: 백업 결과 검증**

```bash
ls backend/seed/_mock/
wc -l backend/seed/*.json
python3 -c "import json; [print(f, len(json.load(open(f'backend/seed/_mock/{f}.mock.json')))) for f in ['precedents','stat','standard']]"
```

Expected:
- `_mock/` 에 4 파일
- 실 *.json 각 1줄
- mock *.json row 수 = 백업 전 (precedents 121 / stat 84 / standard 30)

- [ ] **Step 4: commit**

```bash
git add backend/seed/_mock/ backend/seed/precedents.json backend/seed/stat.json backend/seed/standard.json
git commit -m "chore(seed): mock 백업 → backend/seed/_mock/, 실 *.json reset"
```

---

## Task 5: fetch_precedents.py — DIMENSION_KEYWORDS 확장

**Files:**
- Modify: `scripts/fetch_precedents.py:24-35`

**목적**: 현 dim당 1-2 keyword → dim당 ≥3 keyword. per-keyword default ≥5.

- [ ] **Step 1: 현 키워드 확인**

```bash
grep -A 15 "^DIMENSION_KEYWORDS" scripts/fetch_precedents.py
```

- [ ] **Step 2: keyword 그리드 확장**

Edit `scripts/fetch_precedents.py` — `DIMENSION_KEYWORDS` dict 교체:
```python
DIMENSION_KEYWORDS: dict[str, list[str]] = {
    "penalty_predetermined": [
        "근로기준법 제20조",
        "위약 예정",
        "손해배상 예정 무효",
    ],
    "dismissal": [
        "근로기준법 제26조 해고예고",
        "부당해고 구제",
        "통상해고 정당사유",
        "해고예고수당 미지급",
    ],
    "non_compete": [
        "근로자 경업금지",
        "퇴직 후 경업금지",
        "전직금지 약정 효력",
    ],
    "probation": [
        "수습근로자 최저임금",
        "수습기간 임금 감액",
        "수습평가 해고",
    ],
    "annual_leave": [
        "근로기준법 제60조 연차",
        "연차휴가 미사용 수당",
        "연차 사용촉진",
    ],
    "wage_weekly_rest": [
        "최저임금법 위반",
        "근로기준법 제55조 주휴",
        "통상임금 산정",
    ],
    "contract_period": [
        "기간제 및 단시간근로자 갱신",
        "갱신기대권",
        "기간제 무기계약 전환",
    ],
    "overtime_premium": [
        "근로기준법 제56조 가산임금",
        "연장근로 가산수당",
        "포괄임금제 가산수당",
    ],
    "social_insurance": [
        "근로자 4대보험 가입",
        "고용보험 사업주 신고",
        "산재보험 적용 제외",
    ],
    "severance_pay": [
        "근로자퇴직급여 보장법 미지급",
        "퇴직금 산정 평균임금",
        "퇴직연금 미가입",
    ],
}
```

- [ ] **Step 3: per-keyword 기본값 5로 변경**

Edit `scripts/fetch_precedents.py` — argparse 의 `--per-keyword` 기본값:
```bash
grep -n "per-keyword" scripts/fetch_precedents.py
```

해당 라인의 `default=3` → `default=5` 로 수정.

- [ ] **Step 4: dry-run (API 호출 없이 keyword 수 확인)**

```bash
python3 -c "
from scripts.fetch_precedents import DIMENSION_KEYWORDS
for d, kws in DIMENSION_KEYWORDS.items():
    assert len(kws) >= 3, f'{d} keyword count {len(kws)}'
print('all dims have >=3 keywords')
"
```

Expected: `all dims have >=3 keywords`

- [ ] **Step 5: commit**

```bash
git add scripts/fetch_precedents.py
git commit -m "feat(fetch_precedents): dim당 키워드 ≥3 확장 + per-keyword 기본 5"
```

---

## Task 6: fetch_stats.py — 통계 dataset URL → row JSON

**Files:**
- Create: `scripts/seed_collect/fetch_stats.py`

**역할**: 가용 6 dim 의 dataset URL 매핑 + Claude sub-agent 가 사용할 dataset 메타 리스트 dump. 실제 수치 추출은 sub-agent 가 WebFetch 로 수행 (이 스크립트는 dataset 카탈로그 제공).

- [ ] **Step 1: 스크립트 작성**

Create `scripts/seed_collect/fetch_stats.py`:
```python
"""통계 수집 — 가용 6 dim 의 dataset URL 카탈로그.

본 스크립트는 dataset 메타 (URL·dim·dataset 이름) 만 제공.
실제 수치 추출은 Claude sub-agent 가 WebFetch 로 수행 (PROMPTS.md 참조).

사용:
    python -m scripts.seed_collect.fetch_stats > backend/seed/_raw/stat_catalog.json
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass


@dataclass
class StatDataset:
    dimension_key: str
    name: str
    url: str
    note: str = ""


CATALOG: tuple[StatDataset, ...] = (
    StatDataset(
        dimension_key="wage_weekly_rest",
        name="고용형태별근로실태조사",
        url="https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1295",
    ),
    StatDataset(
        dimension_key="wage_weekly_rest",
        name="최저임금 결정 고시",
        url="https://www.moel.go.kr/policy/policyinfo/wage/list2.do",
    ),
    StatDataset(
        dimension_key="wage_weekly_rest",
        name="시간당 임금 (KOSIS)",
        url="https://kosis.go.kr/statHtml/statHtml.do?orgId=118&tblId=DT_118N_PAY42",
    ),
    StatDataset(
        dimension_key="annual_leave",
        name="근로자휴가조사",
        url="https://www.mcst.go.kr/site/s_policy/dept/deptView.jsp?pSeq=2061&pDataCD=0417000000&pType=02",
    ),
    StatDataset(
        dimension_key="annual_leave",
        name="근로자휴가조사 (KOSIS)",
        url="https://kosis.go.kr/statHtml/statHtml.do?orgId=113&tblId=DT_113_STBL_1023931",
    ),
    StatDataset(
        dimension_key="contract_period",
        name="사업체기간제근로자현황조사",
        url="https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1296",
    ),
    StatDataset(
        dimension_key="contract_period",
        name="경제활동인구조사 부가조사 (KOSIS)",
        url="https://kosis.go.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES4S03",
    ),
    StatDataset(
        dimension_key="social_insurance",
        name="고용보험 피보험자",
        url="https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1506",
    ),
    StatDataset(
        dimension_key="social_insurance",
        name="국민연금 가입자 (NPS)",
        url="https://www.nps.or.kr/jsppage/info/easy/easy_04_01.jsp",
    ),
    StatDataset(
        dimension_key="social_insurance",
        name="건강보험 가입자",
        url="https://www.nhis.or.kr/nhis/together/wbhaea01700m01.do",
    ),
    StatDataset(
        dimension_key="severance_pay",
        name="퇴직연금 도입현황",
        url="https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1769",
    ),
    StatDataset(
        dimension_key="severance_pay",
        name="임금체불 통계 (퇴직금 포함)",
        url="https://labor.moel.go.kr/arrstat/arrstat_list.do",
    ),
    StatDataset(
        dimension_key="dismissal",
        name="임금체불 + 부당해고 구제신청",
        url="https://labor.moel.go.kr/arrstat/arrstat_list.do",
    ),
    StatDataset(
        dimension_key="dismissal",
        name="중앙노동위원회 사건처리현황",
        url="https://www.nlrc.go.kr/nlrc/contents.do?key=1011",
    ),
)

ABSENT_DIMS: tuple[str, ...] = (
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
)


def build_catalog() -> dict[str, list[dict[str, str]]]:
    return {
        "available": [asdict(d) for d in CATALOG],
        "absent_dims": list(ABSENT_DIMS),
        "absent_reason": {
            "probation": "공식 통계 부재 (수습기간 통계 미발표)",
            "penalty_predetermined": "공식 통계 부재 (위약·손해배상은 분쟁 사례만 존재)",
            "non_compete": "공식 통계 부재 (경업금지 약정 통계 미수집)",
            "overtime_premium": "dataset 접근 제한 (사업체노동력조사 시계열 일부)",
        },
    }


def main() -> int:
    catalog = build_catalog()
    json.dump(catalog, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 2: 실행 + 결과 확인**

```bash
mkdir -p backend/seed/_raw
PYTHONPATH=. uv run python -m scripts.seed_collect.fetch_stats > backend/seed/_raw/stat_catalog.json
cat backend/seed/_raw/stat_catalog.json | head -20
```

Expected: JSON 출력. `available` 항목 14개, `absent_dims` 4개.

- [ ] **Step 3: lint + type check**

```bash
uv run ruff check scripts/seed_collect/fetch_stats.py && uv run mypy --strict scripts/seed_collect/fetch_stats.py
```
Expected: 0 errors

---

## Task 7: fetch_standards.py — 표준양식 URL 카탈로그

**Files:**
- Create: `scripts/seed_collect/fetch_standards.py`

**역할**: 4종 신규 표준양식의 공식 URL 카탈로그. 실제 발췌는 sub-agent 가 수행.

- [ ] **Step 1: 스크립트 작성**

Create `scripts/seed_collect/fetch_standards.py`:
```python
"""표준근로계약서 양식 카탈로그.

고용노동부 표준양식 페이지의 영구 URL 만 dump.
실제 양식 본문 발췌는 Claude sub-agent 가 WebFetch 로 수행 (PROMPTS.md 참조).

사용:
    python -m scripts.seed_collect.fetch_standards > backend/seed/_raw/standard_catalog.json
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass


@dataclass
class StandardForm:
    contract_type: str
    name: str
    url: str
    format_note: str


CATALOG: tuple[StandardForm, ...] = (
    StandardForm(
        contract_type="labor_foreign_worker",
        name="외국인근로자 표준근로계약서",
        url="https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=20211200649",
        format_note="HWP 첨부 — WebFetch HTML 페이지의 본문 + 첨부 파일명 확인",
    ),
    StandardForm(
        contract_type="labor_construction_daily",
        name="건설일용근로자 표준근로계약서",
        url="https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013",
        format_note="HWP/PDF 첨부 — 본문 + 첨부 처리",
    ),
    StandardForm(
        contract_type="labor_minor",
        name="연소근로자 표준근로계약서",
        url="https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013",
        format_note="동일 페이지 내 별지",
    ),
    StandardForm(
        contract_type="labor_simple_labor",
        name="단순노무 표준근로계약서",
        url="https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013",
        format_note="동일 페이지 내 별지",
    ),
)


def build_catalog() -> dict[str, list[dict[str, str]]]:
    return {"forms": [asdict(f) for f in CATALOG]}


def main() -> int:
    json.dump(build_catalog(), sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 2: 실행 + 결과 확인**

```bash
PYTHONPATH=. uv run python -m scripts.seed_collect.fetch_standards > backend/seed/_raw/standard_catalog.json
cat backend/seed/_raw/standard_catalog.json
```

Expected: JSON 출력, `forms` 4개.

- [ ] **Step 3: lint + type check**

```bash
uv run ruff check scripts/seed_collect/fetch_standards.py && uv run mypy --strict scripts/seed_collect/fetch_standards.py
```
Expected: 0 errors

---

## Task 8: PROMPTS.md — sub-agent 디스패치 prompt 템플릿

**Files:**
- Create: `scripts/seed_collect/PROMPTS.md`

**목적**: 메인 세션이 `Agent` tool 로 sub-agent 디스패치할 때 사용할 prompt 4종 (수집 3종 + 검수 1종 공통).

- [ ] **Step 1: PROMPTS.md 작성**

Create `scripts/seed_collect/PROMPTS.md`:
```markdown
# Sub-Agent 디스패치 Prompt 템플릿

메인 세션이 `Agent` tool 로 호출. **수집 sub-agent ≠ 검수 sub-agent** (confirmation bias 방지).

## 1. 판례 수집 sub-agent (general-purpose)

### Description
"법제처 LawSearch OpenAPI 로 판례 수집 + 정제"

### Prompt 템플릿
```
역할: 판례 수집 sub-agent. dimension 묶음 {DIMS} 담당.

작업:
1. 환경변수 LAWSEARCH_API_KEY=upstage_hack_0512 사용
2. python -m scripts.fetch_precedents --dimensions {DIMS} --per-keyword 5 --output backend/seed/_raw/precedents_raw_{TAG}.json 실행
3. 산출 JSON 의 각 row 를 다음 형식으로 정제:
   {
     "id": "case_<일련번호>",
     "dimension_key": "<dim>",
     "court": "<법원명>",
     "decided_at": "YYYY-MM-DD",
     "case_no": "<사건번호>",
     "summary": "<원문 판결요지 그대로 — 절대 축약/재작성 금지>",
     "source": "https://www.law.go.kr/LSW/precInfoP.do?precSeq=<일련번호>"
   }
4. summary 가 200자 미만이거나 비어있으면 reject (raw 에 두고 다음 row)
5. 참조조문 화이트리스트 (근로기준법·근로자퇴직급여·최저임금법·고용보험법·산업안전보건법·기간제및단시간근로자·남녀고용평등·노동조합·근로자참여) 중 하나 포함된 row 만 통과
6. dim 매핑 검토: 1 판례 = 1 dim 의 가장 핵심
7. 결과: backend/seed/_raw/precedents_clean_{TAG}.json 으로 dump

규칙:
- source URL host suffix .go.kr / .or.kr 외 거부
- summary 원문 충실 (절대 LLM 으로 재작성 금지)
- dedupe: case_no 동일 row 는 1개만

보고: 처리 row 수, dim 별 통과 카운트, reject 사유 분포 (간단히).
```

## 2. 통계 수집 sub-agent (general-purpose)

### Prompt 템플릿
```
역할: 통계 수집 sub-agent. dimension {DIM} 담당.

입력: backend/seed/_raw/stat_catalog.json 의 dim={DIM} 항목 dataset 리스트.

작업:
1. 각 dataset URL 을 WebFetch 로 읽기
2. 페이지 본문에서 수치 데이터 추출 — **가공 금지** (평균/percentile/단위 변환 절대 금지)
3. row 형식:
   {
     "id": "stat-<dim>_<topic>-<year>",
     "dimension_key": "{DIM}",
     "industry": "<업종 또는 전산업>",
     "year": <YYYY>,
     "value": { /* dataset 원본 key·단위 그대로 */ },
     "source": "<dataset 영구 URL>"
   }
4. 같은 dataset 의 다른 연도/업종/규모 cut 은 별도 row
5. dim 당 ≥3 row 목표. 부족하면 추가 dataset 시도 (KOSIS .go.kr 변종)
6. 결과: backend/seed/_raw/stat_clean_{DIM}.json

규칙:
- source host suffix .go.kr / .or.kr 외 거부
- value dict 원본 그대로, key 명 변경 금지
- WebFetch 가 PDF/HWP 만 제공하는 경우 → 본문 텍스트 추출 시도. 실패 시 row skip + 보고서에 명시

보고: row 수, dataset 별 추출 결과, 실패한 dataset URL.
```

## 3. 표준 수집 sub-agent (general-purpose)

### Prompt 템플릿
```
역할: 표준양식 수집 sub-agent. contract_type {CT} 담당.

입력: backend/seed/_raw/standard_catalog.json 의 contract_type={CT} 항목.

작업:
1. URL WebFetch
2. 페이지 본문에서 표준근로계약서의 조항 텍스트를 **원문 그대로** 발췌
3. 10 dim (wage_weekly_rest, annual_leave, probation, penalty_predetermined,
   dismissal, contract_period, non_compete, overtime_premium, social_insurance,
   severance_pay) 중 해당 조항이 매핑되는 dim 식별
4. row 형식:
   {
     "id": "std-{CT}-<topic>-<seq>",
     "base_id": "std-{CT}-<topic>",
     "contract_type": "{CT}",
     "dimension_keys": ["<dim1>", ...],
     "title": "<조항 제목>",
     "text": "<원문 그대로>",
     "source": "<URL>"
   }
5. 텍스트 임의 수정/축약 절대 금지 (README §2.3 룰 5)
6. HWP/PDF 첨부만 있고 본문 추출 불가 → row skip + 보고서에 fetch 불가 명시
7. 결과: backend/seed/_raw/standard_clean_{CT}.json

보고: 추출 조항 수, dim 매핑 결과, fetch 불가 dataset.
```

## 4. 검수 sub-agent (general-purpose, 자료 type 무관)

수집 결과 row 를 별도 sub-agent 가 검수. **수집한 sub-agent 와 다른 인스턴스**.

### Prompt 템플릿
```
역할: 시드 row 검수 sub-agent. 자료 type {KIND} (precedents/stat/standard).

입력: backend/seed/_raw/{KIND}_clean_*.json

작업: 각 row 에 대해
1. row.source URL 을 WebFetch 로 재 fetch
2. 다음 일치성 확인:
   - precedents: row.summary 가 source 원문 판결요지·판시사항의 충실 반영 (요약 OK, 수정 금지)
   - stat: row.value 의 모든 수치·단위가 source dataset 과 정확히 일치
   - standard: row.text 가 source 원문과 글자 단위로 일치
3. dim 매핑 의미적 적합도 (row 가 정말 그 dim 의 사례인지)
4. 통과/탈락 판정. 탈락 시 사유 명시

규칙:
- WebFetch 결과를 신뢰. row.source 가 dead 인 경우 자동 탈락
- 수집한 sub-agent 의 판단을 신뢰하지 말고 source 와 직접 대조
- 확신 불가 시 reject (false positive 보다 false negative 가 안전)

산출:
- backend/seed/_raw/{KIND}_verified.json — 통과 row
- backend/seed/_raw/{KIND}_rejected.json — 탈락 row + 사유

보고: 통과율, 탈락 사유 top-3.
```

## Dispatch 순서 (메인 세션)

1. 판례 수집 → 3-4 sub-agent 병렬 (dim 묶음별)
2. 판례 검수 → 1-2 sub-agent (수집과 다른 인스턴스)
3. 통계 수집 → 6 sub-agent 병렬 (가용 dim 별)
4. 통계 검수 → 별도 sub-agent
5. 표준 수집 → 4 sub-agent 병렬 (contract_type 별)
6. 표준 검수 → 별도 sub-agent

병렬 디스패치는 메인 세션의 동일 message 안에 여러 `Agent` tool call 로 묶어 보냄.
```

- [ ] **Step 2: 파일 존재 + 4 section 확인**

```bash
test -f scripts/seed_collect/PROMPTS.md && grep -c "^## " scripts/seed_collect/PROMPTS.md
```
Expected: `5` (4 sub-agent + 1 dispatch 순서)

- [ ] **Step 3: commit (Task 5-8 묶음)**

```bash
git add scripts/seed_collect/ scripts/fetch_precedents.py backend/src/app/domain/seed_schemas.py backend/tests/scripts/test_backup_mock.py backend/tests/scripts/test_verify_seed.py backend/tests/test_models.py
git commit -m "feat(seed_collect): backup + verify + fetch 카탈로그 + sub-agent prompts"
```

---

## Task 9: 판례 수집 + 검수 실행 (sub-agent dispatch)

**Files:**
- Generated: `backend/seed/_raw/precedents_clean_*.json`, `backend/seed/_raw/precedents_verified.json`, `backend/seed/_raw/precedents_rejected.json`

**전제**: Task 8 commit 완료. `LAWSEARCH_API_KEY=upstage_hack_0512` 환경변수 설정.

- [ ] **Step 1: API key 환경변수 설정 확인**

```bash
echo "${LAWSEARCH_API_KEY:-MISSING}"
```
Expected: `upstage_hack_0512`. 미설정이면:
```bash
export LAWSEARCH_API_KEY=upstage_hack_0512
```

- [ ] **Step 2: 수집 sub-agent 4개 병렬 디스패치 (1 message)**

메인 세션에서 다음 4 `Agent` tool call 을 **단일 message 안에** 묶어 호출 (parallel):

| sub-agent | DIMS | TAG |
|---|---|---|
| #1 | `penalty_predetermined dismissal non_compete` | `risk1` |
| #2 | `probation contract_period severance_pay` | `risk2` |
| #3 | `annual_leave wage_weekly_rest` | `wage` |
| #4 | `overtime_premium social_insurance` | `misc` |

각 prompt 는 `PROMPTS.md` §1 의 템플릿. `{DIMS}` `{TAG}` placeholder 치환.

- [ ] **Step 3: 수집 결과 파일 검증**

```bash
ls backend/seed/_raw/precedents_clean_*.json
for f in backend/seed/_raw/precedents_clean_*.json; do echo "== $f =="; python3 -c "import json; d=json.load(open('$f')); print(f'rows: {len(d)}'); from collections import Counter; print(Counter(r['dimension_key'] for r in d))"; done
```

Expected:
- 4 파일 존재
- 각 파일 row 수 > 0
- dim 별 row 수 ≥ 5 (per-keyword 5 × keyword 3 → 후보 15, 검수 거치며 1/3 정도 통과 가정)

- [ ] **Step 4: 통합 + 검수 sub-agent 디스패치**

수집 결과 통합:
```bash
python3 -c "
import json, glob
out=[]
seen=set()
for f in sorted(glob.glob('backend/seed/_raw/precedents_clean_*.json')):
    for r in json.load(open(f)):
        if r['id'] in seen: continue
        seen.add(r['id'])
        out.append(r)
json.dump(out, open('backend/seed/_raw/precedents_clean_all.json','w'), ensure_ascii=False, indent=2)
print(f'merged: {len(out)} rows')
"
```

검수 sub-agent 디스패치 (`PROMPTS.md` §4 템플릿, `{KIND}=precedents`).

- [ ] **Step 5: 검수 결과 확인**

```bash
test -f backend/seed/_raw/precedents_verified.json && test -f backend/seed/_raw/precedents_rejected.json
python3 -c "
import json
v=json.load(open('backend/seed/_raw/precedents_verified.json'))
r=json.load(open('backend/seed/_raw/precedents_rejected.json'))
print(f'verified: {len(v)}, rejected: {len(r)}')
from collections import Counter
print('verified by dim:', Counter(x['dimension_key'] for x in v))
"
```

Expected:
- `verified` row 수 / 통합 row 수 ≥ 70% (검수 통과율)
- dim별 ≥1 (판례 floor 충족)

- [ ] **Step 6: floor 미달 dim 보강 (선택)**

검수 통과 후 dim별 1 미만인 dim 이 있으면 (예: `non_compete`):
1. `fetch_precedents.py` 의 해당 dim keyword 추가 또는 변경
2. 해당 dim 만 재수집 (`--dimensions non_compete --per-keyword 10`)
3. 재검수
4. 그래도 미달 → 사용자에게 즉시 보고 (D2 floor 위반은 block 사유)

---

## Task 10: 통계 수집 + 검수 실행

**Files:**
- Generated: `backend/seed/_raw/stat_clean_*.json`, `backend/seed/_raw/stat_verified.json`

- [ ] **Step 1: stat_catalog.json 확인**

```bash
test -f backend/seed/_raw/stat_catalog.json
python3 -c "import json; d=json.load(open('backend/seed/_raw/stat_catalog.json')); print(len(d['available']),'available datasets')"
```
Expected: `14 available datasets`

- [ ] **Step 2: 수집 sub-agent 6개 병렬 디스패치 (1 message)**

가용 6 dim 별로 `PROMPTS.md` §2 템플릿 사용. `{DIM}` placeholder 치환:
- `wage_weekly_rest`
- `annual_leave`
- `contract_period`
- `social_insurance`
- `severance_pay`
- `dismissal`

부재 4 dim (`probation`, `penalty_predetermined`, `non_compete`, `overtime_premium`) 은 디스패치 안 함.

- [ ] **Step 3: 수집 결과 확인**

```bash
ls backend/seed/_raw/stat_clean_*.json
python3 -c "
import json, glob
for f in sorted(glob.glob('backend/seed/_raw/stat_clean_*.json')):
    d=json.load(open(f))
    print(f, len(d))
"
```
Expected: 6 파일, 각 ≥3 row 목표.

- [ ] **Step 4: 통합 + 검수 sub-agent 디스패치**

```bash
python3 -c "
import json, glob
out=[]
for f in sorted(glob.glob('backend/seed/_raw/stat_clean_*.json')):
    out.extend(json.load(open(f)))
json.dump(out, open('backend/seed/_raw/stat_clean_all.json','w'), ensure_ascii=False, indent=2)
print(f'merged: {len(out)}')
"
```

검수 sub-agent (`PROMPTS.md` §4, `{KIND}=stat`).

- [ ] **Step 5: floor 검증**

```bash
PYTHONPATH=. uv run python -c "
from scripts.seed_collect.verify_seed import verify_dim_floor
import json
rows=json.load(open('backend/seed/_raw/stat_verified.json'))
result=verify_dim_floor(rows, kind='stat')
print('ok:', result.ok)
print('failures:', result.failures)
"
```

Expected: `ok: True` (가용 6 dim 각 ≥3). 미달 dim 이 있으면:
1. 해당 dim 의 다른 dataset 추가 (`fetch_stats.py` CATALOG 확장)
2. 재수집
3. 그래도 미달 → 보고서에 "X dim N/3" 명시 (block 사유 아님, best-effort)

---

## Task 11: 표준 수집 + 검수 실행

**Files:**
- Generated: `backend/seed/_raw/standard_clean_*.json`, `backend/seed/_raw/standard_verified.json`

- [ ] **Step 1: standard_catalog.json 확인**

```bash
test -f backend/seed/_raw/standard_catalog.json
```

- [ ] **Step 2: 수집 sub-agent 4개 병렬 디스패치 (1 message)**

contract_type 4종 각각 `PROMPTS.md` §3 템플릿:
- `labor_foreign_worker`
- `labor_construction_daily`
- `labor_minor`
- `labor_simple_labor`

- [ ] **Step 3: HWP/PDF fetch 불가 보고 수집**

각 sub-agent 의 보고에서 "fetch 불가" 항목을 모음. `docs/seed-collection-report.md` 의 "한계" 섹션 input.

- [ ] **Step 4: 통합 + 검수 sub-agent 디스패치**

```bash
python3 -c "
import json, glob
out=[]
for f in sorted(glob.glob('backend/seed/_raw/standard_clean_*.json')):
    out.extend(json.load(open(f)))
json.dump(out, open('backend/seed/_raw/standard_clean_all.json','w'), ensure_ascii=False, indent=2)
print(f'merged: {len(out)}')
"
```

검수 sub-agent (`PROMPTS.md` §4, `{KIND}=standard`).

- [ ] **Step 5: contract_type 종류 확인**

```bash
python3 -c "
import json
rows=json.load(open('backend/seed/_raw/standard_verified.json'))
from collections import Counter
c=Counter(r['contract_type'] for r in rows)
print(c)
assert len(c) >= 2, f'신규 contract_type {len(c)} < 2 (DoD 미달)'
print('OK contract_type count:', len(c))
"
```
Expected: 신규 contract_type ≥ 2 종.

---

## Task 12: 자동 게이트 + 사람 spot-check

**Files:**
- Modify: `backend/seed/{precedents,stat,standard}.json` (verified row 반영)

- [ ] **Step 1: 기존 실 18 표준 row 와 신규 표준 row 통합**

```bash
python3 -c "
import json
# 백업된 실 18 + mock 12 중 mock 제외하고 실 18만 추출
mock=json.load(open('backend/seed/_mock/standard.mock.json'))
real_old=[r for r in mock if '-mock-' not in r['id'] and '-mock-' not in r['base_id']]
print(f'기존 실 표준 row: {len(real_old)}')

# 신규 표준 row 추가
new=json.load(open('backend/seed/_raw/standard_verified.json'))
combined=real_old + new
print(f'통합 표준 row: {len(combined)}')

json.dump(combined, open('backend/seed/_raw/standard_final.json','w'), ensure_ascii=False, indent=2)
"
```

- [ ] **Step 2: verify_seed.py 자동 게이트 통과 검사 (3 자료)**

```bash
PYTHONPATH=. uv run python -m scripts.seed_collect.verify_seed backend/seed/_raw/precedents_verified.json --kind precedents --liveness
PYTHONPATH=. uv run python -m scripts.seed_collect.verify_seed backend/seed/_raw/stat_verified.json --kind stat --liveness
PYTHONPATH=. uv run python -m scripts.seed_collect.verify_seed backend/seed/_raw/standard_final.json --kind standard --liveness
```

Expected: 세 자료 모두 `all checks PASS`. fail 시 reject row 격리 후 재검사.

- [ ] **Step 3: 사람 spot-check (사용자에게 요청)**

사용자에게 다음 message:
```
spot-check 부탁. 자료별 무작위 5 row 의 source URL 을 직접 열어 확인:
- precedents (총 N row): row 5개 source 열람
- stat (총 M row): 5개
- standard (총 K row): 5개

확인 후 OK / 문제 있는 row id 알려주세요.
```

`shuf -n 5` 로 무작위 5 row 뽑기:
```bash
python3 -c "
import json, random
random.seed(42)
for kind, file in [('precedents','backend/seed/_raw/precedents_verified.json'),
                   ('stat','backend/seed/_raw/stat_verified.json'),
                   ('standard','backend/seed/_raw/standard_final.json')]:
    rows=json.load(open(file))
    sample=random.sample(rows, min(5, len(rows)))
    print(f'\\n[{kind}]')
    for r in sample:
        print(f'  - {r[\"id\"]}: {r[\"source\"]}')
"
```

- [ ] **Step 4: spot-check 결과 반영**

사용자가 문제 row 지목 시 해당 row 를 reject 격리 → 재수집 또는 보고서에 명시. 사용자 OK 시 step 5.

- [ ] **Step 5: 실 *.json 덮어쓰기**

```bash
cp backend/seed/_raw/precedents_verified.json backend/seed/precedents.json
cp backend/seed/_raw/stat_verified.json backend/seed/stat.json
cp backend/seed/_raw/standard_final.json backend/seed/standard.json
```

- [ ] **Step 6: 자료 합산 floor 검사 (D1)**

```bash
PYTHONPATH=. uv run python -c "
import json
files={'precedents': 'backend/seed/precedents.json', 'stat': 'backend/seed/stat.json', 'standard': 'backend/seed/standard.json'}
counts={d: 0 for d in ['wage_weekly_rest','annual_leave','probation','penalty_predetermined','dismissal','contract_period','non_compete','overtime_premium','social_insurance','severance_pay']}
for kind, f in files.items():
    for r in json.load(open(f)):
        if kind=='standard':
            for d in r.get('dimension_keys',[]):
                counts[d]+=1
        else:
            counts[r['dimension_key']]+=1
for d, n in counts.items():
    mark = 'OK' if n>=3 else 'FAIL'
    print(f'{mark} {d}: {n}')
fail=[d for d,n in counts.items() if n<3]
if fail:
    raise SystemExit(f'D1 합산 floor 미달: {fail}')
"
```
Expected: 10 dim 모두 OK ≥ 3.

- [ ] **Step 7: commit**

```bash
git add backend/seed/precedents.json backend/seed/stat.json backend/seed/standard.json
git commit -m "feat(seed): 실데이터 수집 결과 반영 (precedents/stat/standard)"
```

---

## Task 13: 인덱스 재빌드 + retrieval dry-run

**Files:**
- Regenerate: `data/contract.db`, `data/chroma/`

- [ ] **Step 1: indexer.py 진행 중 수정분 확인**

```bash
git status backend/src/app/domain/indexer.py
git diff backend/src/app/domain/indexer.py | head -50
```

수정분이 있으면 stash 또는 commit. 본 인덱싱은 깨끗한 상태에서.

- [ ] **Step 2: init-db.sh 재실행**

```bash
bash scripts/init-db.sh
```

Expected:
- alembic upgrade head 성공
- Chroma collection 3개 생성 (`standards` / `precedents` / `stats`)
- 에러 없이 종료

- [ ] **Step 3: count_seed.py 매트릭스 출력**

```bash
cd backend && uv run python scripts/count_seed.py seed
```

Expected: 자료별 total + dim별 카운트. 10 dim 모두 자료 합산 ≥3.

- [ ] **Step 4: retrieval_dryrun.py — 10 dim 검색 dry-run**

```bash
cd backend && uv run python scripts/retrieval_dryrun.py
```

Expected: 각 dim 의 top-K 결과에서 해당 dim row 가 hit (스크립트 출력 형식 따라 PASS/FAIL).

- [ ] **Step 5: count_seed 테스트 갱신**

기존 `backend/tests/scripts/test_count_seed.py` 의 floor 수치 갱신:
```bash
grep -n "55\|14\|18" backend/tests/scripts/test_count_seed.py
```

해당 라인의 기대값을 실제 새 row 수에 맞게 수정 (예: `assert result["precedents"]["total"] >= <new_count>`).

테스트 실행:
```bash
cd backend && uv run pytest tests/scripts/test_count_seed.py -v
```
Expected: PASS

---

## Task 14: 4 PDF 회귀 + 수집 결과 보고서

**Files:**
- Create: `docs/seed-collection-report.md`

- [ ] **Step 1: 4 PDF 분석 파이프라인 dry-run**

각 sample PDF 를 분석 API 또는 services 통과 (assemble + analyze):

```bash
# 백엔드 서버 또는 직접 services 호출
cd backend && uv run python -c "
import json
from pathlib import Path
from app.services.assemble import assemble_report
# 또는 시연 파이프라인 entry-point 호출 (프로젝트 구조에 맞춰)
for pdf in Path('seed/sample_pdfs').glob('sample-*.pdf'):
    print(f'== {pdf.name} ==')
    # TODO: 실제 entrypoint 호출 (build_samples.py 참조)
"
```

또는 기존 `backend/scripts/build_samples.py` 가 sample 4종을 빌드하는 함수가 있으면 그걸로:
```bash
cd backend && uv run python scripts/build_samples.py --rebuild
```

- [ ] **Step 2: 결과 카드의 reference 매핑 검사**

각 sample 의 result JSON 에서 dim 카드 → reference 매핑 추출:
```bash
# build_samples 출력 또는 분석 결과 위치 확인 후
ls backend/seed/samples/*.json 2>/dev/null || ls data/sample_reports/*.json 2>/dev/null
```

검증:
- 각 sample × 각 dim 카드 reference ≥ 1
- reference 의 source URL 이 backend/seed/*.json 의 row 와 일치
- mock 텍스트 (이전 mock summary 또는 stat value) 0건 잔존

- [ ] **Step 3: 4 PDF × 10 dim 매트릭스 작성**

```bash
python3 -c "
import json
samples = ['sample-1-normal','sample-2-warn','sample-3-violation','sample-4-live']
dims = ['wage_weekly_rest','annual_leave','probation','penalty_predetermined','dismissal','contract_period','non_compete','overtime_premium','social_insurance','severance_pay']
# 보고서 매트릭스: 각 셀 = (sample, dim) 의 reference 개수
# 실제 추출 로직은 분석 결과 위치에 맞춰 작성
print('| sample | ' + ' | '.join(dims) + ' |')
print('|' + '---|'*(len(dims)+1))
# TODO: 매트릭스 fill (분석 결과 위치 확정 후)
"
```

- [ ] **Step 4: seed-collection-report.md 작성**

Create `docs/seed-collection-report.md`:
```markdown
# 시드 실데이터 수집 결과

**작업 일시**: <백업 commit 일시>
**spec**: docs/superpowers/specs/2026-05-15-real-seed-collection-design.md
**plan**: docs/superpowers/plans/2026-05-15-real-seed-collection.md

## 1. 백업

`backend/seed/_mock/` 으로 이전 완료.

| 파일 | row 수 (백업 시점) |
|---|---|
| precedents.mock.json | 121 |
| stat.mock.json | 84 |
| standard.mock.json | 30 |

## 2. 수집 결과

### 2.1 자료별 row 수 (실데이터만)

| 자료 | row 수 |
|---|---|
| precedents.json | <N1> |
| stat.json | <N2> |
| standard.json | <N3> |

### 2.2 dim × 자료 매트릭스

| dim | 판례 | 통계 | 표준 | 합산 |
|---|---|---|---|---|
| wage_weekly_rest | <p> | <s> | <st> | <sum> |
| annual_leave | ... | | | |
| ... (10 dim) | | | | |

### 2.3 통계 부재 4 dim (명시 보고)

| dim | 부재 사유 |
|---|---|
| probation | 공식 통계 부재 |
| penalty_predetermined | 공식 통계 부재 |
| non_compete | 공식 통계 부재 |
| overtime_premium | dataset 접근 제한 |

→ 본 4 dim 은 stat.json row 0개. 판례 + 표준으로 합산 ≥3 충당 확인.

### 2.4 표준 신규 contract_type

| contract_type | row 수 | 비고 |
|---|---|---|
| labor_foreign_worker | <N> | |
| labor_construction_daily | <N> | |
| labor_minor | <N> | |
| labor_simple_labor | <N> | |

## 3. 검수 통과율

| 자료 | raw 후보 | verified | 통과율 |
|---|---|---|---|
| precedents | <N> | <V> | <pct>% |
| stat | <N> | <V> | <pct>% |
| standard | <N> | <V> | <pct>% |

### Reject 사유 분포 (top-3)

- precedents: <사유 1> / <사유 2> / <사유 3>
- stat: ...
- standard: ...

## 4. 4 PDF 회귀 결과

### 4.1 4 PDF × 10 dim 매트릭스 (reference 카운트)

| sample | wage | annual | prob | penalty | dismissal | contract | non_comp | overtime | insurance | severance |
|---|---|---|---|---|---|---|---|---|---|---|
| sample-1-normal | ... | | | | | | | | | |
| sample-2-warn | ... | | | | | | | | | |
| sample-3-violation | ... | | | | | | | | | |
| sample-4-live | ... | | | | | | | | | |

### 4.2 mock 텍스트 잔존

`grep -r "mock\|합성" backend/seed/*.json` 결과: 0건 (확인 완료).

## 5. 한계 · 후속

### 5.1 fetch 불가 자료

- <목록>

### 5.2 통계 부재 4 dim 향후 대응

- 가능성: 노동위원회 사건처리현황 / 학술 논문 인용 (도메인 외 출처라 본 시드 미포함)
- 시연 시: 해당 dim 카드에 "공식 통계 부재" 안내 + 판례·표준 만 표시

### 5.3 표준양식 HWP/PDF

- HWP 첨부만 있는 양식 — WebFetch 한계로 본문 추출 어려운 경우
- 후속: libreoffice headless 로 HWP → text 변환 파이프라인 검토 (이번 spec 범위 외)
```

- [ ] **Step 5: commit**

```bash
git add docs/seed-collection-report.md
git commit -m "docs(seed): 실데이터 수집 결과 보고서 + 4 PDF 회귀 매트릭스"
```

---

## DoD 최종 확인

- [ ] `backend/seed/_mock/` mock 백업 완료
- [ ] `backend/seed/{precedents,stat,standard}.json` 실데이터만
- [ ] 판례: 각 dim ≥ 1 (D2 floor), 가능한 만큼 ≥ 3
- [ ] 자료 합산: 각 dim ≥ 3 (D1), 통계 부재 4 dim 도 판례+표준으로 충당
- [ ] 통계: 가용 6 dim ≥ 3, 부재 4 dim 보고서 명시
- [ ] 표준: 신규 contract_type ≥ 2, 원문 일치 검수 통과
- [ ] `verify_seed.py` 3 자료 모두 통과
- [ ] 사람 spot-check 통과
- [ ] 4 PDF dry-run: 각 dim 카드 reference ≥ 1, mock 텍스트 0건
- [ ] `init-db.sh` 재빌드 OK
- [ ] `count_seed.py` 매트릭스 출력 OK
- [ ] `retrieval_dryrun.py` 10 dim 통과
- [ ] `docs/seed-collection-report.md` commit 완료

---

## Self-Review 메모

**Spec 커버리지**:
- §1 목적·범위 → 모든 task 가 spec dim·자료 기준 따름
- §2 D1-D11 → Task 1 (D9 ContractType), Task 3 (D5/D6/D7), Task 5-7 (D11 API key 환경변수, D1/D2), Task 9-11 (D10 수집·검수 분리)
- §3 산출물 → Task 1-8 (스크립트), Task 9-12 (데이터), Task 14 (보고서)
- §4 파이프라인 → Task 4 (백업), Task 9-11 (수집), Task 12 (자동 게이트 + spot-check), Task 13 (적재 + 회귀)
- §5 자료별 사양 → Task 5 (판례 keyword), Task 6 (통계 dataset 14개), Task 7 (표준 4종)
- §6 sub-agent 운용 → Task 8 PROMPTS.md (수집·검수 분리, dispatch 순서)
- §7 검수 게이트 → Task 2 verify_seed.py (8룰), Task 12 spot-check
- §8 적재·회귀 → Task 13 (init-db.sh / count_seed.py / retrieval_dryrun.py), Task 14 (4 PDF)
- §9 보고서 구조 → Task 14
- §10 DoD → 최종 확인 섹션
- §11 명시 제외 → law_articles.json, mock_contract/sample-4-complex-scan-natural.pdf, samples.yaml sample-4 메타 추가 — 본 plan 에서 다루지 않음

**Placeholder 스캔**:
- Task 14 Step 1·2·3 의 분석 entry-point — 프로젝트 구조에 따라 작성자 판단 필요. `build_samples.py` 가 가능한 entry. 이건 spec §8 "Document Parse → Information Extract → assemble → analyze" 의 구체 함수명을 spec 이 명시 안 했으므로 plan 도 위임.

**타입 일관성**:
- `ContractTypeLiteral` Task 1 에서 7종 확장 → 이후 task 들이 4 신규 값 사용 (Task 7 fetch_standards, Task 11 수집, Task 12 통합) 일치
- `Kind = Literal["precedents", "stat", "standard"]` Task 2 verify_seed 에서 정의 → 이후 task CLI 호출 (Task 12 Step 2) 의 `--kind` 값과 일치
- `VerifyResult` 데이터클래스 Task 2 → Task 10 Step 5 의 `verify_dim_floor` 결과 사용 시 `.ok`, `.failures` 속성 일치

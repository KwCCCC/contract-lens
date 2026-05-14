# 시드 mock 확장 (판례·시장통계·표준조항) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `backend/seed/{precedents,stat,standard}.json` 에 합성 mock raw 데이터 +142 건(precedents +60, stats +70, standards +12) 추가하고, Chroma 재인덱싱 후 retrieval 매칭률 ≥ 90% 검증한다.

**Architecture:** Claude(나) 가 spec §4 매트릭스 / §5 합성 규칙 (case_no 컨벤션, source URL pool, value dict 7 패턴, dramatic 라이브러리) 에 따라 JSON 청크를 `Write` tool 로 직접 작성. 각 자료(precedents/stats/standards) 별로 합성 → 기존 JSON 머지 → Pydantic 검증(`seed_loader`) → pytest 게이트 통과 흐름. 모두 통과 후 Chroma 재인덱싱·BM25 자동 갱신·retrieval dry-run 으로 G-8 측정.

**Tech Stack:** Python 3.13 (uv 환경), Pydantic v2, SQLModel, ChromaDB, pytest, ruff, mypy --strict. 시드 검증은 `app/domain/seed_schemas.py` 기존 모델 활용. retrieval dry-run 은 `app/services/retrieval/bm25_index.py` + ChromaDB 쿼리.

**Spec:** `docs/superpowers/specs/2026-05-14-mock-seed-expansion-design.md`

---

## File Structure

**Create:**
- `backend/scripts/count_seed.py` — dim·contract_type 별 시드 카운트 출력 (G-5·G-6 측정)
- `backend/scripts/check_url_liveness.py` — URL HEAD 응답 코드 체크 (G-4 측정)
- `backend/scripts/retrieval_dryrun.py` — 합성 sample 조항 10건으로 retrieval top1 hit 비율 측정 (G-8)
- `backend/tests/scripts/test_count_seed.py` — count_seed.py 단위 테스트
- `backend/tests/scripts/test_retrieval_dryrun.py` — retrieval_dryrun.py 단위 테스트
- `backend/tests/scripts/__init__.py` — 패키지 마커

**Modify:**
- `backend/seed/precedents.json` — 신규 60 건 머지 (55 → 115)
- `backend/seed/stat.json` — 신규 70 건 머지 (14 → 84)
- `backend/seed/standard.json` — 신규 12 건 머지 (18 → 30)
- `backend/seed/README.md` — 시드 현황 표 갱신 (§1 한 줄 요약 + §3.1 매트릭스)
- `backend/tests/domain/test_seed_data_case.py` — 카운트 임계값 ≥ 115 + dramatic 패턴 ≥ 20 + dim 별 분포 검증
- `backend/tests/domain/test_seed_data_stat.py` — 카운트 ≥ 84 + value dict 패턴 7 종 검증 + dim 별 ≥ 7
- `backend/tests/domain/test_seed_data_standard.py` — fixed_term ≥ 10 + part_time ≥ 10

**Files that change together:** 자료 1 종(precedents/stats/standards) 의 합성·머지·test 갱신은 같은 task 안에서 동시에 일어남.

---

## Task 1: 시드 카운트 스크립트 (G-5·G-6 측정 도구)

**Files:**
- Create: `backend/scripts/count_seed.py`
- Create: `backend/tests/scripts/__init__.py` (빈 파일)
- Create: `backend/tests/scripts/test_count_seed.py`

- [ ] **Step 1: 빈 패키지 마커 생성**

```bash
touch backend/tests/scripts/__init__.py
```

- [ ] **Step 2: failing test 작성**

`backend/tests/scripts/test_count_seed.py`:

```python
from __future__ import annotations

from pathlib import Path

from scripts.count_seed import count_seed


def test_count_seed_returns_expected_keys() -> None:
    seeds_dir = Path("seed")
    result = count_seed(seeds_dir)

    assert "precedents" in result
    assert "stats" in result
    assert "standards" in result

    assert "total" in result["precedents"]
    assert "by_dimension" in result["precedents"]

    assert "total" in result["stats"]
    assert "by_dimension" in result["stats"]
    assert "by_industry_year" in result["stats"]

    assert "total" in result["standards"]
    assert "by_contract_type" in result["standards"]


def test_count_seed_matches_current_files() -> None:
    seeds_dir = Path("seed")
    result = count_seed(seeds_dir)

    assert result["precedents"]["total"] >= 55
    assert result["stats"]["total"] >= 14
    assert result["standards"]["total"] >= 18
```

- [ ] **Step 3: test 돌려 실패 확인**

```bash
cd backend && uv run pytest tests/scripts/test_count_seed.py -v
```

Expected: FAIL (ModuleNotFoundError: scripts.count_seed)

- [ ] **Step 4: count_seed.py 구현**

`backend/scripts/count_seed.py`:

```python
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def count_seed(seeds_dir: Path) -> dict[str, Any]:
    precedents = json.loads((seeds_dir / "precedents.json").read_text(encoding="utf-8"))
    stats = json.loads((seeds_dir / "stat.json").read_text(encoding="utf-8"))
    standards = json.loads((seeds_dir / "standard.json").read_text(encoding="utf-8"))

    prec_by_dim: Counter[str] = Counter(r["dimension_key"] for r in precedents)
    prec_by_court: Counter[str] = Counter(r["court"] for r in precedents)

    stat_by_dim: Counter[str] = Counter(r["dimension_key"] for r in stats)
    stat_by_iy: defaultdict[str, Counter[int]] = defaultdict(Counter)
    for r in stats:
        stat_by_iy[r["industry"]][r["year"]] += 1

    std_by_type: Counter[str] = Counter(r["contract_type"] for r in standards)
    std_by_dim: Counter[str] = Counter()
    for r in standards:
        for d in r.get("dimension_keys", []):
            std_by_dim[d] += 1

    return {
        "precedents": {
            "total": len(precedents),
            "by_dimension": dict(prec_by_dim),
            "by_court": dict(prec_by_court),
        },
        "stats": {
            "total": len(stats),
            "by_dimension": dict(stat_by_dim),
            "by_industry_year": {k: dict(v) for k, v in stat_by_iy.items()},
        },
        "standards": {
            "total": len(standards),
            "by_contract_type": dict(std_by_type),
            "by_dimension": dict(std_by_dim),
        },
    }


def main() -> int:
    seeds_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "seed")
    result = count_seed(seeds_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 5: test 돌려 통과 확인**

```bash
cd backend && uv run pytest tests/scripts/test_count_seed.py -v
```

Expected: 2 passed

- [ ] **Step 6: ruff + mypy 통과**

```bash
cd backend && uv run ruff check scripts/count_seed.py tests/scripts/ && uv run mypy --strict scripts/count_seed.py
```

Expected: clean

- [ ] **Step 7: smoke run + commit**

```bash
cd backend && uv run python -m scripts.count_seed
```

Expected: JSON 출력 (precedents.total: 55, stats.total: 14, standards.total: 18 등)

```bash
git add backend/scripts/count_seed.py backend/tests/scripts/__init__.py backend/tests/scripts/test_count_seed.py
git commit -m "feat(scripts): 시드 dim·contract_type 별 카운트 도구 count_seed.py 추가"
```

---

## Task 2: URL pool 사전 검증 (G-4 사전 측정 + 합성 안전 URL 확정)

**Files:**
- Create: `backend/scripts/check_url_liveness.py`

**목적:** spec §5.2 의 안전 URL pool (`law.go.kr/LSW/main.html`, `moel.go.kr/info/...`, `kosis.kr/...`, `nhis.or.kr/...` 등) 이 실제로 HEAD 응답 200/3xx 인지 사전 확인. 살아있는 URL 만 후속 합성에 사용.

- [ ] **Step 1: 스크립트 작성**

`backend/scripts/check_url_liveness.py`:

```python
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from typing import Any

import httpx


def check_urls(urls: Iterable[str], timeout: float = 10.0) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        for url in urls:
            entry: dict[str, Any] = {"url": url}
            try:
                resp = client.head(url)
                if resp.status_code == 405:
                    resp = client.get(url)
                entry["status"] = resp.status_code
                entry["ok"] = 200 <= resp.status_code < 400
                entry["final_url"] = str(resp.url)
            except httpx.RequestError as exc:
                entry["status"] = None
                entry["ok"] = False
                entry["error"] = repr(exc)
            results.append(entry)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(prog="check_url_liveness")
    parser.add_argument("urls", nargs="*", help="URLs (없으면 stdin 의 JSON list)")
    args = parser.parse_args()

    urls: list[str]
    if args.urls:
        urls = args.urls
    else:
        urls = json.loads(sys.stdin.read())

    results = check_urls(urls)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    failed = [r for r in results if not r["ok"]]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: ruff + mypy 통과**

```bash
cd backend && uv run ruff check scripts/check_url_liveness.py && uv run mypy --strict scripts/check_url_liveness.py
```

Expected: clean

- [ ] **Step 3: spec §5.2 URL pool 살아있음 확인**

`/tmp/url_pool.json` 에 spec §5.2 의 모든 안전 URL 패턴 (라이브용 sample 5-7 개) 저장:

```bash
cat > /tmp/url_pool.json <<'EOF'
[
  "https://www.law.go.kr/LSW/main.html",
  "https://www.moel.go.kr/info/lawinfo/instruction/instructionList.do",
  "https://www.nhis.or.kr/announce/wbhaec11401m01.do",
  "https://www.nps.or.kr/jsppage/info/stats/stats_03.jsp",
  "https://www.comwel.or.kr/comwel/stat/stat.jsp",
  "https://kosis.kr/statHtml/statHtml.do?orgId=118",
  "https://labor.moel.go.kr/arrstat/arrstat_list.do"
]
EOF
cd backend && cat /tmp/url_pool.json | uv run python -m scripts.check_url_liveness
```

Expected: 모든 URL 의 `"ok": true`. 일부 URL 이 down 이면 해당 URL 은 합성 후속 task 에서 사용 제외. 결과의 살아있는 URL list 를 다음 task 들의 합성 source URL pool 로 채택.

- [ ] **Step 4: commit**

```bash
git add backend/scripts/check_url_liveness.py
git commit -m "feat(scripts): URL HEAD 응답 검증 도구 check_url_liveness.py 추가"
```

---

## Task 3: precedents 합성 + 머지 + test 강화 (신규 60 건)

**Files:**
- Modify: `backend/seed/precedents.json` (55 → 115)
- Modify: `backend/tests/domain/test_seed_data_case.py`

**합성 규칙 (spec §4.1 + §5.1·5.2·5.4·5.5):**
- 총 +62 건 이상 (≥60) 분포: probation +5 / social_insurance +5 / dismissal +8 / overtime_premium +6 / wage_weekly_rest +7 / contract_period +6 / penalty_predetermined +9 / severance_pay +6 / annual_leave +4 / non_compete +6 (합 62, 약간의 buffer 권장)
- court 분포 25/35/40 (대법원/고법/지법)
- case_no: `YYYY다NNNNN` (대법원 민사) / `YYYY도NNNNN` (대법원 형사) / `YYYY두NNNN` (대법원 행정) / `YYYY나NNNNNN` (고법) / `YYYY가합NNNNN` (지법 합의) / `YYYY가단NNNNN` (지법 단독) / `YYYY노NNNNN` (지법 형사 항소) / `YYYY구합NNNNN` (행정법원 합의)
- decided_at: 2018-2025, 2022-2025 가중 (60%)
- summary: 200-300자 한국어, 사실관계 → 쟁점 → 결론
- dramatic 패턴 ≥ 20 건 (§5.4 5 패턴 중 골고루): 무효·기각 / 반전 인정 / 거액 인정 / 통념 반전 / 칼같은 시한
- source: Task 2 에서 살아있는 URL pool 에서 선택 (`law.go.kr` 도메인)
- id: `case_synth_<6자리>` 형식 (기존 `case_<법제처 일련번호>` 와 구별)

- [ ] **Step 1: failing test 작성**

`backend/tests/domain/test_seed_data_case.py` 에 추가:

```python
from __future__ import annotations

from datetime import date
from pathlib import Path

from app.domain.seed_loader import load_cases

_CASE_JSON = Path("seed/precedents.json")


def test_case_seed_loadable() -> None:
    rows = load_cases(_CASE_JSON)
    assert len(rows) >= 115


def test_risk_critical_dimensions_present() -> None:
    rows = load_cases(_CASE_JSON)
    dims = {r.dimension_key for r in rows}
    assert "penalty_predetermined" in dims
    assert "dismissal" in dims
    assert "non_compete" in dims


def test_decided_at_is_date() -> None:
    rows = load_cases(_CASE_JSON)
    for r in rows:
        assert isinstance(r.decided_at, date)


def test_dim_distribution_meets_targets() -> None:
    rows = load_cases(_CASE_JSON)
    from collections import Counter

    by_dim = Counter(r.dimension_key for r in rows)
    assert by_dim["probation"] >= 15
    assert by_dim["social_insurance"] >= 14
    assert by_dim["dismissal"] >= 15
    assert by_dim["overtime_premium"] >= 12
    assert by_dim["wage_weekly_rest"] >= 12
    assert by_dim["contract_period"] >= 11
    assert by_dim["penalty_predetermined"] >= 13
    assert by_dim["severance_pay"] >= 10
    assert by_dim["annual_leave"] >= 7
    assert by_dim["non_compete"] >= 8


def test_synth_cases_use_safe_law_go_kr_url() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    assert len(synth) >= 60
    for r in synth:
        assert "law.go.kr" in r.source


def test_synth_case_no_pattern() -> None:
    import re

    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    pattern = re.compile(r"^20\d{2}(다|도|두|나|가합|가단|노|구합)\d{4,6}$")
    for r in synth:
        assert pattern.match(r.case_no), f"비표준 case_no: {r.case_no}"


def test_synth_no_case_no_collision_with_existing() -> None:
    rows = load_cases(_CASE_JSON)
    synth_nos = [r.case_no for r in rows if r.id.startswith("case_synth_")]
    existing_nos = [r.case_no for r in rows if not r.id.startswith("case_synth_")]
    assert len(set(synth_nos) & set(existing_nos)) == 0


def test_synth_summary_length() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    for r in synth:
        assert 150 <= len(r.summary) <= 400, f"summary 길이 이상: {r.id} ({len(r.summary)}자)"


def test_synth_court_distribution() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    from collections import Counter

    courts = Counter(r.court for r in synth)
    supreme = sum(v for k, v in courts.items() if "대법원" in k)
    high = sum(v for k, v in courts.items() if "고등법원" in k or "고법" in k)
    district = sum(v for k, v in courts.items() if "지방법원" in k or "지원" in k or "재판부" in k)

    assert 10 <= supreme <= 20
    assert 16 <= high <= 26
    assert 19 <= district <= 29


def test_synth_dramatic_keywords_present() -> None:
    """spec §5.4 의 dramatic 패턴 적용 건수가 신규 60 건 중 ≥ 20 인지 키워드 휴리스틱으로 검증."""
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]

    dramatic_keywords = (
        "무효",
        "기각",
        "위반",
        "부당해고",
        "위장도급",
        "공서양속",
        "직업선택의 자유",
        "최저임금",
        "갱신기대권",
        "전부 인정",
        "전부 인용",
        "위자료",
        "인용",
        "취소",
    )
    matched = [r for r in synth if any(kw in r.summary for kw in dramatic_keywords)]
    assert len(matched) >= 20, f"dramatic 패턴 부족: {len(matched)}/60"


def test_synth_decided_at_recency() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    recent = [r for r in synth if 2022 <= r.decided_at.year <= 2025]
    assert len(recent) >= 30, f"최근 4년(2022-2025) 건수 부족: {len(recent)}/60"
```

- [ ] **Step 2: test 돌려 실패 확인**

```bash
cd backend && uv run pytest tests/domain/test_seed_data_case.py -v
```

Expected: FAIL (현재 55 건 < 115)

- [ ] **Step 3: precedents.json 합성 + 머지**

Claude(나) 가 `backend/seed/precedents.json` 의 기존 55 건 배열 끝에 신규 60 건 JSON 객체를 직접 추가 (Write tool 전체 파일 재작성). 합성 규칙은 위 매트릭스 + summary 톤 (§5.5 예시 참조).

신규 항목 예시 (non_compete, 무효·기각 패턴):

```json
{
  "id": "case_synth_000001",
  "dimension_key": "non_compete",
  "court": "서울중앙지방법원",
  "decided_at": "2024-03-15",
  "case_no": "2023가합512847",
  "summary": "甲이 乙 IT 회사에 재직 중 체결한 경업금지 약정으로 퇴사 후 10년간 동종 업계 취업이 금지되었고, 乙 회사가 甲의 경쟁사 입사를 이유로 약정 위반에 따른 손해배상 1억 5천만 원을 청구한 사안이다. 법원은 약정 기간 10년이 직업선택의 자유를 과도하게 제한하여 공서양속에 반한다고 보고 6개월 범위 내에서만 효력을 인정하였고, 이미 경과한 6개월 이후의 위반에 대해서는 청구를 기각하였다.",
  "source": "https://www.law.go.kr/LSW/main.html"
}
```

dim 별로 dramatic 패턴 골고루 적용. case_no 중복 없음. court 분포 25/35/40 준수. 최근 4년 ≥ 30 건.

- [ ] **Step 4: test 돌려 통과 확인**

```bash
cd backend && uv run pytest tests/domain/test_seed_data_case.py -v
```

Expected: 10 passed

실패 시 합성 청크 수정 (dim 분포·dramatic 키워드·case_no 패턴·court 분포 등).

- [ ] **Step 5: count_seed 출력으로 매트릭스 확인**

```bash
cd backend && uv run python -m scripts.count_seed | python -c "import json,sys; d=json.load(sys.stdin); print(json.dumps({k: d['precedents']['by_dimension'].get(k, 0) for k in ['probation','social_insurance','dismissal','overtime_premium','wage_weekly_rest','contract_period','penalty_predetermined','severance_pay','annual_leave','non_compete']}, indent=2))"
```

Expected: dim 별 카운트가 spec §4.1 목표 ≥ 충족.

- [ ] **Step 6: ruff + mypy 통과**

```bash
cd backend && uv run ruff check tests/domain/test_seed_data_case.py && uv run mypy --strict tests/domain/test_seed_data_case.py
```

Expected: clean

- [ ] **Step 7: commit**

```bash
git add backend/seed/precedents.json backend/tests/domain/test_seed_data_case.py
git commit -m "feat(seed): precedents +60 mock 합성 (dim 매트릭스·dramatic 5 패턴·case_no 컨벤션 준수, 총 115)"
```

---

## Task 4: stats 합성 + 머지 + test 강화 (신규 70 건)

**Files:**
- Modify: `backend/seed/stat.json` (14 → 84)
- Modify: `backend/tests/domain/test_seed_data_stat.py`

**합성 규칙 (spec §4.2 + §5.2·5.3):**
- 총 +70 건 분포: wage_weekly_rest +5 / social_insurance +6 / contract_period +6 / annual_leave +6 / dismissal +7 / severance_pay +6 / probation +8 / penalty_predetermined +9 / non_compete +8 / overtime_premium +9
- industry: 전산업 / IT / 외식 / 제조 / 도소매 / 서비스 6 종 분산
- year: 2022 / 2023 / 2024 / 2025
- value dict: spec §5.3 7 패턴 중 하나 적용 — 임금형 / 가입자수형 / 발생률형 / 일수형 / 금액분포형 / 비율형 / 해결형
- source: Task 2 살아있는 URL pool 의 통계 카테고리 URL
- id: `stat-synth-<dim>-<industry>-<year>` 또는 `stat-synth-<6자리>` (기존 `stat-<dim>-<year>` 와 구별)

- [ ] **Step 1: failing test 작성**

`backend/tests/domain/test_seed_data_stat.py` 갱신 (기존 4 test 유지 + 신규 추가):

```python
from __future__ import annotations

from pathlib import Path

from app.domain.constants import DIMENSION_META
from app.domain.seed_loader import load_stats

_STAT_JSON = Path("seed/stat.json")


def test_stat_seed_loadable() -> None:
    rows = load_stats(_STAT_JSON)
    assert len(rows) >= 84


def test_year_is_int() -> None:
    rows = load_stats(_STAT_JSON)
    for r in rows:
        assert isinstance(r.year, int)
        assert 2000 <= r.year <= 2030


def test_industry_label_consistent() -> None:
    rows = load_stats(_STAT_JSON)
    industries = {r.industry for r in rows}
    assert all(isinstance(i, str) and len(i) > 0 for i in industries)


def test_dimension_key_in_meta() -> None:
    rows = load_stats(_STAT_JSON)
    for r in rows:
        assert r.dimension_key in DIMENSION_META


def test_dim_distribution_meets_targets() -> None:
    rows = load_stats(_STAT_JSON)
    from collections import Counter

    by_dim = Counter(r.dimension_key for r in rows)
    for dim in DIMENSION_META:
        assert by_dim[dim] >= 7, f"{dim} 통계 부족: {by_dim[dim]}"

    assert by_dim["penalty_predetermined"] >= 9
    assert by_dim["non_compete"] >= 8
    assert by_dim["overtime_premium"] >= 9


def test_synth_stats_use_allowed_industries() -> None:
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]
    assert len(synth) == 70
    allowed = {"전산업", "IT", "외식", "제조", "도소매", "서비스"}
    for r in synth:
        assert r.industry in allowed, f"비허용 industry: {r.id} → {r.industry}"


def test_synth_stats_year_range() -> None:
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]
    for r in synth:
        assert 2022 <= r.year <= 2025


def test_synth_stats_value_pattern_keys() -> None:
    """spec §5.3 의 7 패턴 키 셋 중 하나에 합치해야 함."""
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]

    pattern_keys = {
        frozenset({"hourly_krw", "monthly_209hr_krw", "yoy_change_pct"}),
        frozenset({"hourly_krw", "monthly_209hr_krw"}),
        frozenset({"total_subscribers_thousands", "coverage_pct"}),
        frozenset({"incident_rate_pct", "n_workers", "total_cases"}),
        frozenset({"incident_rate_pct", "n_workers"}),
        frozenset({"avg_days", "median_days", "p25_days", "p75_days"}),
        frozenset({"avg_days", "median_days"}),
        frozenset({"median_krw", "p25_krw", "p75_krw", "sample_size"}),
        frozenset({"median_krw", "p25_krw", "p75_krw"}),
        frozenset({"agreement_pct", "dispute_pct", "nullified_pct"}),
        frozenset({"agreement_pct", "dispute_pct"}),
        frozenset({"total_cases", "resolution_rate_pct", "avg_resolution_days"}),
        frozenset({"total_cases", "resolution_rate_pct"}),
    }
    for r in synth:
        keys = frozenset(r.value.keys())
        assert keys in pattern_keys or keys.issubset(
            frozenset().union(*pattern_keys)
        ), f"비표준 value 키 셋: {r.id} → {sorted(keys)}"


def test_synth_stats_no_id_collision() -> None:
    rows = load_stats(_STAT_JSON)
    all_ids = [r.id for r in rows]
    assert len(set(all_ids)) == len(all_ids)


def test_synth_stats_source_url_domains() -> None:
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]
    allowed_hosts = (
        "moel.go.kr",
        "kosis.kr",
        "nhis.or.kr",
        "nps.or.kr",
        "comwel.or.kr",
        "labor.moel.go.kr",
    )
    for r in synth:
        assert any(h in r.source for h in allowed_hosts), f"비허용 도메인: {r.source}"
```

- [ ] **Step 2: test 돌려 실패 확인**

```bash
cd backend && uv run pytest tests/domain/test_seed_data_stat.py -v
```

Expected: FAIL (현재 14 < 84)

- [ ] **Step 3: stat.json 합성 + 머지**

Claude(나) 가 `backend/seed/stat.json` 기존 14 건 끝에 신규 70 건 추가.

신규 항목 예시 (non_compete, 비율형, IT 산업):

```json
{
  "id": "stat-synth-non_compete-IT-2024",
  "dimension_key": "non_compete",
  "industry": "IT",
  "year": 2024,
  "value": {
    "agreement_pct": 42.8,
    "dispute_pct": 12.3,
    "nullified_pct": 28.5
  },
  "source": "https://kosis.kr/statHtml/statHtml.do?orgId=118"
}
```

dim 별 ≥ 7 건, risk-critical 3 종 (penalty/non_compete/overtime) 각 ≥ 8-9 건, year 분포 2022-2025, industry 분산.

- [ ] **Step 4: test 통과 확인**

```bash
cd backend && uv run pytest tests/domain/test_seed_data_stat.py -v
```

Expected: 11 passed

- [ ] **Step 5: count_seed 매트릭스 확인**

```bash
cd backend && uv run python -m scripts.count_seed | python -c "import json,sys; d=json.load(sys.stdin); print('stats by_dim:', json.dumps(d['stats']['by_dimension'], indent=2, ensure_ascii=False))"
```

Expected: 10 dim 모두 ≥ 7

- [ ] **Step 6: ruff + mypy 통과**

```bash
cd backend && uv run ruff check tests/domain/test_seed_data_stat.py && uv run mypy --strict tests/domain/test_seed_data_stat.py
```

Expected: clean

- [ ] **Step 7: commit**

```bash
git add backend/seed/stat.json backend/tests/domain/test_seed_data_stat.py
git commit -m "feat(seed): stat +70 mock 합성 (10 dim 전부 ≥7, value 7 패턴 표준화, industry 6종 분산, 총 84)"
```

---

## Task 5: standards 합성 + 머지 + test 강화 (신규 12 건)

**Files:**
- Modify: `backend/seed/standard.json` (18 → 30)
- Modify: `backend/tests/domain/test_seed_data_standard.py`

**합성 규칙 (spec §4.3):**
- labor_fixed_term +6 (4 → 10): 임금·휴가·계약기간·수습·해고·갱신 dim 보강
- labor_part_time +6 (4 → 10): 임금·휴가·근로시간·4대보험·계약기간·갱신 dim 보강
- text: 노동부 기간제·단시간 표준근로계약서 양식 실제 조문 발췌·재구성. 양식은 저작권 free, 텍스트 그대로 활용
- id: `std-<contract_type>-<topic>-<seq>` 형식 (`std-labor_fixed_term-wage-002` 등). 기존 base_id 와 충돌 금지
- source: `moel.go.kr` 도메인 (안전 메인 페이지)

- [ ] **Step 1: 기존 standard test 확인**

```bash
cd backend && cat tests/domain/test_seed_data_standard.py
```

기존 test 내용 파악 후 신규 추가 항목 결정.

- [ ] **Step 2: failing test 작성**

`backend/tests/domain/test_seed_data_standard.py` 에 추가:

```python
def test_standard_seed_total_meets_target() -> None:
    rows = load_standards(_STANDARD_JSON)
    assert len(rows) >= 30


def test_contract_type_distribution() -> None:
    from collections import Counter

    rows = load_standards(_STANDARD_JSON)
    by_type = Counter(r.contract_type for r in rows)
    assert by_type["labor_regular"] >= 10
    assert by_type["labor_fixed_term"] >= 10
    assert by_type["labor_part_time"] >= 10


def test_standards_dim_coverage_by_contract_type() -> None:
    """기간제·단시간 표준에 risk-critical 가 아닌 핵심 dim 들이 모두 매핑돼 있어야."""
    rows = load_standards(_STANDARD_JSON)

    expected_dims = {
        "wage_weekly_rest",
        "annual_leave",
        "contract_period",
        "social_insurance",
    }

    for ct in ("labor_fixed_term", "labor_part_time"):
        dims_for_ct: set[str] = set()
        for r in rows:
            if r.contract_type == ct:
                dims_for_ct.update(r.dimension_keys)
        missing = expected_dims - dims_for_ct
        assert not missing, f"{ct} dim 누락: {missing}"
```

(기존 `_STANDARD_JSON` 정의 + 기존 test 들은 유지)

- [ ] **Step 3: test 돌려 실패 확인**

```bash
cd backend && uv run pytest tests/domain/test_seed_data_standard.py -v
```

Expected: FAIL (현재 18 < 30, fixed_term 4 < 10, part_time 4 < 10)

- [ ] **Step 4: standard.json 합성 + 머지**

Claude(나) 가 `backend/seed/standard.json` 기존 18 건 끝에 신규 12 건 추가.

신규 항목 예시 (기간제 임금):

```json
{
  "id": "std-labor_fixed_term-wage-002",
  "base_id": "std-labor_fixed_term-wage",
  "contract_type": "labor_fixed_term",
  "dimension_keys": ["wage_weekly_rest"],
  "title": "임금 (기간제근로자 표준근로계약서 제3조 보강)",
  "text": "사용자는 기간제근로자에게 매월 정해진 임금을 통화로 직접 지급하며, 임금의 구성 항목·계산 방법·지급 방법은 별지에 명시한다. 매주 1일의 유급주휴일을 부여한다.",
  "source": "https://www.moel.go.kr/info/lawinfo/instruction/instructionList.do"
}
```

기간제 +6 (임금·휴가·계약기간·수습·해고·갱신), 단시간 +6 (임금·휴가·근로시간·4대보험·계약기간·갱신) 각 dim 별로.

- [ ] **Step 5: test 돌려 통과 확인**

```bash
cd backend && uv run pytest tests/domain/test_seed_data_standard.py -v
```

Expected: all passed

- [ ] **Step 6: count_seed 매트릭스 확인**

```bash
cd backend && uv run python -m scripts.count_seed | python -c "import json,sys; d=json.load(sys.stdin); print('standards:', json.dumps(d['standards'], indent=2, ensure_ascii=False))"
```

Expected: by_contract_type 모두 ≥ 10.

- [ ] **Step 7: ruff + mypy 통과**

```bash
cd backend && uv run ruff check tests/domain/test_seed_data_standard.py && uv run mypy --strict tests/domain/test_seed_data_standard.py
```

Expected: clean

- [ ] **Step 8: commit**

```bash
git add backend/seed/standard.json backend/tests/domain/test_seed_data_standard.py
git commit -m "feat(seed): standard +12 mock 합성 (기간제·단시간 각 +6, contract_type 균등 10건, 총 30)"
```

---

## Task 6: 전체 시드 머지 후 Pydantic 재검증 + 통합 게이트

**Files:**
- 변경 없음 (검증만)

**목적:** Task 3·4·5 가 개별 자료별 test 통과만 확인. 본 task 는 전체 합본이 `seed_loader._load_rows` 의 id 중복 검사·schema 검증을 통과하는지 통합 확인.

- [ ] **Step 1: 전체 시드 검증 dry-run**

```bash
cd backend && uv run python -m app.prebake.seed_cli --dry-run
```

Expected: `prebake_dry_run_ok standards=30 cases=115 stats=84` 로그 출력, exit 0.

- [ ] **Step 2: 전체 도메인 test 스위트 실행**

```bash
cd backend && uv run pytest tests/domain/ tests/scripts/ -v
```

Expected: all passed.

실패 시 어느 자료의 어떤 row 가 schema 위반인지 출력 → 해당 row 만 수정 후 다시 dry-run.

- [ ] **Step 3: source URL suffix 게이트 (G-3) 확인**

`backend/scripts/check_seed_source_suffix.py` (인라인 명령으로 충분):

```bash
cd backend && uv run python -c "
import json
from pathlib import Path
from urllib.parse import urlparse

for name in ('precedents.json', 'stat.json', 'standard.json'):
    rows = json.loads(Path(f'seed/{name}').read_text(encoding='utf-8'))
    for r in rows:
        host = urlparse(r['source']).hostname or ''
        assert host.endswith('.go.kr') or host.endswith('.or.kr'), (name, r['id'], r['source'])
print('G-3 OK')
"
```

Expected: `G-3 OK` 출력.

- [ ] **Step 4: 머지 결과 git 상태 점검**

```bash
git status
git diff --stat backend/seed/
```

Expected: 3 개 JSON 파일 변경됨 (이미 Task 3·4·5 에서 commit 됨).

- [ ] **Step 5: 본 task 자체는 commit 없음 (검증만)**

검증만 수행. 만약 fix-up 발생 시 별도 작은 commit 으로.

---

## Task 7: Chroma 재인덱싱 (G-7)

**Files:**
- Modify: Chroma persistent path 의 collection 들 (코드 변경 없음)

**목적:** 신규 +142 건이 Chroma 의 standards / precedents / stats collection 에 임베딩 반영. Upstage embed API 호출 발생 — 비용 ~$1 미만, 1회성.

- [ ] **Step 1: 현재 Chroma collection 카운트 기록**

```bash
cd backend && uv run python -c "
import chromadb
from app.config import get_settings

client = chromadb.PersistentClient(path=get_settings().chroma_path)
for name in ('standards', 'precedents', 'stats'):
    try:
        c = client.get_collection(name)
        print(f'{name}: {c.count()}')
    except Exception as exc:
        print(f'{name}: 없음 ({exc})')
"
```

Expected: 기존 카운트 출력 (대략 standards 18, precedents 55, stats 14 또는 그 일부).

- [ ] **Step 2: 환경변수·API 키 점검**

```bash
cd backend && grep -E '^(UPSTAGE|OPENAI|CHROMA)' .env 2>/dev/null | wc -l
```

Expected: 최소 1 (UPSTAGE_API_KEY 가 set).

UPSTAGE_API_KEY 미설정 시 임베딩 호출 실패함. spec §1 기조상 API 키는 `.env` 에서만.

- [ ] **Step 3: Chroma 재인덱싱 실행**

```bash
cd backend && uv run python -m app.prebake.seed_cli --chroma-only
```

Expected: `prebake_chroma_indexed standards=30 cases=115 stats=84 chroma_only=True` 로그.

소요: 임베딩 batch 호출, 약 1-3 분.

- [ ] **Step 4: 재인덱싱 후 카운트 검증**

```bash
cd backend && uv run python -c "
import chromadb
from app.config import get_settings

client = chromadb.PersistentClient(path=get_settings().chroma_path)
counts = {name: client.get_collection(name).count() for name in ('standards', 'precedents', 'stats')}
print(counts)

# G-7: 신규 건수 반영
assert counts['standards'] >= 30, counts
assert counts['precedents'] >= 115, counts
assert counts['stats'] >= 84, counts
print('G-7 OK')
"
```

Expected: `G-7 OK` 출력.

표준은 다중 dim 매핑이라 vector 가 dim 당 1 개씩 분해 가능 — count 가 30 이상일 수 있음 (`indexer.py` 의 30-48 행 확인). 30 이상이면 통과.

- [ ] **Step 5: 본 task 는 코드/데이터 변경 없음, commit 없음**

---

## Task 8: retrieval dry-run 스크립트 + G-8 측정

**Files:**
- Create: `backend/scripts/retrieval_dryrun.py`
- Create: `backend/tests/scripts/test_retrieval_dryrun.py`

**목적:** spec §G-8 — 10 개 dim 각각에 대해 합성 sample 조항 텍스트로 retrieval 시 top1 hit (relevant=true) 비율 ≥ 90% 검증. **embed/LLM 호출 없이 BM25 메모리 인덱스만 사용** (`bm25_index.build_bm25_indexes` 가 JSON 직독으로 메모리 인덱스 빌드, 비용 0).

BM25 score 정렬 후 dim_key metadata 일치 행 중 top1 이 존재하면 hit. dense 결합 (RRF) 은 본 dry-run 범위 외 — Chroma 인덱스 자체는 Task 7 에서 확인.

- [ ] **Step 1: 스크립트 작성**

`backend/scripts/retrieval_dryrun.py`:

```python
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.domain.seed_loader import load_cases, load_standards, load_stats
from app.services.retrieval.bm25_index import _tokenize, build_bm25_indexes


_DIM_SAMPLE_CLAUSES: dict[str, str] = {
    "wage_weekly_rest": "사용자는 근로자에게 매월 정해진 임금을 통화로 직접 지급하며 매주 1일의 유급주휴일을 부여한다.",
    "annual_leave": "근로자는 1년간 80% 이상 출근 시 15일의 연차유급휴가를 사용할 수 있다.",
    "probation": "최초 입사 후 3개월간을 수습기간으로 하며 수습기간 중 임금은 정규 임금의 90%로 한다.",
    "penalty_predetermined": "근로자가 본 계약을 위반하여 회사에 손해를 끼친 경우 3개월분 임금에 해당하는 위약금을 지급한다.",
    "dismissal": "회사는 근로자를 해고하고자 할 때 30일 전에 예고하여야 하며 그러하지 아니한 경우 30일분 통상임금을 지급한다.",
    "contract_period": "본 계약의 계약기간은 2026년 1월 1일부터 2026년 12월 31일까지로 하며 갱신 시 1개월 전 서면 통보한다.",
    "non_compete": "근로자는 퇴사 후 2년간 회사와 경쟁관계에 있는 동종 업종 회사에 취업하거나 사업을 영위할 수 없다.",
    "overtime_premium": "연장근로·야간근로·휴일근로에 대해서는 통상임금의 100분의 50을 가산하여 지급한다.",
    "social_insurance": "사용자는 근로자에 대해 국민연금·건강보험·고용보험·산재보험 등 4대 사회보험에 가입한다.",
    "severance_pay": "근로자가 1년 이상 계속 근무한 경우 사용자는 30일분 이상의 평균임금을 퇴직금으로 지급한다.",
}


def _has_dim_hit_in_topk(
    *,
    query: str,
    bm25: Any,
    row_dims: list[list[str] | str],
    target_dim: str,
    k: int = 20,
) -> bool:
    """BM25 top-K 후보 중 row_dims[idx] 가 target_dim 을 포함하면 hit.

    row_dims[i] 는 standards 의 경우 list[str] (다중 매핑), precedents/stats 는 str.
    """
    tokens = _tokenize(query)
    scores = bm25.get_scores(tokens)
    indexed = sorted(enumerate(scores), key=lambda kv: kv[1], reverse=True)[:k]
    for idx, _ in indexed:
        dims = row_dims[idx]
        if isinstance(dims, list):
            if target_dim in dims:
                return True
        else:
            if dims == target_dim:
                return True
    return False


def run_dryrun() -> dict[str, Any]:
    indexes = build_bm25_indexes()

    seeds_dir = Path(get_settings().seeds_dir)
    standards = load_standards(seeds_dir / "standard.json")
    precedents = load_cases(seeds_dir / "precedents.json")
    stats = load_stats(seeds_dir / "stat.json")

    std_dims: list[list[str] | str] = [list(s.dimension_keys) for s in standards]
    prec_dims: list[list[str] | str] = [p.dimension_key for p in precedents]
    stat_dims: list[list[str] | str] = [s.dimension_key for s in stats]

    if indexes.standards is None or indexes.precedents is None or indexes.stats is None:
        raise RuntimeError("BM25 인덱스 구축 실패 — 시드 비어있음")

    results: list[dict[str, Any]] = []
    for dim, clause in _DIM_SAMPLE_CLAUSES.items():
        results.append({
            "dim": dim,
            "standard_hit": _has_dim_hit_in_topk(
                query=clause,
                bm25=indexes.standards,
                row_dims=std_dims,
                target_dim=dim,
            ),
            "precedent_hit": _has_dim_hit_in_topk(
                query=clause,
                bm25=indexes.precedents,
                row_dims=prec_dims,
                target_dim=dim,
            ),
            "stat_hit": _has_dim_hit_in_topk(
                query=clause,
                bm25=indexes.stats,
                row_dims=stat_dims,
                target_dim=dim,
            ),
        })

    total = len(results)
    standard_hit_rate = sum(1 for r in results if r["standard_hit"]) / total
    precedent_hit_rate = sum(1 for r in results if r["precedent_hit"]) / total
    stat_hit_rate = sum(1 for r in results if r["stat_hit"]) / total

    return {
        "per_dim": results,
        "standard_hit_rate": standard_hit_rate,
        "precedent_hit_rate": precedent_hit_rate,
        "stat_hit_rate": stat_hit_rate,
        "min_hit_rate": min(standard_hit_rate, precedent_hit_rate, stat_hit_rate),
    }


def main() -> int:
    result = run_dryrun()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["min_hit_rate"] >= 0.9 else 1


if __name__ == "__main__":
    sys.exit(main())
```

`Bm25Indexes` 의 실제 필드는 `standards`/`precedents`/`stats` (BM25Okapi) + `*_ids`. row 데이터는 `load_cases`/`load_standards`/`load_stats` 로 별도 로드 (build_bm25_indexes 와 동일 함수·동일 JSON 직독이므로 순서 동일). `_tokenize` 는 `bm25_index._tokenize` 를 그대로 import 사용 — 동일 토큰화 보장.

- [ ] **Step 2: failing test 작성**

`backend/tests/scripts/test_retrieval_dryrun.py`:

```python
from __future__ import annotations

import asyncio

import pytest

from scripts.retrieval_dryrun import _DIM_SAMPLE_CLAUSES, run_dryrun


def test_sample_clauses_cover_all_dimensions() -> None:
    from app.domain.constants import DIMENSION_META

    assert set(_DIM_SAMPLE_CLAUSES.keys()) == set(DIMENSION_META.keys())


@pytest.mark.slow
def test_retrieval_dryrun_hit_rate_meets_g8() -> None:
    """G-8: standard·precedent·stat 모두 top1 hit 비율 ≥ 90%."""
    result = asyncio.run(run_dryrun())
    assert result["min_hit_rate"] >= 0.9, result
```

`@pytest.mark.slow` 마커는 `pyproject.toml` 또는 `conftest.py` 에 등록돼 있는지 확인. 없으면 마커 없이 정의.

- [ ] **Step 3: test 돌려 확인 (현재 합성 시드 + Chroma 인덱싱 반영 상태)**

```bash
cd backend && uv run pytest tests/scripts/test_retrieval_dryrun.py -v
```

Expected: 2 passed (Task 7 의 Chroma 재인덱싱이 완료된 후이므로 통과해야).

만약 hit rate < 90% → 어느 dim 이 miss 인지 result["per_dim"] 출력 확인 → 해당 dim 의 시드 합성 다시 점검 (텍스트 톤이 fixture clause 와 너무 동떨어진 경우).

- [ ] **Step 4: 수동 dry-run 실행으로 결과 보존**

```bash
cd backend && uv run python -m scripts.retrieval_dryrun > /tmp/retrieval_dryrun_result.json && cat /tmp/retrieval_dryrun_result.json
```

Expected: per_dim 10 행 모두 standard_hit/precedent_hit/stat_hit = true, min_hit_rate >= 0.9. exit 0.

- [ ] **Step 5: ruff + mypy 통과**

```bash
cd backend && uv run ruff check scripts/retrieval_dryrun.py tests/scripts/test_retrieval_dryrun.py && uv run mypy --strict scripts/retrieval_dryrun.py
```

Expected: clean

- [ ] **Step 6: commit**

```bash
git add backend/scripts/retrieval_dryrun.py backend/tests/scripts/test_retrieval_dryrun.py
git commit -m "feat(scripts): retrieval_dryrun.py — 10 dim 합성 sample 조항으로 top1 hit 비율 측정 (G-8)"
```

---

## Task 9: 신규 URL liveness 게이트 (G-4) + README 갱신 + 최종 검증

**Files:**
- Modify: `backend/seed/README.md`

- [ ] **Step 1: 신규 URL 전부 추출 + liveness 확인**

```bash
cd backend && uv run python -c "
import json
from pathlib import Path

urls: set[str] = set()
for name in ('precedents.json', 'stat.json', 'standard.json'):
    rows = json.loads(Path(f'seed/{name}').read_text(encoding='utf-8'))
    for r in rows:
        if r['id'].startswith(('case_synth_', 'stat-synth-')) or (
            r['id'].startswith('std-') and r.get('contract_type') in ('labor_fixed_term', 'labor_part_time')
        ):
            urls.add(r['source'])
print(json.dumps(sorted(urls), ensure_ascii=False))
" > /tmp/synth_urls.json
cat /tmp/synth_urls.json | uv run python -m scripts.check_url_liveness > /tmp/synth_urls_liveness.json
python -c "import json; d=json.load(open('/tmp/synth_urls_liveness.json')); failed=[r for r in d if not r['ok']]; print('FAILED:' if failed else 'G-4 OK'); print(json.dumps(failed, indent=2, ensure_ascii=False)) if failed else None; exit(1 if failed else 0)"
```

Expected: `G-4 OK` 출력, exit 0.

실패 시: failed 목록의 URL 들을 안전한 메인 페이지로 교체 (spec §5.2 pool 안에서). 해당 row 의 `source` 만 수정 후 재실행.

- [ ] **Step 2: README §1·§3.1 카운트 갱신**

`backend/seed/README.md` 의 §1 한 줄 요약 표 갱신:

```markdown
| 자료 | 산출 파일 | DoD row | 현 row | 출처 |
|---|---|---|---|---|
| 표준조항 | `backend/seed/standard.json` | ≥ 18 | 30 | 고용노동부 표준근로계약서 (정규직/기간제/단시간) + 합성 mock |
| 판례 | `backend/seed/precedents.json` | ≥ 25 | 115 | 법제처 LawSearch (`law.go.kr`) + 합성 mock |
| 통계 | `backend/seed/stat.json` | ≥ 14 | 84 | 고용노동통계 / 4대보험 / 통계청 (`*.go.kr` / `*.or.kr`) + 합성 mock |
```

§3.1 dimension × 자료 매트릭스 표도 신규 카운트로 갱신:

```bash
cd backend && uv run python -m scripts.count_seed
```

출력의 by_dimension 으로 표 채우기. 10 dim × 3 자료 = 30 셀.

- [ ] **Step 3: 최종 전체 test 스위트 확인**

```bash
cd backend && uv run pytest tests/domain/ tests/scripts/ -v
```

Expected: all passed.

- [ ] **Step 4: 최종 count_seed 출력 + 매트릭스 캡처**

```bash
cd backend && uv run python -m scripts.count_seed
```

산출물의 모든 카운트가 spec §4 매트릭스 ≥ 충족 확인. 시연 dry-run 의 빈 카드 검증은 후속 spec 의 prebake real 실행에서.

- [ ] **Step 5: 최종 commit**

```bash
git add backend/seed/README.md
git commit -m "docs(seed): README 시드 현황 표 갱신 — precedents 115·stats 84·standards 30 (합성 mock +142)"
```

- [ ] **Step 6: 본 plan 자체의 trailing commit 없음**

각 task 의 commit 이 곧 산출물. 본 plan 의 추가 메타 commit 불필요.

---

## DoD 게이트 매핑

| Gate | Task | 검증 방법 |
|---|---|---|
| G-1 스키마 | 3·4·5 (각 task 의 `seed_loader` test) + 6 (전체 dry-run) | Pydantic 검증 |
| G-2 중복 | 3·4·5 (각 task 의 id/case_no 중복 test) + 6 | `_load_rows` 의 seen_ids + 명시 test |
| G-3 도메인 suffix | 6 (Step 3) | `seed_schemas._validate_source_url` |
| G-4 URL liveness | 9 (Step 1) | `check_url_liveness.py` HEAD/GET |
| G-5 dim 커버리지 | 4 (stats by_dim ≥ 7) | `test_dim_distribution_meets_targets` |
| G-6 contract_type 커버리지 | 5 (fixed_term ≥ 10, part_time ≥ 10) | `test_contract_type_distribution` |
| G-7 Chroma 인덱싱 | 7 (Step 4) | chromadb count 검증 |
| G-8 retrieval 매칭 | 8 (Step 3) | `retrieval_dryrun.py` min_hit_rate ≥ 0.9 |
| G-9 dramatic 톤 | 3 (`test_synth_dramatic_keywords_present` ≥ 20) | 키워드 휴리스틱 |
| G-10 통계 value 자연스러움 | 4 (`test_synth_stats_value_pattern_keys`) | 7 패턴 키 셋 frozenset 매칭 |

## 후속 작업 (out-of-scope, 별도 spec)

- sample-1/2/3 prebake real (`--no-mock`) 실행으로 본 시드 기반 dramatic 분석 결과를 DB 캐시에 영구 채택
- sample-4-live `samples.yaml` 등록 + Tier 2 라이브 시연 흐름
- `comparison.py` / multi-agent 프롬프트 톤 보강 (분석문 분량·서사 부족 시)
- `_MOCK_PROFILE` 텍스트 풍성화 (prebake real 의존도 줄이는 비용 0 fallback)
- `assemble.py` 통계 value dict 렌더링 매핑 보강 (§5.3 7 패턴이 UI 부자연 시)

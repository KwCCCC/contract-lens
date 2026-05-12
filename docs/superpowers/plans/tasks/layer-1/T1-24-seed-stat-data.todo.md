---
name: T1-24-seed-stat-data
layer: 1
spec_refs: [spec-15 §10.4]
depends_on: [T1-17-domain-seed-loader]
status: todo
---

# T1-24 — stat.json ≥5 통계 (수습 평균 / 연차 등, year DESC, industry 일관)

**Goal:** `data/seeds/stat.json` 에 ≥5 통계 row 실데이터. 수습 평균기간 / 연차 평균 / 임금 분포 등. year DESC, industry 라벨 일관. 출처 = `.go.kr` (KOSIS, 통계청, 고용부).

## Files

- Create: `data/seeds/stat.json`

## Acceptance test

```bash
test -f data/seeds/stat.json
jq 'length' data/seeds/stat.json | awk '$1 >= 5'
jq -r '.[].source' data/seeds/stat.json | grep -v -E '\.go\.kr|\.or\.kr' && exit 1 || true
jq -r '.[].id' data/seeds/stat.json | sort | uniq -d | wc -l | awk '$1 == 0'
# year 는 4자리 정수
jq -r '.[].year' data/seeds/stat.json | grep -v -E '^(19|20)[0-9]{2}$' && exit 1 || true
```

```python
# tests/domain/test_seed_data_stat.py
from pathlib import Path
from app.domain.seed_loader import load_stats

def test_stat_seed_loadable():
    rows = load_stats(Path('data/seeds/stat.json'))
    assert len(rows) >= 5

def test_year_is_int():
    rows = load_stats(Path('data/seeds/stat.json'))
    for r in rows:
        assert isinstance(r.year, int)
        assert 2000 <= r.year <= 2030

def test_industry_label_consistent():
    # 같은 industry 키가 동일한 표기로 반복되어야 함 (예: '제조업' 과 '제조' 혼용 금지)
    rows = load_stats(Path('data/seeds/stat.json'))
    industries = {r.industry for r in rows}
    # 단순 set 사이즈 검증 — 의미적 일관성은 수동 검증
    assert all(isinstance(i, str) and len(i) > 0 for i in industries)

def test_dimension_key_in_meta():
    from app.domain.constants import DIMENSION_META
    rows = load_stats(Path('data/seeds/stat.json'))
    for r in rows:
        assert r.dimension_key in DIMENSION_META
```

## DoD

- [ ] G-1: acceptance test 통과
- [ ] G-2: T1-17 seed_loader 로 raise 없이 로드, T1-18 indexer 적재 성공
- [ ] G-3: 모든 source URL 이 `.go.kr` / `.or.kr` 로 끝남
- [ ] G-4: spec-15 §10.4 — row ≥ 5, year 가 int + DESC 정렬 가능, industry 라벨 *내부 일관성* (수동 검증)

## Implementation pointer

- spec-15 §10.4 권장 통계 row:
  - 수습 평균기간 (probation) — 출처 KOSIS 또는 사람인 데이터 (.go.kr 필수)
  - 연차 평균 사용일 (annual_leave) — 고용노동부 사업체노동력조사
  - 월평균 임금 (wage) — 통계청 경제활동인구조사
  - 주당 평균 근로시간 (working_hours) — 통계청
  - 해고 예고 비율 (termination_notice) — 고용부 노동시장조사 또는 비례 통계
- 각 row 구조:
  ```json
  {
    "id": "stat-probation-2024",
    "dimension_key": "probation",
    "industry": "전산업",
    "year": 2024,
    "value": {
      "average_days": 90,
      "median_days": 90,
      "sample_size": 12000
    },
    "source": "https://kosis.go.kr/statHtml/statHtml.do?orgId=..."
  }
  ```
- value 는 dict, dimension 별 의미 있는 통계량 (평균/중위값/표본수 등)
- industry 표기 통일 안: `"전산업"` / `"제조업"` / `"서비스업"` 중 선택 (혼용 금지)
- year 는 가능한 최신 연도 (2023~2024) 우선

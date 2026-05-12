# Spec 6 — Domain Schema (도메인 자료 데이터 모델)

## 0. 개요

spec-15 (domain-knowledge) 가 산출한 seed JSON 3종 (`standard_clauses.json` / `precedents.json` / `stats.json`) 과 Sample PDF 측 메타 (`samples.yaml`) 를 Pydantic / SQLModel / Chroma 세 layer 에 어떻게 표현·영속할지 정의한다. 본 spec 의 산출은 prebake (spec-1 §9) 가 적재 대상 스키마로 사용하고, spec-9 (comparison-engine) 가 retrieve 대상 스키마로 사용한다.

본 spec 은 *데이터 모델 layer* 만 다룬다 — 런타임 retrieval algorithm (BM25 / Dense / RRF / Reranker) 은 spec-9 영역.

## 1. Decision log

| ID | 결정 항목 | 선택 | 이유 |
|---|---|---|---|
| D-1 | seed JSON ↔ DB ↔ Chroma 의 모델 stratification | 자료별 SQLModel 3종 단일 클래스 (Pydantic 측 = ORM 측 = seed 검증) + Chroma 는 별개 dict | spec-15 §11 필드 = DB 컬럼 1:1, 분리 layer 의 가치 미발현. SQLModel stack 일관성. Chroma 는 ORM 아니라 별개 자연 |
| D-2 | standard 의 `dimension_keys: list` 영속 형태 | SQLite JSON 컬럼 + SQLModel `Column(JSON)` | row 수 작아 join 정규화 이점 미발현. Pydantic list ↔ JSON round-trip 자연. spec-9 가 메모리 후처리 |
| D-3 | Chroma collection 구성 | 자료별 분리 3개 (`standards` / `precedents` / `stats`) + standard 는 row 복제 (1 vector × N dimension metadata) | 자료별 embedding 입력 텍스트 다름, spec-9 의 retrieve wrapper 1:1. Chroma metadata list 미지원 우회를 row 복제로 캡슐화 |
| D-4 | ID/PK + dimension_key enum 강제 | string id 그대로 PK + Python `Literal` + `DIMENSION_META` 상수 | join 패턴 없음, id 명료성 우선. dimension 10개 고정 + 수동 SQL INSERT 시나리오 없음 → Pydantic 검증 + prebake §11.3 backstop 충분 |
| D-5 | seed → DB 재적재 정책 | 자료 3종 Full rebuild + sample reports skip-if-exists | 자료 3종 Embedding 비용 ~$0.0003·~30초 미미, 결정성 우선. sample 분석 파이프라인은 비싸 멱등 skip |
| D-6 | `standards` Chroma row 복제 후 dedup (§5.5) | 카드 dimension 일치 metadata 필터 후 base_id 단위 dedup, base_id 는 metadata read (split 미사용) | 동일 base_id × N dimension row 가 동일 score 로 등장 → first-seen 시 근거 dimension 어긋남. id format split 은 id 가 의미 운반자가 되어 fragile |
| D-7 | `stats` / `precedents` 후처리 룰 (§5.6 / §5.7) | stats = year DESC 정렬 + industry display, precedents = vector top-1 + court/decided_at display, contract_type / industry / court 모두 filter 미적용 | contract_type 정책과 일관 — 추정 stage 없음 + 헤더 라벨 맥락. 통계는 최신 우선, 판례는 판시 적합도 우선 |
| D-8 | embedding 모델 일관성 룰 (§5.8) | 본 spec 가 *양 측 동일 모델 호출* 만 박고 모델 선택은 spec-7 위임 | vector space 일관성 — 본 spec 가 reference 측을 정의했으니 일관성 룰도 본 spec 영역 |
| D-9 | prebake 실행 모델 (§7.0) | backend 가 가동 중이 아닌 환경 전제 — 로컬 또는 서버 backend 정지 후 산출물 영속 디스크 복사 | 부분 실패가 *로컬 한 곳* 에만 발생 → 서버 사용자 노출 갭 없음. release step / startup hook 의 복잡도 회피 |
| D-10 | cross-row id 중복 검사 정책 (§7.1) | Pydantic validate 직후 자료별 id set 검사 → 중복 시 abort (exit 1) | row 단위 검증 사각지대. SQLite IntegrityError catch 는 row 식별 어려움. 자료 quality 압박이 fail-fast 룰로 강제 |

## 2. Scope

### 2.1 포함

- 도메인 자료 3종 (standard / case / stat) 의 Pydantic / SQLModel 클래스 정의
- 자료 3종의 SQLite 테이블 DDL + 인덱스
- 자료 3종의 Chroma collection 구성 (collection 명 / embedding 입력 텍스트 / metadata 키 / row 복제 패턴)
- `DimensionKey` Literal + `DIMENSION_META` 상수 (label_ko / risk_critical) — spec-9 prompt + spec-13 4단 패널 헤더의 공통 SSOT
- prebake 적재 흐름 (자료 3종 Full rebuild + sample skip)
- spec-15 §11.3 검증 룰의 Pydantic field validator 구현 형태

### 2.2 제외 (다른 spec)

| 영역 | 위임 |
|---|---|
| 자료 큐레이션 절차 (Document Parse / IE / 사람 검수 / 법제처 OpenAPI) | spec-15 |
| Sample PDF 산출 (HTML → Playwright → PDF) | spec-15 §10 |
| seed JSON DB 적재 *스크립트 코드* (`scripts/prebake_seed.py`) | spec-1 §9 (본 spec 가 *스키마 입력 + 흐름 룰* 만 정의) |
| BM25 / Dense / RRF / Reranker 알고리즘 | spec-9 |
| dimension 별 risk weight | spec-9 |
| dimension 미매핑 카드 처리 룰 | spec-9 |
| 4단 비교 패널 카드 단위 룰 (카드 = 사용자 조항, dimension = metadata 태그) | spec-9 (spec-15 §4 가 정책 고정) |
| 미가용 라벨 한국어 문구 톤 | spec-13 |
| samples / reports / cache_entries / jobs / aggregated_stats / cost_events 테이블 | spec-3 |
| Alembic migration 운영 | spec-3 §7 |

## 3. Pydantic / SQLModel 클래스

### 3.1 `DimensionKey` Literal + `DIMENSION_META`

`backend/src/app/domain/dimensions.py`:

```python
from typing import Literal, TypedDict

DimensionKey = Literal[
    "wage_weekly_rest",
    "annual_leave",
    "probation",
    "penalty_predetermined",
    "dismissal",
    "contract_period",
    "non_compete",
    "overtime_premium",
    "social_insurance",
    "severance_pay",
]

class DimensionMeta(TypedDict):
    label_ko: str
    risk_critical: bool

DIMENSION_META: dict[DimensionKey, DimensionMeta] = {
    "wage_weekly_rest":      {"label_ko": "임금·주휴수당",        "risk_critical": False},
    "annual_leave":          {"label_ko": "연차유급휴가",          "risk_critical": False},
    "probation":             {"label_ko": "수습기간",              "risk_critical": False},
    "penalty_predetermined": {"label_ko": "위약금·손해배상 예정", "risk_critical": True},
    "dismissal":             {"label_ko": "해고예고·해고사유",    "risk_critical": True},
    "contract_period":       {"label_ko": "계약기간·갱신",         "risk_critical": False},
    "non_compete":           {"label_ko": "경업금지",              "risk_critical": True},
    "overtime_premium":      {"label_ko": "가산수당",              "risk_critical": False},
    "social_insurance":      {"label_ko": "4대보험",               "risk_critical": False},
    "severance_pay":         {"label_ko": "퇴직금",                "risk_critical": False},
}

DIMENSION_KEYS_TUPLE: tuple[DimensionKey, ...] = tuple(DIMENSION_META.keys())
```

본 모듈이 dimension 의 *코드 측 SSOT*. spec-9 prompt 변수, spec-13 4단 패널 헤더, spec-3 `aggregated_stats.dimension_key` 검증 모두 이 dict import.

### 3.2 공통 검증자 모듈

`backend/src/app/domain/validators.py`:

```python
from datetime import date
from urllib.parse import urlparse

OFFICIAL_HOST_SUFFIXES: tuple[str, ...] = (".go.kr", ".or.kr")

def validate_official_url(url: str) -> str:
    """spec-15 §11.3 룰 5 — host suffix 공식 출처만."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host in {"go.kr", "or.kr"} or any(host.endswith(s) for s in OFFICIAL_HOST_SUFFIXES):
        return url
    raise ValueError(f"non-official host: {host}")

def validate_iso_date(value: str | date) -> date:
    """spec-15 §11.3 룰 6 — ISO8601."""
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)
```

### 3.3 `StandardClause` (table=True)

`backend/src/app/domain/models.py`:

```python
from typing import Optional, Literal
from sqlmodel import SQLModel, Field, Column
from sqlalchemy.dialects.sqlite import JSON
from pydantic import field_validator
from datetime import date
from app.domain.dimensions import DimensionKey, DIMENSION_KEYS_TUPLE
from app.domain.validators import validate_official_url, validate_iso_date

class StandardClause(SQLModel, table=True):
    __tablename__ = "standard_clauses"

    id: str = Field(primary_key=True)  # std_<contract_type>_<clause_number>
    source_type: Literal["standard"] = "standard"
    source_url: str
    source_title: str
    source_published_at: date
    source_locator: str  # 조항번호 (사람 친화)

    contract_type: str  # "regular" | "fixed_term" | "part_time"
    clause_number: str
    clause_title: str
    clause_text: str
    dimension_keys: list[DimensionKey] = Field(sa_column=Column(JSON, nullable=False))

    @field_validator("id")
    @classmethod
    def _id_prefix(cls, v: str) -> str:
        if not v.startswith("std_"):
            raise ValueError("standard id must start with 'std_'")
        return v

    @field_validator("source_url")
    @classmethod
    def _official(cls, v: str) -> str:
        return validate_official_url(v)

    @field_validator("source_published_at", mode="before")
    @classmethod
    def _iso(cls, v):
        return validate_iso_date(v)

    @field_validator("dimension_keys")
    @classmethod
    def _dim_in_enum(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("dimension_keys must be ≥1")
        for k in v:
            if k not in DIMENSION_KEYS_TUPLE:
                raise ValueError(f"unknown dimension_key: {k}")
        return v

    @field_validator("contract_type")
    @classmethod
    def _contract_type(cls, v: str) -> str:
        allowed = {"regular", "fixed_term", "part_time"}
        if v not in allowed:
            raise ValueError(f"contract_type must be one of {allowed}")
        return v
```

### 3.4 `Precedent` (table=True)

```python
class Precedent(SQLModel, table=True):
    __tablename__ = "precedents"

    id: str = Field(primary_key=True)  # case_<case_number_normalized>
    source_type: Literal["case"] = "case"
    source_url: str
    source_title: str
    source_published_at: date
    source_locator: str  # 사건번호

    case_number: str
    court: str
    decided_at: date
    title: str
    summary: str
    key_holding: str
    dimension_key: DimensionKey  # 단일

    @field_validator("id")
    @classmethod
    def _id_prefix(cls, v: str) -> str:
        if not v.startswith("case_"):
            raise ValueError("case id must start with 'case_'")
        return v

    @field_validator("source_url")
    @classmethod
    def _official(cls, v: str) -> str:
        return validate_official_url(v)

    @field_validator("source_published_at", "decided_at", mode="before")
    @classmethod
    def _iso(cls, v):
        return validate_iso_date(v)
```

(`dimension_key: DimensionKey` Literal 자체가 Pydantic 의 enum 검증을 제공하므로 별도 validator 불필요.)

### 3.5 `Stat` (table=True)

```python
class Stat(SQLModel, table=True):
    __tablename__ = "stats"

    id: str = Field(primary_key=True)  # stat_<metric>_<year>
    source_type: Literal["stat"] = "stat"
    source_url: str
    source_title: str
    source_published_at: date
    source_locator: str  # dataset ID / 표 번호

    metric_name: str
    value_numeric: float
    value_unit: str
    value_label: str  # 사람 친화 표기 (예: "10.4일")
    industry: Optional[str] = None  # NULL 허용 — "전체" 의도면 None
    year: int
    dimension_key: DimensionKey

    @field_validator("id")
    @classmethod
    def _id_prefix(cls, v: str) -> str:
        if not v.startswith("stat_"):
            raise ValueError("stat id must start with 'stat_'")
        return v

    @field_validator("source_url")
    @classmethod
    def _official(cls, v: str) -> str:
        return validate_official_url(v)

    @field_validator("source_published_at", mode="before")
    @classmethod
    def _iso(cls, v):
        return validate_iso_date(v)
```

## 4. SQLite 스키마 (DDL 윤곽)

SQLModel `create_all` 또는 Alembic migration 산출. 본 spec 가 *구조* 만 정의, 실제 migration 파일은 spec-3 §7 절차에 따라 생성.

### 4.1 `standard_clauses`

| 컬럼 | 타입 | 제약 |
|---|---|---|
| id | TEXT | PK |
| source_type | TEXT | NOT NULL, "standard" 고정 |
| source_url | TEXT | NOT NULL |
| source_title | TEXT | NOT NULL |
| source_published_at | DATE | NOT NULL |
| source_locator | TEXT | NOT NULL |
| contract_type | TEXT | NOT NULL |
| clause_number | TEXT | NOT NULL |
| clause_title | TEXT | NOT NULL |
| clause_text | TEXT | NOT NULL |
| dimension_keys | JSON | NOT NULL (list[str]) |

### 4.2 `precedents`

| 컬럼 | 타입 | 제약 |
|---|---|---|
| id | TEXT | PK |
| source_type | TEXT | NOT NULL, "case" 고정 |
| source_url | TEXT | NOT NULL |
| source_title | TEXT | NOT NULL |
| source_published_at | DATE | NOT NULL |
| source_locator | TEXT | NOT NULL |
| case_number | TEXT | NOT NULL |
| court | TEXT | NOT NULL |
| decided_at | DATE | NOT NULL |
| title | TEXT | NOT NULL |
| summary | TEXT | NOT NULL |
| key_holding | TEXT | NOT NULL |
| dimension_key | TEXT | NOT NULL |

### 4.3 `stats`

| 컬럼 | 타입 | 제약 |
|---|---|---|
| id | TEXT | PK |
| source_type | TEXT | NOT NULL, "stat" 고정 |
| source_url | TEXT | NOT NULL |
| source_title | TEXT | NOT NULL |
| source_published_at | DATE | NOT NULL |
| source_locator | TEXT | NOT NULL |
| metric_name | TEXT | NOT NULL |
| value_numeric | REAL | NOT NULL |
| value_unit | TEXT | NOT NULL |
| value_label | TEXT | NOT NULL |
| industry | TEXT | NULL |
| year | INTEGER | NOT NULL |
| dimension_key | TEXT | NOT NULL |

### 4.4 인덱스

| 테이블 | 인덱스 | 컬럼 | 목적 |
|---|---|---|---|
| precedents | idx_precedents_dim | (dimension_key) | spec-9 가 dimension 별 candidate 선조회 시 |
| stats | idx_stats_dim | (dimension_key) | 동일 |
| stats | idx_stats_dim_year | (dimension_key, year DESC) | 최신 통계 우선 정렬 |

`standard_clauses` 는 dimension_keys 가 JSON 이라 인덱스 부재 — spec-9 가 메모리 후처리.

## 5. Chroma collection 구성

### 5.1 collection 3종

| collection 명 | 자료 | 추가 row 패턴 |
|---|---|---|
| `standards` | `standard_clauses` | **row 복제** — 1 조항이 N dimension 매핑이면 N row (vector 동일, metadata dimension_key 만 다름) |
| `precedents` | `precedents` | 1 row 1 vector |
| `stats` | `stats` | 1 row 1 vector |

Chroma metadata 는 scalar 만 지원하므로 standard 의 list 처리는 row 복제로 해결. embedding API 호출은 unique 텍스트당 1회 — 1 standard 조항이 3 dimension 이면 1 embedding 호출 + Chroma `add(ids=[std_x__dim_a, std_x__dim_b, std_x__dim_c], embeddings=[v, v, v], metadatas=[{dim_a}, {dim_b}, {dim_c}])`.

### 5.2 row 복제 시 Chroma id 규약

`<base_id>__<dimension_key>`. 예: `std_regular_clause_3__wage_weekly_rest`. Chroma id 는 *unique key 보장* 용도만 — 의미 추출 (base_id 식별) 은 후처리 시점에 `result.metadata['base_id']` 로 read (§5.5 의 후처리 룰 참고). Chroma id format 자체를 코드가 split 해서 의미 추출하지 않음 (id format 의존 회피).

`precedents` / `stats` 는 base_id (`case_*` / `stat_*`) 그대로.

### 5.3 embedding 입력 텍스트

| collection | 입력 텍스트 (concat) |
|---|---|
| standards | `f"{clause_title}\n{clause_text}"` |
| precedents | `f"{title}\n{summary}\n{key_holding}"` |
| stats | `f"{metric_name} {value_label} {industry or '전체'} ({year})"` |

스토리지 측 `documents` 필드에 동일 텍스트 영속 (Chroma 가 BM25 hybrid 시 사용 가능 — spec-9 결정).

### 5.4 metadata 키

| collection | metadata |
|---|---|
| standards | `{base_id, dimension_key, contract_type, source_type: "standard"}` |
| precedents | `{id, dimension_key, court, decided_at_iso, source_type: "case"}` |
| stats | `{id, dimension_key, year, industry_or_total, source_type: "stat"}` |

`decided_at_iso` / `industry_or_total` 은 sortable / filterable scalar 로 가공한 값 (date → ISO 문자열, None → 문자열 "all"). spec-9 가 *최신 우선* 또는 *업종 일치 우선* filter 시 사용.

### 5.5 `standards` Chroma query 후처리 룰 (row 복제의 직접 결과)

본 spec 가 §5.1 에서 row 복제 패턴을 결정한 직접 결과로, *모든 standards 호출처가 동일한 dedup 룰* 을 따라야 한다. 본 룰은 spec-9 에 위임하지 않고 본 spec 에서 고정한다 — spec-9 retrieve 는 본 룰을 *전제* 로 한다.

**룰**:

1. `standards.query(query_texts=[<card_text>], n_results=K)` 호출 (K = spec-9 결정, 본 spec 미정). **contract_type 은 filter 키로 사용하지 않음** — 사용자 계약 종류는 추정/입력 stage 없이 종류 무관 검색
2. 결과를 `metadata.dimension_key == <card_dimension>` 로 **필터링**
3. 필터링 후 동일 `base_id` 그룹 안에서 **임의 1 row 채택** (Chroma 가 같은 vector 에 동일 score 를 반환하므로 그룹 내 어느 row 든 동일)
4. 필터링 결과가 비면 → 4단 패널 standard 셀 *미가용* (spec-13 한국어 라벨)

**contract_type 의 사용처 명시**: Chroma metadata 의 `contract_type` 은 *filter 가 아니라 display 용도*. 4단 패널 "표준" 셀 헤더에 종류 라벨 (예: "정규직 표준 §3") 노출 — 사용자가 매칭된 표준이 어느 종류인지 *맥락 파악* 가능. 종류별 정확한 매칭 (정규직 사용자에게 정규직 표준만) 은 본 시연 timeframe 에 미도입 — vector similarity 가 *대체로* 같은 종류를 매칭하는 자연 정렬에 의존 + 종류 라벨이 맥락 정정 역할.

**근거 (미주)**: standards collection 의 row 복제는 동일 vector × N 매핑 dimension 으로 row 가 늘어난 것이라, 한 query 결과에 동일 `base_id` 의 N row 가 *동일 score* 로 함께 등장한다. 후처리 단계가 *카드의 dimension* 과 일치하는 metadata 의 row 만 살리고 base_id 단위 dedup 을 해야 4단 패널의 "표준" 셀 *근거 dimension* 이 카드 dimension 과 정합한다. first-seen dedup 은 채택될 metadata 의 dimension 이 카드와 어긋날 수 있어 금지.

`base_id` 추출: 후처리 시점에 `result.metadata['base_id']` 로 직접 read. Chroma id (`<base_id>__<dimension_key>`) 의 format 을 split 해서 추출하지 않음 — id 는 *unique key 보장* 역할만, *의미 운반자* 는 metadata. 헬퍼 모듈 (`chroma_ids.py`) 불필요.

### 5.6 `stats` Chroma query 후처리 룰

1. `stats.query(query_texts=[<card_text>], n_results=K)` — **industry filter 미적용**, 사용자 업종 추정 stage 없음
2. 결과를 `metadata.dimension_key == <card_dimension>` 로 필터링
3. 같은 dimension 의 row 가 다수면 **`metadata.year` DESC 로 정렬**, 동점 시 vector similarity 우선
4. top-1 채택, 비면 stat 셀 *미가용* (spec-13 한국어 라벨)

**year / industry 의 사용처 명시**: `year` 는 정렬 키 + display (헤더 라벨), `industry_or_total` 은 *filter 가 아니라 display 용도* (4단 패널 stat 셀 헤더에 "전체 평균 10.4일 (2023, 사업체노동력조사)" 또는 "IT 업계 평균 12.1일" 형태로 맥락 표시). contract_type 정책과 일관 — *추정 stage 없음 + vector 자연 정렬 + 헤더 라벨* 패턴.

### 5.7 `precedents` Chroma query 후처리 룰

1. `precedents.query(query_texts=[<card_text>], n_results=K)` — court / decided_at filter 미적용
2. 결과를 `metadata.dimension_key == <card_dimension>` 로 필터링
3. top-1 채택 — vector similarity 정렬만, *최신 우선 sort 없음* (판례는 *판시 핵심 적합도* 가 *판결 연도* 보다 가치 큼)
4. 비면 precedent 셀 *미가용*

`court` / `decided_at_iso` 는 display 용도 (4단 패널 헤더 "대법원 2018다12345 (2018.09.15)").

### 5.8 embedding 모델 일관성 룰

본 spec 의 Chroma collection 3종 (`standards` / `precedents` / `stats`) 은 prebake 시점 Upstage Embedding API 호출로 vector 적재. spec-9 의 라이브 retrieve 도 **동일 모델 endpoint** 호출이 필수 — 양 측 vector space 일관성이 보장되지 않으면 distance score 가 무의미해져 query 결과가 사실상 random 으로 깨진다.

**책임 분담**:

| 항목 | 책임 spec |
|---|---|
| Upstage Embedding 모델 *선택* (모델 명 / endpoint / passage-query 분리 여부) | spec-7 |
| reference 측 (prebake) 적재 *입력 텍스트* | 본 spec §5.3 |
| query 측 (라이브) *입력 텍스트* 가공 | spec-9 |
| **양 측 동일 모델 호출 일관성 룰** | **본 spec (본 §5.8)** |

spec-7 결정이 *query/passage 분리 모델* 이면:
- prebake 의 standards/precedents/stats 적재 = **passage 측** endpoint
- spec-9 의 라이브 query = **query 측** endpoint

spec-7 결정이 *단일 모델* 이면 양 측 동일 endpoint. 어느 경우든 spec-9 의 호출 엔드포인트는 본 spec 의 prebake 적재 엔드포인트와 짝을 맞춰야 함.

## 6. seed JSON ↔ Pydantic 매핑

### 6.1 prebake 시 검증 흐름

`scripts/prebake_seed.py` (spec-1 §9) 가 본 spec 의 Pydantic 모델을 import 해서:

```python
for line in standard_clauses_json["items"]:
    try:
        row = StandardClause.model_validate(line)
    except ValidationError as e:
        log.warning("standard row skipped", id=line.get("id"), err=str(e))
        continue
    session.add(row)
session.commit()
```

검증 룰은 spec-15 §11.3 의 6 룰이 Pydantic field validator 로 전수 매핑됨:

| spec-15 §11.3 룰 | 본 spec 구현 위치 |
|---|---|
| 1. JSON parse 성공 | prebake script 측 try/except (본 spec 외) |
| 2. 공통 필드 NOT NULL | Pydantic field type (Optional 아닌 것) |
| 3. dimension 매핑 검증 | `DimensionKey` Literal + standard 의 `_dim_in_enum` validator |
| 4. source_type 검증 | Pydantic `const=True` 필드 |
| 5. source_url host suffix | `validate_official_url` |
| 6. source_published_at ISO8601 | `validate_iso_date` + Pydantic `date` 타입 |

룰 1 만 spec-1 §9 prebake 스크립트 영역, 나머지 5 룰은 본 spec 의 Pydantic 모델이 모두 흡수.

### 6.2 미통과 row 처리

`ValidationError` 발생 시 prebake script 가 row skip + `WARN` 로그 (`log.warning("...", id=..., err=...)`). prebake 전체는 abort 하지 않음 — 다른 row 계속 적재. 시연 직전 확인은 prebake stdout WARN line 갯수.

## 7. prebake 적재 흐름 (D-5 절차)

### 7.0 prebake 실행 모델 (전제)

prebake 는 *backend 가 가동 중이지 않은 환경* 에서 실행한다. 운영 전제는 두 가지 — (1) 로컬 개발 머신, (2) 서버측에서 backend 가 정지된 상태. backend 가 가동된 상태에서 prebake 가 동시 실행되면 cross-store 갭 (SQLite 적재 성공 후 Chroma 적재 실패 등) 이 사용자에게 노출될 수 있음. spec-1 §7 의 deploy 절차가 이 전제를 enforce.

**권장 운영 흐름**: 로컬에서 prebake 성공 확인 후 산출물 (SQLite db 파일 + Chroma 디렉토리) 을 서버 영속 디스크에 복사 → backend 시작. 시연 자료는 prebake 마다 변하지 않으므로 *한 번 복사하면 시연까지 유지*. cross-store 부분 실패가 발생할 수 있는 곳은 *로컬 한 곳뿐* — 부분 실패 상태로는 서버에 올리지 않으면 그만.

deploy 자동화 (release command / 영속 디스크 mount 경로 / rsync 절차) 는 spec-1 §7 위임.

### 7.1 prebake 스크립트 단계

spec-1 §9 prebake 스크립트의 단계 (본 spec 는 *흐름 룰* + *입력 스키마* 만, 실제 코드는 spec-1 §9 + Plan 단계).

```
prebake_seed.py
├── 1. Pydantic 검증 + cross-row id 검사
│   ├── load standard_clauses.json → [StandardClause(...)] (검증 통과 row 만)
│   ├── load precedents.json       → [Precedent(...)]
│   ├── load stats.json            → [Stat(...)]
│   └── 자료별 id set 누적 → 중복 발견 시 stderr ERROR + exit 1 (자료 적재 진입 전 abort)
├── 2. SQLite Full rebuild (자료 3종만, sample 측 미터치)
│   ├── DELETE FROM standard_clauses
│   ├── DELETE FROM precedents
│   ├── DELETE FROM stats
│   ├── INSERT 검증 통과 row
│   └── COMMIT (자료별 트랜잭션 — 한 자료 실패 시 그 자료만 롤백, exit 1)
├── 3. Chroma Full rebuild (3 collection)
│   ├── 자료별: client.delete_collection(name)
│   ├──         client.create_collection(name, embedding_function=None)  # external embedding
│   ├──         Upstage Embedding API batch (자료별 1 batch, ≤100 row)
│   └──         collection.add(ids, embeddings, metadatas, documents)
│       └── standards 는 row 복제 (5.1) — embedding 은 unique 텍스트당 1회
└── 4. Sample reports prebake (skip-if-exists)
    ├── samples.yaml parse → [(sample_id, prebaked_report_id, pdf_path)]
    ├── 각각:
    │   ├── SELECT id FROM reports WHERE id = prebaked_report_id
    │   ├── exist → skip (stdout INFO)
    │   └── absent → 분석 파이프라인 1회 (spec-8 run_pipeline) → reports INSERT
    └── 트랜잭션은 sample 별 (한 sample 실패 시 그 sample 만 롤백, 다른 sample 계속)
```

### 7.2 트랜잭션 경계 요약

| 단계 | 경계 | 실패 시 |
|---|---|---|
| SQLite 자료 3종 INSERT | 자료별 (3 트랜잭션) | 해당 자료만 롤백 + exit 1 (다른 자료는 잔존 가능 — 운영자가 stdout 확인 후 재실행) |
| Chroma collection 재구축 | collection 별 (3 작업) | drop 후 add 중간 실패 시 그 collection 만 빈 상태로 잔존 — 재실행 시 다시 drop+create 라 결정적 회복 |
| Sample reports | sample 별 (3 트랜잭션) | 해당 sample 만 reports row 부재 → 다음 prebake 가 skip 조건 미충족 → 재시도 |

### 7.3 prebake 종료 코드

- exit 0: 자료 3종 적재 + Chroma 3 collection 적재 + sample 3건 적재 모두 성공
- exit 1: 1개 이상 자료 / collection / sample 실패. stdout 에 ERROR 라인 dump

운영자 (시연 담당) 가 시연 전 prebake stdout 의 WARN / ERROR 갯수 확인.

## 8. 의존

- 본 spec 가 의존: spec-3 (data model 인프라 — 자료 3 테이블이 spec-3 의 5+1 테이블에 추가됨), spec-15 (seed JSON 필드 표 + dimension 10 enum + 자료별 산출 절차)
- 본 spec 에 의존: spec-1 §9 (prebake 스크립트), spec-9 (retrieve 시 본 spec 의 모델 import), spec-13 (DIMENSION_META.label_ko 사용)

## 9. 확정 사항 요약 (후속 spec 의 전제)

- **자료 3종 테이블** `standard_clauses` / `precedents` / `stats` — spec-3 §3 의 6 테이블에 추가 → 총 **9 테이블** (jobs / cache_entries / reports / samples / aggregated_stats / cost_events + 본 spec 3종)
- **SQLModel 위치** `backend/src/app/domain/models.py` — 3 클래스 단일 파일
- **`DimensionKey` Literal + `DIMENSION_META`** = `backend/src/app/domain/dimensions.py` — dimension 의 코드 측 SSOT
- **`OFFICIAL_HOST_SUFFIXES`** = `(".go.kr", ".or.kr")` 및 `validate_official_url` 위치 = `backend/src/app/domain/validators.py` — spec-15 §11.3 룰 5 자동화 backstop
- **`dimension_keys`** (standard) = SQLite JSON 컬럼, Pydantic `list[DimensionKey]` — DB row 1개
- **Chroma collection 3종** `standards` / `precedents` / `stats` — 자료별 분리
- **`standards` collection 의 row 복제** — Chroma id = `<base_id>__<dimension_key>`, embedding 은 unique 텍스트당 1회 호출. spec-9 가 후처리 dedup
- **embedding 입력 텍스트** (5.3 표) 고정 — spec-9 retrieve 도 *동일 텍스트* 로 검색 (vector space 일관)
- **Chroma metadata 키** (5.4 표) 고정 — spec-9 filter / sort 시 사용
- **`source_url`** 은 `.go.kr` / `.or.kr` host suffix 만 통과
- **prebake 재적재 정책** = 자료 3종 Full rebuild + sample skip-if-exists (D-5)
- **prebake 검증 미통과 row** = skip + WARN, prebake 전체 abort 하지 않음
- **contract_type 사용 정책** = display 용도만 (4단 패널 "표준" 셀 헤더 라벨). retrieve filter 미적용, 사용자 계약 종류 추정 stage 없음 — 시연 정확도는 vector similarity 자연 정렬 + 헤더 라벨 맥락에 의존
- **stats / precedents 후처리 룰** (§5.6 / §5.7) — stats: dimension filter + year DESC + top-1, industry display 용도. precedents: dimension filter + vector top-1, court / decided_at display 용도

## 10. 선행 spec 보정 필요 (본 spec 가 trigger)

후속 plan 단계 진입 시 적용:

- **spec-3 §1 D-1**: "5 테이블" → "**9 테이블**" (spec-14 의 cost_events + 본 spec 3종 반영)
- **spec-3 §2 ER 다이어그램**: `standard_clauses` / `precedents` / `stats` 3 노드 추가 (FK 없음, 독립)
- **spec-3 §3 테이블 정의**: §3.7~§3.9 로 본 spec 의 3 테이블 추가 — 다만 본 spec 가 master, spec-3 는 *위치만 명시* + 본 spec 인용 (DDL 중복 회피)
- **spec-3 §4 인덱스 표**: `idx_precedents_dim` / `idx_stats_dim` / `idx_stats_dim_year` 3건 추가
- **spec-3 §5 retention 표**: 자료 3종 — retention 룰 없음 (시연 자료, prebake 마다 Full rebuild). 명시적 "retention 없음" 1행 추가
- **spec-3 §6 SQLModel 클래스 스케치**: 본 spec §3 인용 + `StandardClause` / `Precedent` / `Stat` 클래스 위치 = `backend/src/app/domain/models.py` 명시
- **spec-1 §9 prebake 절차**: 본 spec §7 의 4 단계 흐름 인용 + WARN/ERROR 시 운영자 확인 룰 추가
- **spec-1 §7 deployment**: prebake 산출물 (SQLite db 파일 + Chroma 디렉토리) 의 서버 영속 디스크 mount 경로 명시 (예: `/data/contract.db`, `/data/chroma/`) + 운영자 복사 절차 (로컬 산출 → 서버 mount 영역) 명시
- **spec-1 §7 backend startup**: SQLite + Chroma store 부재 시 fail-fast — 운영자가 prebake 산출 복사를 깜빡한 경우 즉시 감지 (healthcheck 502 또는 process exit)
- **spec-3 `aggregated_stats.dimension_key`**: `DimensionKey` Literal import 사용 명시 (spec-3 §3.5 + spec-15 §15)
- **spec-9 (미생성)**: 본 spec 의 Chroma id 후처리 dedup (5.2) + retrieve 시 동일 embedding 텍스트 사용 + `DIMENSION_META` 의 risk_critical 활용 weight 정책 영역. 본 spec §5.8 의 *embedding 모델 일관성 룰* 수용 — spec-9 의 query 측 Upstage Embedding 호출 endpoint 가 prebake 와 짝
- **spec-7 §3.x**: Upstage Embedding 모델 선택 (단일 모델 vs query/passage 분리 모델). 본 spec §5.8 의 일관성 룰의 *입력*. 분리 모델 채택 시 prebake 와 spec-9 의 endpoint 분기 명시

## 11. 미주

- (1) `source_type` 필드는 Pydantic v2 의 `Literal[...]` 타입으로 enum 강제 (`Literal["standard"]` / `Literal["case"]` / `Literal["stat"]`). seed JSON 의 `source_type` 값이 모델과 불일치하면 ValidationError → prebake skip. `const` 인자는 Pydantic v1 시절 인자이고 v2 에서는 제거되어 사용 금지.
- (2) Chroma collection 의 `embedding_function=None` 으로 설정 — Upstage Embedding API 를 외부에서 batch 호출 후 vector 를 직접 add. Chroma 가 내장 embedding 호출하지 않도록 보장.
- (3) `DIMENSION_META.label_ko` 의 한국어 라벨은 spec-13 의 4단 패널 헤더 톤과 정합. 변경 시 두 spec 동기.
- (4) standard 의 row 복제 패턴은 *Chroma 한정*. SQLite 측 `standard_clauses` 테이블은 1 조항 1 row 그대로 (`dimension_keys` JSON 컬럼).
- (5) seed JSON 의 `id` 가 prefix 룰을 어기면 본 spec §3 의 `_id_prefix` validator 가 ValidationError. prebake 가 skip — *적재 자체가 안 되므로 시연 시점 발견 불가*. 자료 산출 단계 (spec-15) 의 사람 검수가 1차 backstop.
- (6) Chroma `delete_collection` 후 `create_collection` 사이의 일시적 *빈 상태* 가능성 — §7.0 전제로 prebake 가 *backend 가 가동 중이 아닌 환경* 에서 실행되므로 backend 가 빈 collection 을 query 할 가능성이 원천 차단. spec-1 §7 `--workers 1` 강제 + backend 가동 시점 store 적재 완료 보장이 이 안전 영역.
- (7) `industry` (stats) 가 NULL 일 때 Chroma metadata 의 `industry_or_total` 은 문자열 `"all"` 로 정규화 — Chroma metadata 가 None 미지원 (scalar 만) 이라 string 으로 강제 변환 필요. 본 시연에서는 display 라벨로만 사용 (§5.6).
- (8) seed JSON 안 *id 중복* (cross-row UNIQUE 위반) 은 Pydantic row 단위 검증 사각지대. prebake 가 Pydantic validate 직후 Python id set 으로 cross-row 검사 → 중복 발견 시 stderr ERROR + exit 1 (자료 적재 진입 전 abort). SQLite IntegrityError catch fallback 은 row 식별 어려워 회피 — 자료 산출 cycle (spec-15 §3.6 단계 1) 의 quality 압박이 본 fail-fast 룰로 강제됨.

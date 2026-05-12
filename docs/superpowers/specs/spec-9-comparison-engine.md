# Spec 9 — Comparison Engine

계약돋보기 backend 의 *비교 엔진* layer. spec-7 (Upstage 호출 본체) 와 spec-8 (pipeline 흐름) 의 외피 안쪽에서 *분석 stage 의 의미 본체* — 카드 생성, dimension 매핑, hybrid retrieval, Solar 비교, severity 판정, ReportResponse 조립 — 을 닫는다.

본 spec 의 산출은 spec-8 §2.2 `analyze_to_clean_report` (순수 분석 함수) 의 내부로, spec-10 의 ReportResponse Pydantic 모델 내용으로, spec-13 의 4단 비교 패널 / RiskCard 가 소비할 데이터 모양으로 흘러간다.

의존: spec-1 (system-architecture), spec-3 (data-model), spec-5 (pii-masking), spec-6 (domain-schema), spec-7 (upstage-integration), spec-8 (pipeline-orchestration), spec-15 (domain-knowledge).

---

## 1. Decision log

| ID | 주제 | 결정 |
|---|---|---|
| D-1 | 카드 입도 + dimension 매핑 알고리즘 | **카드 = dimension 매핑된 조항만** (사실 기술 조항은 카드 미생성, spec-15 §10.2 narrative 정합). **매핑 알고리즘 = Solar batch chat 1회** — IE 추출 후 모든 clause 를 단일 chat 호출에 batch 입력 → 각 clause 의 `dimension_keys: list[DimensionKey]` (빈 list = 미매핑 = 카드 X) 반환. spec-8 의 `classifying` stage 의미 = *조항별 dimension 매핑* (문서종류 분류 미도입). 키워드/regex 룰 미도입 — Mode B 사용자 본인 PDF 의 우회 표현 false negative 회피 |
| D-2 | Hybrid Retrieval 알고리즘 | **BM25 + Dense → RRF**. Reranker 미도입 (근거 §4 본문). BM25 = `rank_bm25` Python lib in-memory 인덱스 (lifespan startup 시 자료 3종에서 빌드). Dense = spec-6 §5.1 의 Chroma collection 3종. RRF k=60 결합. spec-6 §5.5/§5.6/§5.7 의 dimension filter + dedup 후처리 룰 그대로 수용. `RRF_MIN_SCORE` 임계로 false hit 차단. **다중 dimension 카드는 risk-critical dimension 우선 후처리** (risk silent miss 차단) |
| D-3 | Solar 비교 prompt 설계 | **한 호출당 카드 1개 + 통합 출력**. output JSON = `{comparable, severity, summary, commentary, comparisons{standard,precedent,stat}, highlights}`. spec 본문은 *prompt 의 contract* (input/output schema + 9 안전 룰 + temperature=0 + JSON mode + retry 1 후 fail-fast) 만 고정. 정확한 prompt 문구·few-shot 예시는 plan 단계 iterative tuning. spec-7 §2.6 cost log stage 라벨 = `compare` + `classify` 단일 (match/synth 폐기) |
| D-4 | Risk severity 판정 정책 + 위반 카드만 노출 | **카드 단위 severity = Solar 직접 판정** (red/amber/green). **시각 카드 = red/amber 만 노출 (green drop)** — 사용자 시선 risk 집중, summary 라인 ("총 N 조항 검토 / 위반 X / 부합 Y") 이 안심 신호. **highlights[].severity = Solar text_span 단위**. **리포트 risk_level = 가중합** (`score = red×3 + amber×1`, 0=low / 1-3=medium / 4+=high). **risk-critical dimension 후처리 보정 = 없음** (Solar prompt 안전 룰 6 단독 의존 — bias 룰: 명확한 표준 정합 근거 없으면 최소 amber). **변호사 CTA** = 카드 단위 amber/red 시 ComparisonGrid 안 노출, 리포트 상단 배너 medium/high 시 노출. **carded N=0 시 분석 fail** (`NoClausesError` + RFC 7807, 사용자 재업로드 안내) — green 모두 발생 (분석 성공 + 위반 없음) 과 명확 구분 |
| D-5 | ReportResponse 본체 schema + placeholder 흐름 | **8 Pydantic 클래스** — Mark / Paragraph / ClauseMetadata / 3 ComparisonCell subclass (Standard/Precedent/Stat) / Comparisons / ClauseCard / RiskSummary / ReportResponse. **assembling** = IE clause + classify + retrieve + Solar JSON → ClauseCard (paragraph 줄바꿈 분할 + marks substring search + metadata 매핑). **placeholder 흐름**: pre_mask → Solar 유지 → memory clean → live `restore_for_live` walker (6 필드) / 영속 `mask_for_db` / opt_in=false drop. **metadata 3 필드** (has_table/has_stamp/has_handwriting) = Document Parse layout 신호 의존, 미지원 시 false 고정 |

각 결정의 옵션 비교와 기각 이유는 brainstorming + grill-me 기록에 보존. 본 문서는 결과만.

---

## 2. Scope

### 2.1 포함

- 카드 생성 입도 룰 (dimension 매핑된 조항만)
- `classifying` stage 의 Solar dimension 매핑 흐름 (input/output + prompt contract)
- BM25 in-memory 인덱스 구조 + RRF 결합 + spec-6 후처리 룰 호출
- Solar 비교 prompt 의 contract (input/output schema + 9 안전 룰 + 결정성 옵션)
- assembling stage 의 ClauseCard 변환 룰
- ReportResponse 8 Pydantic 클래스의 *내용* (spec-10 위치)
- risk_summary 가중합 룰 + 변호사 CTA 노출 조건
- highlights → paragraphs.marks 의 substring 매핑 알고리즘
- placeholder 흐름의 ReportResponse 측 필드 적용 (spec-5 §4.2 호출 site 보정)

### 2.2 제외 (다른 spec)

| 영역 | 위임 |
|---|---|
| Upstage 호출 retry/timeout/cap | spec-7 |
| pipeline orchestration / stage 진입 event / TaskManager | spec-8 |
| 자료 측 Pydantic/SQLModel/Chroma collection 정의 | spec-6 |
| seed JSON 산출 + sample reports narrative iterative 회로 | spec-15 |
| PII 마스킹 룰 본체 (pre_mask / restore_for_live / mask_for_db 구현) | spec-5 |
| ReportResponse 의 Pydantic 위치 (`backend/src/app/api/schemas.py`) + OpenAPI export | spec-10 |
| 4단 비교 패널 / RiskCard 시각 / 미가용 라벨 문구 / 변호사 CTA 배너 시각 | spec-13 |
| cost_events / 호출 비용 dashboard | spec-14 |

---

## 3. 카드 생성 흐름 (D-1)

### 3.1 입도 룰 — dimension 매핑된 조항만

spec-15 §4 의 "1 사용자 조항 → 1 카드" 룰을 *카드 입도 = 조항 단위* 로 좁혀 읽음. *모든 조항이 카드가 된다* 는 아니다. dimension 매핑이 없는 조항 (사실 기술 조항 — 근무장소·업무내용·계약기간 시작일 등) 은 카드 미생성.

근거:
- spec-15 §10.2 narrative — sample 1 (정상) 의 안내 카드 1-2건 / sample 2 (주의) amber 3-4건 / sample 3 (위법) red 5-6건. 모든 조항 카드면 10-15개여야 하나 narrative 와 어긋남.
- demo/index.html 의 카드 갯수 분포와 정합.

spec-15 §4 의 보정 trigger: 본 spec §10 에 명시.

### 3.2 classifying stage — Solar dimension 매핑 batch chat

`backend/src/app/services/classify.py`:

```python
async def classify_dimensions(
    clients: UpstageClients,
    clauses: list[ExtractedClause],   # IE 추출 결과
    *,
    stage: str = "classify",
    mode: str,
    job_id: str | None,
) -> list[ClassifiedClause]:
    """모든 clause 를 단일 chat 호출에 batch 입력. 각 clause 의 dimension_keys 반환.

    빈 list = 카드 미생성. 다중 매핑 허용 (spec-15 §4).
    """
    response = await chat.chat_json(
        clients,
        messages=[
            {"role": "system", "content": _CLASSIFY_SYSTEM_PROMPT},
            {"role": "user", "content": _build_classify_user_prompt(clauses)},
        ],
        model="solar-pro-3",
        stage=stage,           # spec-7 §2.6 cost log
        mode=mode,
        job_id=job_id,
        response_format={"type": "json_object"},
        temperature=0,
    )
    by_id = parse_classify_output(response)
    return [
        ClassifiedClause(clause=c, dimension_keys=by_id.get(c.id, []))
        for c in clauses
    ]
```

호출 1회. carded N=20 정도 (해커톤 wedge 의 근로계약서 조항 수 가정) 의 token 비용 ≈ input 2K + output 200 tok ≈ $0.001.

`parse_classify_output` 는 §3.3 — Solar 환각 dimension key (입력에 없는 key / typo) 를 silent drop + WARN log. 환각 1건으로 전체 batch fail 회피.

### 3.3 classify prompt contract

본 spec 는 *contract* (input/output 모양 + invariant) 만 고정. 정확한 한국어 문구는 plan 단계 iterative tuning.

**system prompt invariants**:

1. 10 dimension 의 key + label_ko + 정의 인라인 (`DIMENSION_META`)
2. 다중 매핑 허용 명시 + 예시 ("임금·복지 합쳐 작성한 조항은 wage_weekly_rest + social_insurance 둘 다 매핑")
3. 미매핑 = 빈 list 허용 명시 (사실 기술 조항)
4. PII placeholder 형태 유지
5. JSON 만 출력 (response_format=json_object 강제)
6. chain-of-thought 추론 chain 본문 노출 금지 (JSON 만)
7. **risk-critical 우선 매핑 bias** — 위약/해고/경업 dimension 의 키워드 (위약금·손해배상·해고예고·경업금지·동종업계 등) 가 조항에 등장하면 *그 dimension 우선 매핑*. 다른 dimension 의 token 분포가 더 강해도 risk-critical dimension 미매핑은 금지. false negative (risk miss) 가 false positive 보다 비싼 정책

**input**:

```python
class ClassifyInputClause(BaseModel):
    id: str           # IE 측 부여 ID
    clause_text: str  # spec-5 pre_mask 거친 placeholder 형태
    clause_order: int
    page: int
```

`messages[1].content` 는 위 array 의 JSON 직렬화 + 짧은 안내.

**output JSON** (raw + normalized 패턴 — 환각 silent drop):

```python
class ClassifyOutputClause(BaseModel):
    id: str
    dimension_keys_raw: list[str]   # Solar 자유 응답 raw (Literal 검증 우회)

    def normalized(self) -> tuple[list[DimensionKey], list[str]]:
        """valid / dropped 분리. dropped = Solar 환각 key (입력 dimension 외)."""
        valid: list[DimensionKey] = []
        dropped: list[str] = []
        for k in self.dimension_keys_raw:
            if k in DIMENSION_KEYS_TUPLE:
                valid.append(k)  # type: ignore
            else:
                dropped.append(k)
        return valid, dropped


class ClassifyOutput(BaseModel):
    clauses: list[ClassifyOutputClause]


def parse_classify_output(response: dict) -> dict[str, list[DimensionKey]]:
    """Solar 응답 → {clause_id: valid_dimension_keys}. 환각 key silent drop + WARN log.

    환각 1건이 전체 batch fail 트리거하지 않도록 raw schema 통과 후 normalized() 단계 drop.
    모든 dimension 환각이면 clause 의 valid=[] → 미매핑 (사실 조항 처리).
    """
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
```

**결정성**: temperature=0, JSON mode 강제, retry 1 후 fail-fast (spec-7 §3.3 정합). `upstage_json_parse_failed` 트리거 (JSON parse 자체 실패) 시 retry → 분석 전체 fail. 환각 dimension key 는 위 silent drop 으로 별도 처리 — spec-7 §5.1 `UpstageSchemaMismatch` 매핑 *미적용*.

### 3.4 ClassifiedClause + 후속 흐름

```python
@dataclass(frozen=True)
class ClassifiedClause:
    clause: ExtractedClause
    dimension_keys: list[DimensionKey]   # 빈 list = 카드 X


class NoClausesError(Exception):
    """dim_classify 결과 carded N=0. 근로계약서 아닌 문서 / 조항 구조 부재 / Solar dim 환각 신호."""
    error_code = "analysis_no_clauses"


def filter_to_cards(classified: list[ClassifiedClause]) -> list[ClassifiedClause]:
    """카드 입도 룰 — dimension 매핑된 조항만 통과. 결과 0 시 NoClausesError."""
    cards = [c for c in classified if c.dimension_keys]
    if not cards:
        raise NoClausesError(
            "근로계약서 조항을 인식하지 못했습니다. 다른 파일을 업로드해주세요."
        )
    return cards
```

retrieving / comparing / assembling 의 입력은 `filter_to_cards()` 결과만. 미매핑 조항은 *분석 비용 0* (retrieving 의 Embedding batch 입력에도 포함 안 됨).

**`NoClausesError` 의 분기 의미**:

| 시나리오 | trigger | 응답 |
|---|---|---|
| A. dim_classify 후 cards=0 | 근로계약서 아닌 문서 / IE clause 추출 실패 / Solar dim 환각 | `NoClausesError` raise → spec-8 `_fail_stage(error_code="analysis_no_clauses")` → RFC 7807 응답 |
| B. cards > 0 + 모두 green | 정말 표준 부합 (예: spec-15 sample 1) | 정상 응답, ReportResponse.clauses=[] (옵션 Q drop), summary 라인 "위반 0 / 부합 N" |
| C. cards > 0 + 위반 N개 | 일반 시나리오 | 정상 응답, ReportResponse.clauses=[위반 N], summary 라인 |

---

## 4. Hybrid Retrieval (D-2)

### 4.1 BM25 in-memory 인덱스

`backend/src/app/services/retrieval/bm25_index.py`:

```python
from rank_bm25 import BM25Okapi

class Bm25Indexes:
    """자료 3종의 BM25 인덱스. lifespan startup 시 1회 빌드.

    standards 는 *DB 측 1 row* (조항 단위 base_id) 로 인덱싱. Chroma 의 row 복제와 ID 공간이
    다르므로 RRF 결합 전 `_expand_standards_bm25` 가 base_id → chroma_id N개 확장.
    """

    def __init__(self) -> None:
        self.standards: BM25Okapi | None = None
        self.precedents: BM25Okapi | None = None
        self.stats: BM25Okapi | None = None
        self.standards_ids: list[str] = []      # base_id 순서 (rank → base_id)
        self.precedents_ids: list[str] = []     # id 순서 (rank → id)
        self.stats_ids: list[str] = []          # id 순서 (rank → id)
        self.standards_base_to_chroma: dict[str, list[str]] = {}   # base_id → [chroma_id × N dim]

    async def build(self, session_factory) -> None:
        async with session_factory() as session:
            standards = (await session.execute(select(StandardClause))).scalars().all()
            precedents = (await session.execute(select(Precedent))).scalars().all()
            stats = (await session.execute(select(Stat))).scalars().all()

        # 입력 텍스트 = spec-6 §5.3 과 정합 (vector space 일관)
        std_texts = [_tokenize(f"{s.clause_title}\n{s.clause_text}") for s in standards]
        case_texts = [_tokenize(f"{p.title}\n{p.summary}\n{p.key_holding}") for p in precedents]
        stat_texts = [_tokenize(f"{s.metric_name} {s.value_label} {s.industry or '전체'} ({s.year})") for s in stats]

        self.standards = BM25Okapi(std_texts) if std_texts else None
        self.precedents = BM25Okapi(case_texts) if case_texts else None
        self.stats = BM25Okapi(stat_texts) if stat_texts else None
        self.standards_ids = [s.id for s in standards]
        self.precedents_ids = [p.id for p in precedents]
        self.stats_ids = [s.id for s in stats]

        # standards 의 base_id → chroma_id list 매핑 (spec-6 §5.2 의 chroma_id format)
        self.standards_base_to_chroma = {
            s.id: [f"{s.id}__{dim}" for dim in s.dimension_keys]
            for s in standards
        }


def _tokenize(text: str) -> list[str]:
    """한국어 토큰화 — 공백 분할 + char-bigram 휴리스틱.

    Mecab/Khaiii 미도입 (해커톤 timeframe + 자료 분량 ~90 row 라 ROI 작음).
    plan 실측 후 retrieval 정확도 미달 시 별도 spec.
    """
    ...
```

- lifespan singleton: `app.state.bm25_indexes`.
- spec-6 §7 의 prebake 가 자료 3종 적재 후 startup 의 build 호출. prebake 가 가동 중인 backend 와 충돌 안 함 (spec-6 §7.0 의 전제).
- 인덱스 크기 ~90 row × 평균 100 token = 9K token. 메모리 < 100KB.

### 4.2 retrieve flow

`backend/src/app/services/retrieval/__init__.py`:

```python
async def run_retrieving(
    clients: UpstageClients,
    cards: list[ClassifiedClause],
    bm25: Bm25Indexes,
    chroma: ChromaClients,
    *,
    mode: str,
    job_id: str | None,
) -> list[RetrievedHits]:
    """각 카드의 standard / precedent / stat 후보를 RRF 결합 + spec-6 후처리."""

    # 1. Embedding batch (spec-7 §4.4) — 카드 N개 query 한 번에
    queries = [c.clause.clause_text for c in cards]
    query_vecs = await embed(clients, queries, stage="match", mode=mode, job_id=job_id)
    qvec_map = dict(zip([c.clause.id for c in cards], query_vecs))

    # 2. 카드 단위 gather (concurrency cap)
    sem = asyncio.Semaphore(settings.retrieval_concurrency)

    async def retrieve_one(card: ClassifiedClause) -> RetrievedHits:
        async with sem:
            qvec = qvec_map[card.clause.id]
            return RetrievedHits(
                standard=await _retrieve_one_collection(
                    "standards", card, qvec,
                    bm25.standards, bm25.standards_ids, bm25.standards_base_to_chroma,
                    chroma.standards,
                ),
                precedent=await _retrieve_one_collection(
                    "precedents", card, qvec,
                    bm25.precedents, bm25.precedents_ids, None,
                    chroma.precedents,
                ),
                stat=await _retrieve_one_collection(
                    "stats", card, qvec,
                    bm25.stats, bm25.stats_ids, None,
                    chroma.stats,
                ),
            )

    return await asyncio.gather(*[retrieve_one(c) for c in cards])
```

### 4.3 collection 단위 retrieval

```python
async def _retrieve_one_collection(
    collection_name: str,
    card: ClassifiedClause,
    qvec: list[float],
    bm25_index: BM25Okapi | None,
    bm25_ids: list[str],
    bm25_base_to_chroma: dict[str, list[str]] | None,    # standards 만 사용
    chroma_collection,
    k_each: int = 20,
) -> CollectionHit | None:
    """BM25 + Dense → RRF → spec-6 후처리 (dimension filter + dedup) → top-1."""

    # Dense (Chroma) — top-k
    dense_res = chroma_collection.query(
        query_embeddings=[qvec],
        n_results=k_each,
        include=["metadatas", "documents"],
    )
    dense_ids = dense_res["ids"][0]
    dense_metas = {i: m for i, m in zip(dense_ids, dense_res["metadatas"][0])}
    dense_docs = {i: d for i, d in zip(dense_ids, dense_res["documents"][0])}

    # BM25 — top-k
    bm25_top: list[tuple[str, float]] = []
    if bm25_index is not None:
        scores = bm25_index.get_scores(_tokenize(card.clause.clause_text))
        top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:k_each]
        bm25_top = [(bm25_ids[i], scores[i]) for i in top_idx if scores[i] > 0]

    # standards: BM25 의 base_id 1개를 chroma_id N개로 확장 (prebake dict 기반, Dense top-K 무관)
    # precedents/stats: BM25 ID = Chroma ID (row 복제 없음) → 확장 불필요
    if collection_name == "standards" and bm25_base_to_chroma is not None:
        bm25_top = _expand_standards_bm25(bm25_top, bm25_base_to_chroma)

    # RRF 결합 — k=60
    rrf_ranked = _rrf_combine(dense_ids, [bid for bid, _ in bm25_top], k=settings.rrf_k)
    if not rrf_ranked:
        return None
    if rrf_ranked[0][1] < settings.rrf_min_score:
        return None  # false hit 차단

    # spec-6 후처리 — collection 별 룰
    if collection_name == "standards":
        return _post_standards(rrf_ranked, card.dimension_keys, dense_metas, dense_docs)
    elif collection_name == "precedents":
        return _post_precedents(rrf_ranked, card.dimension_keys, dense_metas, dense_docs)
    elif collection_name == "stats":
        return _post_stats(rrf_ranked, card.dimension_keys, dense_metas, dense_docs)


def _expand_standards_bm25(
    bm25_top: list[tuple[str, float]],         # (base_id, score)
    base_to_chroma: dict[str, list[str]],      # Bm25Indexes.standards_base_to_chroma
) -> list[tuple[str, float]]:
    """BM25 의 base_id 를 N chroma_id 로 확장. RRF 결합 전 ID 공간 통일.

    Dense top-K 무관하게 모든 dimension row 의 chroma_id 로 확장.
    base_id 1개 = N chroma_id rank 기여 → 점수 인플레이션 위험은 §4.5 `_post_standards`
    의 base_id dedup (first-seen 1개 채택) 으로 자연 cleanup.
    """
    expanded: list[tuple[str, float]] = []
    for base_id, score in bm25_top:
        for cid in base_to_chroma.get(base_id, []):
            expanded.append((cid, score))
    return expanded
```

### 4.4 RRF 결합

`_rrf_combine` 의 표준 공식:

```python
def _rrf_combine(
    dense_ids: list[str],
    bm25_ids: list[str],
    k: int = 60,
) -> list[tuple[str, float]]:
    """두 ranker 의 rank 를 reciprocal 결합. id 단위 score 합산 후 desc 정렬."""
    scores: dict[str, float] = {}
    for rank, doc_id in enumerate(dense_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    for rank, doc_id in enumerate(bm25_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: -x[1])
```

### 4.5 collection 별 후처리 (spec-6 룰 수용 + risk-critical 우선)

**다중 dimension 카드의 우선순위 helper** — 모든 collection 후처리가 공유:

```python
def _select_priority_dimensions(card_dims: list[DimensionKey]) -> list[DimensionKey]:
    """risk-critical dimension 이 카드에 포함되면 그것만 우선. 미포함 시 전체.

    rationale: 사용자 조항이 risk-critical (위약/해고/경업) + 일반 dimension 다중 매핑일 때,
    vector similarity 가 일반 dimension 쪽으로 쏠리면 risk-critical 자료가 silent miss.
    본 helper 가 risk-critical 우선 filter 로 끌어올림.
    """
    critical = [d for d in card_dims if DIMENSION_META[d]["risk_critical"]]
    return critical if critical else card_dims
```

**standards (spec-6 §5.5)**:

```python
def _post_standards(
    rrf_ranked: list[tuple[str, float]],
    card_dims: list[DimensionKey],
    metas: dict[str, dict],
    docs: dict[str, str],
) -> CollectionHit | None:
    priority_dims = _select_priority_dimensions(card_dims)
    # 1. dimension filter — chroma metadata.dimension_key 가 priority_dims 중 하나 매칭
    filtered = [
        (cid, score) for cid, score in rrf_ranked
        if metas.get(cid, {}).get("dimension_key") in priority_dims
    ]
    if not filtered:
        return None
    # 2. base_id 단위 dedup (first-seen 채택, 이미 filter 거쳐 dimension 일치 보장)
    seen_base: set[str] = set()
    for cid, score in filtered:
        base = metas[cid].get("base_id")
        if base in seen_base:
            continue
        seen_base.add(base)
        return CollectionHit(
            base_id=base,
            chroma_id=cid,
            metadata=metas[cid],
            document_text=docs.get(cid, ""),
        )
    return None
```

**precedents (spec-6 §5.7)**: `_select_priority_dimensions` filter + vector top-1 (RRF score 상위 1개).

**stats (spec-6 §5.6)**: `_select_priority_dimensions` filter + `metadata.year` DESC → 동점 시 RRF score 우선.

### 4.6 score threshold (false hit 차단)

D-2 안전판: RRF 후 top-1 score < `RRF_MIN_SCORE` 시 미가용 처리. 너무 약한 매칭의 자료가 4단 셀에 들어가 *어색한 비교 narrative* 발생하는 것보다 *미가용 라벨* 노출이 안전.

```python
RRF_MIN_SCORE = 0.01  # plan 실측 후 tuning
```

### 4.7 RetrievedHits / CollectionHit 모델

```python
@dataclass(frozen=True)
class CollectionHit:
    base_id: str          # standards = base_id, 나머지 = id
    chroma_id: str        # Chroma id (standards 만 base_id 와 다름)
    metadata: dict
    document_text: str    # Chroma documents 또는 DB read 결과

@dataclass(frozen=True)
class RetrievedHits:
    standard: CollectionHit | None
    precedent: CollectionHit | None
    stat: CollectionHit | None
```

assembling stage 가 `CollectionHit | None` → `ComparisonCell` 변환.

---

## 5. Solar 비교 prompt (D-3)

### 5.1 호출 패턴 — per-card 1 chat

```python
async def run_comparing(
    clients: UpstageClients,
    cards: list[ClassifiedClause],
    retrieved: list[RetrievedHits],
    *,
    mode: str,
    job_id: str | None,
) -> list[SolarComparisonOutput]:
    sem = asyncio.Semaphore(settings.upstage_chat_concurrency)   # 5

    async def compare_one(card: ClassifiedClause, hit: RetrievedHits) -> SolarComparisonOutput:
        async with sem:
            response = await chat.chat_json(
                clients,
                messages=[
                    {"role": "system", "content": _COMPARE_SYSTEM_PROMPT},
                    {"role": "user", "content": _build_compare_user_prompt(card, hit)},
                ],
                model="solar-pro-3",
                stage="compare",       # spec-7 §2.6 cost log
                mode=mode,
                job_id=job_id,
                response_format={"type": "json_object"},
                temperature=0,
                seed=settings.compare_seed if settings.solar_seed_supported else None,
            )
            return SolarComparisonOutput.model_validate(response)

    return await asyncio.gather(*[compare_one(c, h) for c, h in zip(cards, retrieved)])
```

카드 N=6 + chat cap=5 → 1 round + 잔여 1개. 총 latency ≈ Solar chat 1-2 round = 5-10s.

### 5.2 prompt contract (9 안전 룰)

본 spec 는 prompt 의 *정확한 문구* 가 아닌 *contract* 를 invariant 로 박는다. plan 단계 iterative tuning.

1. **§109 회피 톤**: "위법", "법률 위반", "불법" 단어 금지. "표준과 차이", "판례와 어긋남", "위반 의심" 만 허용
2. **dimension 정의 인라인**: 10 dimension 의 key + label_ko + 정의 (`DIMENSION_META`)
3. **few-shot 2-3건**: 사회초년생 wedge 의 red/amber/green 각 1건. sample 3건 narrative 활용
4. **comparable=false 판단 기준**: 후보 자료 모두 미가용 또는 dimension 만 같고 카드 맥락과 무관
5. **severity red/amber 경계**: red = 명문 법령 위반 의심 (§20 위약·30일 미만 해고예고·24개월+ 경업), amber = 표준보다 불리하나 즉시 위법 아님, green = 표준 부합
6. **risk-critical bias**: 위약/해고/경업 dimension 의 카드는 *명확한 표준 정합 근거 없으면* green 판정 금지, 최소 amber
7. **commentary 길이**: 100-200자
8. **highlights.text_span = 원문 substring 강제**: paraphrase 금지 (frontend `<mark>` 위치 매핑)
9. **PII placeholder 유지**: `[PERSON_1]` / `[BUSINESS_ID_1]` / `[PHONE_1]` / `[ACCOUNT_1]` / `[ADDRESS_1]` 형태 그대로. spec-5 §5.4 H-1~H-4 정합

추가 룰:
- 입력 자료 외 외부 자료 인용 금지 (hallucination 방지)
- markdown bold/list 허용, heading 금지 (spec-13 Trust & Authority 톤)
- N/A 자료 시 자동 추론 금지 (Solar 가 "공식 통계 미가용" 같은 자동 generation 금지)
- chain-of-thought 순서 강제: comparable → severity → commentary (JSON 필드 순서)

### 5.3 input prompt 구성

```python
def _build_compare_user_prompt(card: ClassifiedClause, hit: RetrievedHits) -> str:
    return json.dumps({
        "card": {
            "clause_text": card.clause.clause_text,
            "dimensions": [
                {"key": d, "label_ko": DIMENSION_META[d]["label_ko"], "risk_critical": DIMENSION_META[d]["risk_critical"]}
                for d in card.dimension_keys
            ],
        },
        "candidates": {
            "standard": _serialize_standard(hit.standard) if hit.standard else None,
            "precedent": _serialize_precedent(hit.precedent) if hit.precedent else None,
            "stat": _serialize_stat(hit.stat) if hit.stat else None,
        },
    }, ensure_ascii=False)
```

### 5.4 SolarComparisonOutput

```python
class SolarComparisonStandard(BaseModel):
    relevant: bool
    diff_text: str | None = None
    reason: str | None = None     # 미가용 / relevant=false 시 사유

class SolarComparisonPrecedent(BaseModel):
    relevant: bool
    diff_text: str | None = None
    reason: str | None = None

class SolarComparisonStat(BaseModel):
    relevant: bool
    diff_text: str | None = None
    reason: str | None = None

class SolarHighlight(BaseModel):
    text_span: str
    severity: Literal["red", "amber", "green"]
    reason: str

class SolarComparisons(BaseModel):
    standard: SolarComparisonStandard
    precedent: SolarComparisonPrecedent
    stat: SolarComparisonStat

class SolarComparisonOutput(BaseModel):
    comparable: bool
    severity: Literal["red", "amber", "green"]
    summary: str
    commentary: str
    comparisons: SolarComparisons
    highlights: list[SolarHighlight]
```

response JSON parse 실패 → spec-7 §5.1 `upstage_json_parse_failed` retry 1 후 fail-fast.

### 5.5 결정성

본 spec 는 Solar Pro 3 chat 의 다음 3 기능 지원을 *전제* 로 결정 박는다. 셋 모두 spec-7 §8 실측 항목으로 *전제 검증*. 미지원으로 판명되면 본 spec 재오픈.

- `temperature=0`
- `seed=42` (`COMPARE_SEED`)
- `response_format={"type": "json_object"}`

### 5.6 fail-fast 정합

- 카드 1개의 chat 실패 = 전체 분석 fail (spec-7 D-4 정합). partial 결과 미노출.
- `comparable=false` 카드 = 정상 응답 + assembling 단계 drop (실패 아님).

---

## 6. Risk severity 판정 (D-4)

### 6.1 카드 단위 severity

Solar 가 직접 판정. 본 spec 은 후처리 보정 없음. prompt 안전 룰 6 (risk-critical bias) 가 단독 보장.

### 6.2 highlights → paragraphs.marks 매핑

```python
def _locate_marks(
    paragraphs: list[str],
    highlights: list[SolarHighlight],
) -> list[list[Mark]]:
    """각 highlight.text_span 을 paragraph 안 substring search → Mark 생성.

    매칭 실패 시 mark drop + WARN log (Solar 의 paraphrase = 안전 룰 8 위반).
    """
    by_para: list[list[Mark]] = [[] for _ in paragraphs]
    for h in highlights:
        located = False
        for i, p in enumerate(paragraphs):
            if h.text_span in p:
                by_para[i].append(Mark(
                    text_span=h.text_span,
                    severity=h.severity,
                    reason=h.reason,
                ))
                located = True
                break
        if not located:
            logger.warning(
                "solar highlight span not found in paragraphs",
                extra={"text_span": h.text_span[:50]},
            )
    return by_para
```

case-sensitive 매칭 + 첫 매칭 paragraph 만 채택 (text_span 다중 매칭 가능 시 첫 위치). plan 실측에서 미스 빈도 측정 후 prompt finetune.

### 6.3 리포트 risk_level — 가중합

```python
def compute_risk_summary(
    assembled_cards: list[ClauseCard],   # green 포함 (drop 전)
    total_clauses: int,                  # IE 추출 전체 조항 수
) -> RiskSummary:
    red = sum(1 for c in assembled_cards if c.severity == "red")
    amber = sum(1 for c in assembled_cards if c.severity == "amber")
    green = sum(1 for c in assembled_cards if c.severity == "green")
    score = red * 3 + amber * 1
    if score == 0:
        level = "low"
    elif score <= 3:
        level = "medium"
    else:
        level = "high"
    return RiskSummary(
        level=level,
        total_clauses=total_clauses,
        red_count=red,
        amber_count=amber,
        green_count=green,
        score=score,
        lawyer_cta=(level != "low"),
    )
```

`green_count` 는 *시각 미노출 (옵션 Q drop) 이지만 RiskSummary 에 카운트*. summary 라인 "총 N 조항 검토 / 위반 X / 부합 Y" 의 `Y = green_count` source. `total_clauses` 와 `red+amber+green` 차이 = *미매핑 조항 수* (사실 기술 조항).

### 6.4 변호사 CTA

- **카드 단위**: ComparisonGrid 안 (severity ∈ {red, amber}). spec-13 §13.5 정합.
- **리포트 상단 배너**: `risk_summary.lawyer_cta == True` (medium / high). spec-13 trigger.
- `low` 시 긍정 메시지 ("표준에 부합하는 계약입니다") 표시.

### 6.5 시연 narrative 정합 (옵션 Q frame)

| sample | 목표 risk_level | assembled (green 포함) | visible (옵션 Q) | summary 라인 |
|---|---|---|---|---|
| 1 정상 | low | red=0 + amber=1-2 + green=3-5 | amber 1-2 카드 | "총 N 조항 / 위반 0 / 부합 다수" |
| 2 주의 | medium | red=0 + amber=3-4 + green=1-3 | amber 3-4 카드 | "총 N 조항 / 위반 3-4 / 부합 1-3" |
| 3 위법 | high | red=5-6 + amber=0-2 + green=0-2 | red 5-6 (+ amber 0-2) 카드 | "총 N 조항 / 위반 5-7 / 부합 0-2" |

iter 회로 책임 = sample HTML 측 (spec-15 §10.5.2). 본 spec 룰 자체는 정적. sample 1 narrative *시연 안심 신호* 는 summary 라인 + amber 안내 1-2 카드로 표현 (spec-15 §10.2 갱신 trigger).

---

## 7. ReportResponse + assembling (D-5)

### 7.1 Pydantic 클래스 (8종)

`backend/src/app/api/schemas.py` (spec-10 위치):

```python
class Mark(BaseModel):
    text_span: str
    severity: Literal["red", "amber", "green"]
    reason: str

class Paragraph(BaseModel):
    text: str
    marks: list[Mark] = []

class ClauseMetadata(BaseModel):
    has_table: bool = False
    has_stamp: bool = False
    has_handwriting: bool = False

class StandardCell(BaseModel):
    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    source_title: str | None = None
    contract_type: str | None = None

class PrecedentCell(BaseModel):
    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    court: str | None = None
    decided_at: date | None = None
    case_number: str | None = None

class StatCell(BaseModel):
    relevant: bool
    diff_text: str | None = None
    reason: str | None = None
    source_id: str | None = None
    source_url: str | None = None
    value_label: str | None = None
    industry: str | None = None
    year: int | None = None

class Comparisons(BaseModel):
    standard: StandardCell
    precedent: PrecedentCell
    stat: StatCell

class ClauseCard(BaseModel):
    id: str
    clause_order: int
    page: int
    dimension_keys: list[DimensionKey]
    severity: Literal["red", "amber", "green"]
    summary: str
    source_text: str
    paragraphs: list[Paragraph]
    commentary_text: str
    comparisons: Comparisons
    metadata: ClauseMetadata

class RiskSummary(BaseModel):
    level: Literal["low", "medium", "high"]
    total_clauses: int      # IE 추출 전체 조항 수 (사실 기술 조항 포함)
    red_count: int          # 시각 노출 카드
    amber_count: int        # 시각 노출 카드
    green_count: int        # 시각 미노출 (옵션 Q drop) 이지만 summary 라인 source
    score: int              # red×3 + amber×1
    lawyer_cta: bool        # level != "low"

class ReportResponse(BaseModel):
    id: str
    created_at: datetime
    contract_type_label: str | None = None
    risk_summary: RiskSummary
    clauses: list[ClauseCard]
```

본 spec 가 *내용*, spec-10 가 *위치 + OpenAPI export*.

### 7.2 assembling 흐름

```python
def assemble_report(
    ie_clauses: list[ExtractedClause],   # IE 추출 전체 (total_clauses source)
    cards: list[ClassifiedClause],       # filter_to_cards 결과 (dim 매핑 통과)
    retrieved: list[RetrievedHits],
    solar_outputs: list[SolarComparisonOutput],
) -> ReportResponse:
    """모든 stage 결과를 ReportResponse 로 합성.

    - comparable=false 카드 drop
    - 옵션 Q: green 카드는 RiskSummary 카운트만 + clauses[] 미노출
    """
    assembled: list[ClauseCard] = []
    for card, hit, solar in zip(cards, retrieved, solar_outputs):
        if not solar.comparable:
            logger.info("clause dropped (not comparable)", extra={"clause_id": card.clause.id})
            continue
        assembled.append(_assemble_clause(card, hit, solar))

    risk_summary = compute_risk_summary(assembled, total_clauses=len(ie_clauses))

    # 옵션 Q: red/amber 만 시각 노출. green 은 summary 라인의 green_count 로만 표현
    visible_cards = [c for c in assembled if c.severity != "green"]

    return ReportResponse(
        id=uuid4().hex,
        created_at=datetime.now(timezone.utc),
        contract_type_label="근로계약서",
        risk_summary=risk_summary,
        clauses=visible_cards,
    )


def _assemble_clause(
    card: ClassifiedClause,
    hit: RetrievedHits,
    solar: SolarComparisonOutput,
) -> ClauseCard:
    paragraphs_text = _split_paragraphs(card.clause.source_text)
    marks_by_para = _locate_marks(paragraphs_text, solar.highlights)
    return ClauseCard(
        id=uuid4().hex,
        clause_order=card.clause.order,
        page=card.clause.page,
        dimension_keys=card.dimension_keys,
        severity=solar.severity,
        summary=solar.summary,
        source_text=card.clause.source_text,
        paragraphs=[
            Paragraph(text=t, marks=marks_by_para[i])
            for i, t in enumerate(paragraphs_text)
        ],
        commentary_text=solar.commentary,
        comparisons=_assemble_comparisons(hit, solar.comparisons),
        metadata=ClauseMetadata(
            has_table=card.clause.has_table,
            has_stamp=card.clause.has_stamp,
            has_handwriting=card.clause.has_handwriting,
        ),
    )


def _split_paragraphs(source_text: str) -> list[str]:
    """단순 줄바꿈 분할. 빈 줄 stripped."""
    return [line.strip() for line in source_text.split("\n") if line.strip()]
```

### 7.3 Comparisons 조립

```python
def _assemble_comparisons(hit: RetrievedHits, solar_cmp: SolarComparisons) -> Comparisons:
    return Comparisons(
        standard=_assemble_standard(hit.standard, solar_cmp.standard),
        precedent=_assemble_precedent(hit.precedent, solar_cmp.precedent),
        stat=_assemble_stat(hit.stat, solar_cmp.stat),
    )


def _assemble_standard(hit: CollectionHit | None, solar: SolarComparisonStandard) -> StandardCell:
    if hit is None or not solar.relevant:
        return StandardCell(
            relevant=False,
            reason=solar.reason or ("해당 표준조항 미가용" if hit is None else None),
        )
    return StandardCell(
        relevant=True,
        diff_text=solar.diff_text,
        source_id=hit.metadata.get("base_id"),
        source_url=hit.metadata.get("source_url"),
        source_title=hit.metadata.get("source_title"),
        contract_type=hit.metadata.get("contract_type"),
    )


def _assemble_precedent(hit: CollectionHit | None, solar: SolarComparisonPrecedent) -> PrecedentCell:
    if hit is None or not solar.relevant:
        return PrecedentCell(
            relevant=False,
            reason=solar.reason or ("관련 판례 미가용" if hit is None else None),
        )
    return PrecedentCell(
        relevant=True,
        diff_text=solar.diff_text,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        court=hit.metadata.get("court"),
        decided_at=date.fromisoformat(hit.metadata["decided_at_iso"]) if hit.metadata.get("decided_at_iso") else None,
        case_number=hit.metadata.get("case_number"),
    )


def _assemble_stat(hit: CollectionHit | None, solar: SolarComparisonStat) -> StatCell:
    if hit is None or not solar.relevant:
        return StatCell(
            relevant=False,
            reason=solar.reason or ("공식 통계 미가용" if hit is None else None),
        )
    return StatCell(
        relevant=True,
        diff_text=solar.diff_text,
        source_id=hit.metadata.get("id"),
        source_url=hit.metadata.get("source_url"),
        value_label=hit.metadata.get("value_label"),
        industry=hit.metadata.get("industry_or_total"),
        year=hit.metadata.get("year"),
    )
```

자료 측 필드 (source_url / source_title / case_number / value_label 등) 는 공식 자료라 PII 없음.

### 7.4 placeholder 흐름 정합 (spec-5 §4.2 호출 site 보정 trigger)

| 단계 | 필드 | 형태 + mapping 흐름 |
|---|---|---|
| 1. IE 추출 직후 | raw clause_text | 원본 PII 포함 |
| 2. spec-5 §5.4 `pre_mask_for_external` | masked clause_text + parties mapping | (masked, mapping) tuple 반환. **mapping = `{"[PERSON_1]": "김민수", ...}` placeholder ↔ 실제값** |
| 3. `AnalysisResult.parties` 누적 | parties dict | spec-8 PendingOptIn.parties 의 source |
| 4. Solar 입력 | clause_text / candidates.standard.clause_text 등 | placeholder |
| 5. Solar 출력 | commentary / diff_text / highlights.text_span | placeholder 유지 (system prompt 룰 9) |
| 6. assembling | clauses[].source_text / paragraphs[].text / paragraphs[].marks[].text_span / commentary_text / comparisons.standard.diff_text / comparisons.precedent.diff_text | placeholder |
| 7a. live GET (`OptInStore` 보유) | `restore_for_live(report, parties)` walker | placeholder → IE 실제값 (parties source = `PendingOptIn.parties` = `AnalysisResult.parties`) |
| 7b. opt_in=true 영속 | `mask_for_db` | placeholder → OOO / 시·도·구 |
| 7c. opt_in=false / timeout | 영속 0 | clean_report + parties 둘 다 drop |

`restore_for_live` walker 가 deep-walk 할 필드 6종:

1. `clauses[].source_text`
2. `clauses[].paragraphs[].text`
3. `clauses[].paragraphs[].marks[].text_span`
4. `clauses[].commentary_text`
5. `clauses[].comparisons.standard.diff_text`
6. `clauses[].comparisons.precedent.diff_text`

`comparisons.stat.diff_text` 도 안전판으로 포함 (Solar 가 placeholder 생성 가능성).

### 7.5 metadata.has_table / has_stamp / has_handwriting 출처

| 필드 | 출처 |
|---|---|
| has_table | Document Parse 의 layout output (`<table>` element 가 clause page 안에 존재) |
| has_stamp | Document Parse 의 stamp detection 신호 (Upstage docs 확인 — plan 실측) |
| has_handwriting | Document Parse 의 handwriting layer 신호 (plan 실측) |

Upstage Document Parse 가 stamp / handwriting 신호를 *명시 출력하는지* plan 단계 실측. 미지원 시 둘 다 false 고정 + spec-13 의 `ClauseMetadataBadges` 가 has_table 만 노출.

### 7.6 다중 dimension 카드의 셀 자료

다중 dimension (예: `[wage_weekly_rest, penalty_predetermined]`):
- 각 collection 의 retrieval 시 §4.5 의 `_select_priority_dimensions(card.dimension_keys)` 적용. risk-critical (위약/해고/경업) 이 카드 dimension 에 포함되면 그 dimension 만 우선 필터, 미포함 시 전체 dimension 필터
- top-1 채택 (셀 1개만 노출)
- 일반 dimension 다중 매핑 (예: `[wage_weekly_rest, social_insurance]`) 의 경우 vector similarity + RRF score 가 자연 정렬자. risk silent miss 영향 작음
- risk-critical 포함 다중 매핑 (예: `[wage_weekly_rest, penalty_predetermined]`) 은 helper 가 risk-critical 자료를 *명시적으로* 끌어올림 — 본 서비스의 가치 약속 (risk 표시) 보장

---

## 8. analyze_to_clean_report 통합 흐름

본 spec 의 산출이 spec-8 §2.2 `analyze_to_clean_report` 의 내부를 채운다. 산출 타입 = `AnalysisResult` (report + parties placeholder mapping).

```python
@dataclass(frozen=True)
class AnalysisResult:
    """analyze_to_clean_report 의 산출.

    - report: placeholder 형태 ReportResponse (commentary / source_text / 등)
    - parties: placeholder ↔ IE 실제값 매핑. 예: {"[PERSON_1]": "김민수", "[BUSINESS_ID_1]": "123-45-67890"}
      spec-8 PendingOptIn.parties 의 source. ReportResponse 외부에 별도 운반 (spec-10 §12.3 PII leak 회피).
    """
    report: ReportResponse
    parties: dict[str, str]


async def analyze_to_clean_report(
    clients: UpstageClients,
    pdf_path: Path,
    *,
    mode: str,
    job_id: str | None,
    bm25: Bm25Indexes,
    chroma: ChromaClients,
) -> AnalysisResult:
    """jobs/SSE/store 부수효과 없는 순수 분석 흐름.

    spec-8 의 run_pipeline (production) 과 prebake script (seed) 둘 다 호출.
    """
    parse_result = await upstage.parse(clients, pdf_path, stage="parse", mode=mode, job_id=job_id)
    raw_extract = await upstage.extract(
        clients, parse_result, ContractSchema,
        stage="extract", mode=mode, job_id=job_id,
    )

    # spec-5 §5.4 pre_mask_for_external — IE 추출 직후. placeholder mapping 누적
    masked_clauses, parties_mapping = pre_mask_for_external(raw_extract.clauses)
    extract_result = raw_extract.model_copy(update={"clauses": masked_clauses})

    # spec-9 §3 — Solar dimension 매핑 batch (입력은 placeholder 형태)
    classified = await classify_dimensions(
        clients, extract_result.clauses,
        stage="classify", mode=mode, job_id=job_id,
    )
    cards = filter_to_cards(classified)        # NoClausesError 가능 (§3.4)

    # spec-9 §4 — Hybrid Retrieval
    retrieved = await run_retrieving(
        clients, cards, bm25, chroma,
        mode=mode, job_id=job_id,
    )

    # spec-9 §5 — Solar 비교 (placeholder 유지 강제)
    solar_outputs = await run_comparing(
        clients, cards, retrieved,
        mode=mode, job_id=job_id,
    )

    # spec-9 §7 — assembling (placeholder 형태 그대로)
    report = assemble_report(extract_result.clauses, cards, retrieved, solar_outputs)
    return AnalysisResult(report=report, parties=parties_mapping)
```

spec-8 의 `_analyze_with_stage_events` 가 위 호출 사이에 `_enter_stage(JobStage.CLASSIFYING)` / `_enter_stage(JobStage.RETRIEVING)` / `_enter_stage(JobStage.COMPARING)` / `_enter_stage(JobStage.ASSEMBLING)` 를 emit. retrieving stage 의 item 단위 emit (spec-13 §17 trigger) 은 spec-8 §2.5 helper 책임.

spec-8 의 `_complete_pipeline_pending_optin` 측 호출 갱신 trigger (§10):

```python
analysis = await _analyze_with_stage_events(...)   # AnalysisResult
await deps.opt_in_store.put(PendingOptIn(
    job_id=job_id, cache_key=cache_key,
    clean_report=analysis.report,
    parties=analysis.parties,
    expires_at=...,
))
live_report = restore_report_for_live(analysis.report, analysis.parties)
```

---

## 9. 의존 / 위임

### 9.1 본 spec 의 확정 사항 (후속 spec / plan 의 전제)

- 카드 입도 = dimension 매핑된 조항만 (spec-15 §4 정정 trigger)
- classifying stage 의미 = Solar dimension 매핑 batch chat 1회
- BM25 = `rank_bm25` Python lib in-memory, lifespan startup 빌드
- Hybrid retrieval = BM25 + Dense → RRF k=60 (Reranker 미도입)
- `RRF_MIN_SCORE` 임계로 false hit 차단 (plan tuning)
- spec-6 §5.5/§5.6/§5.7 후처리 룰 + §5.8 embedding 일관성 룰 그대로 수용
- Solar 비교 prompt = per-card 1 chat + 통합 출력 (comparable / severity / summary / commentary / comparisons / highlights)
- prompt contract 9 안전 룰 + temperature=0 + JSON mode + retry 1 후 fail-fast
- risk_level 가중합 (red×3 + amber×1, 0=low / 1-3=medium / 4+=high)
- risk-critical 후처리 보정 없음 (prompt 안전 룰 6 단독)
- 변호사 CTA = 카드 amber/red + 리포트 medium/high
- ReportResponse 8 Pydantic 클래스 (Mark / Paragraph / ClauseMetadata / 3 ComparisonCell subclass / Comparisons / ClauseCard / RiskSummary / ReportResponse)
- assembling = 줄바꿈 분할 + substring marks 매핑 + comparable=false drop
- placeholder 흐름 = 6 필드 walker (`restore_for_live`)
- metadata 3 필드 = Document Parse layout 의존, 미지원 시 false 고정
- 다중 dimension 카드 = retrieval dimension filter 합집합 + top-1

### 9.2 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-5 | `pre_mask_for_external` / `restore_for_live` / `mask_for_db` 구현 본체. 본 spec 는 *호출 site* 만 명시 |
| spec-6 | Chroma collection / Pydantic / dimension filter / dedup / sort 룰 본체. 본 spec 는 호출 |
| spec-7 | Upstage 호출 본체 (parse / extract / chat / embed). 본 spec 의 classify / compare 는 spec-7 의 `chat.chat_json` wrapper 통과 |
| spec-8 | classifying / retrieving / comparing / assembling stage 의 `_enter_stage` event emit. retrieving 의 item 단위 emit (running + done) helper |
| spec-10 | ReportResponse Pydantic 의 *위치* + OpenAPI export. 본 spec 의 8 클래스 import |
| spec-13 | RiskCard / ComparisonGrid / DistributionBar / PrecedentBox / AnchoredClause 의 본 spec 필드 소비. 미가용 라벨 문구. 변호사 CTA 배너 시각 |
| spec-15 | sample reports 의 iterative narrative 회로 (§10.5.2). 본 spec 룰 적용 후 narrative 와 대조 |

---

## 10. 선행 spec 보정 필요 (본 spec 가 trigger)

후속 plan 단계 진입 시 적용:

- **spec-15 §4 미주**: "1 사용자 조항 → 1 카드" 룰을 "카드 입도 = 조항 단위, *dimension 매핑된 조항만 카드*. 사실 기술 조항 (근무장소·업무내용·계약기간 시작일 등) 은 카드 미생성" 으로 정정
- **spec-7 §2.6 cost log 표**: Solar Chat 의 stage 라벨 `match` / `synth` 폐기 → `compare` + `classify` 단일. `embed` 의 stage = `match` 유지 (retrieving 의 batch embed)
- **spec-8 stage enum 의 의미**: `classifying` 의 의미 재정의 = *조항별 dimension 매핑* (문서종류 분류 미도입). `STAGE_LABELS["classifying"]` 한국어 문구 갱신 검토 (spec-10 §5.1.1 / spec-13 §15.x)
- **spec-5 §4.2 호출 site 표**: `restore_for_live` walker 의 적용 필드 6종 명시. 기존 행 (live restore — `restore_report_for_live` walker) 의 *적용 범위* 가 본 spec 의 ReportResponse 모양으로 확장
- **spec-5 §5.4 `pre_mask_for_external` 시그니처**: `pre_mask_for_external(clauses) -> tuple[list[ExtractedClause], dict[str, str]]` — (masked_clauses, parties_mapping). 매핑 dict 는 본 spec `AnalysisResult.parties` 의 source. 기존 단일 string 시그니처가 있으면 batch 버전 추가
- **spec-8 §2.2 `analyze_to_clean_report` 반환 타입**: `ReportResponse` → `AnalysisResult { report, parties }` 갱신. `_analyze_with_stage_events` 의 반환도 동일
- **spec-8 §6.1 PendingOptIn.parties 채우는 source**: `AnalysisResult.parties` (본 spec §8) 명시
- **spec-8 §7.1 `_complete_pipeline_pending_optin`**: `analysis.report` / `analysis.parties` 분기로 PendingOptIn 채우는 호출 site 갱신
- **spec-10 §7.x ReportResponse**: 본 spec §7.1 의 8 Pydantic 클래스 내용 채움. 위치 (`backend/src/app/api/schemas.py`) 는 spec-10 그대로
- **spec-13 §13.x**: clauses[].paragraphs[].marks[].severity / clauses[].metadata.has_table·has_stamp·has_handwriting / source_text·commentary_text 필드 확정. ComparisonGrid 의 severity-aware 분기 — *clauses[] 는 red/amber 만* (옵션 Q drop). green 카드 시각 미노출. 미가용 라벨 = ComparisonCell.relevant=false + reason 표시. 리포트 상단 변호사 CTA 배너 = risk_summary.lawyer_cta. **summary 라인 component 신규** — "총 N 조항 검토 / 위반 X / 부합 Y" (`RiskSummary.total_clauses / red_count+amber_count / green_count` source). **에러 화면** `analysis_no_clauses` error_code 의 시각·문구 정합 (spec-13 §13.5 InlineReportError 확장)
- **spec-7 §5.1 error_code 표**: `analysis_no_clauses` 1행 추가 — non-retryable, "근로계약서 조항을 인식하지 못했습니다"
- **spec-8 §2.1 run_pipeline**: `NoClausesError` catch 분기 → `_fail_stage(error_code="analysis_no_clauses")` + ErrorEvent publish. `UpstageError` 계층 통합 또는 별도 분기 (plan 단계 선택)
- **spec-10 §6 error_code 매핑**: `analysis_no_clauses` HTTP 422 또는 ProblemDetails 표현 추가
- **spec-15 §10.2 sample 1 narrative**: "위반 0, 안내 카드 1-2건 (계약기간·관할 정보) → 카드 다수 *녹색*" → "위반 0, **amber 안내 카드 1-2건** + **summary 라인 '총 N 조항 검토 / 위반 0 / 부합 다수'**" 로 갱신. iter 회로의 sample 1 HTML 측 narrative 도 amber 1-2 카드 산출 가능한 조항 구성으로 조정
- **spec-1 §4.1 Layer 3 표**: Hybrid Retrieval 알고리즘 구성 = "BM25 + Dense → RRF (Reranker 미도입)" 로 정정. spec-1 원안 (4-stage) 의 Reranker 제거
- **spec-1 §5 환경변수 표**: `RETRIEVAL_CONCURRENCY=5`, `RRF_K=60`, `RRF_MIN_SCORE=0.01` (plan 실측 후 tuning), `COMPARE_SEED=42` (Upstage 지원 시), `SOLAR_SEED_SUPPORTED=false` (기본값, 실측 후 true 가능) 추가. 기존 `UPSTAGE_RERANKER_CONCURRENCY=5` 제거
- **spec-1 §6 실패 모드 표**: Reranker 실패 항목 제거. BM25 / RRF / Dense 결합 단계의 fail-fast 명시 (Chroma query / BM25 lookup 모두 in-process 실패 = 분석 fail)
- **spec-1 §11 향후 확장 경로**: "한국어 형태소 분석기 (Mecab/Khaiii) 도입", "Reranker 채택 (Upstage endpoint 안정화 시)" 2행 추가

---

## 11. 확정 사항 요약 (후속 spec / plan 의 전제)

- **카드 입도** = dimension 매핑된 조항만 (spec-15 §4 정정 trigger)
- **classifying stage** = Solar dimension 매핑 batch chat 1회 (호출 1, latency 1-2s)
- **Hybrid Retrieval** = BM25 + Dense → RRF (Reranker 미도입). BM25 = `rank_bm25` in-memory, lifespan startup 빌드
- **RRF k=60** + `RRF_MIN_SCORE` 임계 (plan tuning)
- **spec-6 후처리 룰** 그대로 수용 (§5.5/§5.6/§5.7 + §5.8 embedding 일관성)
- **Solar 비교** = per-card 1 chat + 통합 출력
- **prompt contract** = 9 안전 룰 + temperature=0 + JSON mode + retry 1 후 fail-fast. 정확 prompt 문구·few-shot 은 plan tuning
- **risk_level** = 가중합 (red×3 + amber×1, 0=low / 1-3=medium / 4+=high)
- **risk-critical 후처리 보정** = 없음 (Solar prompt 안전 룰 6 단독)
- **변호사 CTA** = 카드 amber/red + 리포트 medium/high
- **위반 카드만 시각 노출 (옵션 Q)** = `ReportResponse.clauses` 는 red/amber 만. green 카드는 `RiskSummary.green_count` 로만 표현. summary 라인 ("총 N 조항 검토 / 위반 X / 부합 Y") = spec-13 신규 component
- **carded N=0 → 분석 fail** = `NoClausesError(error_code="analysis_no_clauses")` raise → spec-8 catch → RFC 7807 응답. *모두 green* (분석 성공 + 위반 없음) 과 구분
- **ReportResponse 8 Pydantic 클래스** (Mark / Paragraph / ClauseMetadata / 3 ComparisonCell subclass / Comparisons / ClauseCard / RiskSummary / ReportResponse). `RiskSummary` 에 `total_clauses` 필드 추가
- **assembling** = 줄바꿈 분할 + substring marks 매핑 + comparable=false drop
- **placeholder 흐름** = 6 필드 walker (`restore_for_live`). placeholder ↔ 실제값 매핑 dict (`parties`) 는 `AnalysisResult` 로 본 spec 산출에 포함. spec-5 `pre_mask_for_external` 가 매핑 생성, spec-8 PendingOptIn 가 영속, walker 가 GET /result 시점 복원
- **`analyze_to_clean_report` 산출 타입** = `AnalysisResult { report: ReportResponse, parties: dict[str, str] }`. spec-8 §2.2 갱신 trigger
- **metadata 3 필드** = Document Parse layout 의존, 미지원 시 false 고정
- **다중 dimension 카드** = retrieval dimension filter 합집합 + top-1

---

## 12. 실측 체크리스트 (plan 단계)

```
[ ] rank_bm25 의 startup build < 100ms (자료 ~90 row)
[ ] 한국어 토큰화 휴리스틱 (공백 + char-bigram) 의 retrieval 정확도 실측 — 미달 시 형태소 분석기 도입 별도 spec
[ ] BM25 + Dense → RRF 결합 score 분포 측정 → RRF_MIN_SCORE 임계 결정
[ ] Embedding batch=100 1회 + asyncio.gather 의 retrieving stage 총 latency (목표 ≤ 5s, 카드 6 기준)
[ ] Solar dim_classify (carded N=10-20) chat 1회 호출의 dimension 매핑 정확도 (sample 3건 narrative 와 대조)
[ ] Solar dim_classify 환각 key (입력 10 dimension 외) 빈도 — clause 당 dropped 비율 목표 < 5%, 미만 시 prompt 안전 룰 1 (dimension 정의 인라인) finetune
[ ] Solar commentary 의 외부 자료 환각 인용 빈도 — `제\d+조` / `대법원 \d+(다|두|도)\d+` / URL / `법제처`·`국가법령정보` 키워드 패턴 매칭. 입력 자료의 source 측에 매칭 안 되면 환각 (변호사법 §109 회피 narrative 직격). 카드 당 환각 인용 발생률 측정 → 목표 0건, 발견 시 prompt §5.2 "입력 자료 외 외부 자료 인용 금지" 룰 finetune
[ ] Solar compare per-card chat 의 JSON parse 성공률 (spec-7 §8 의 ≥ 95% 와 합산)
[ ] Solar 의 highlights.text_span 이 사용자 원문의 substring 인 비율 (≥ 90% 목표, 미만 시 D-3 안전 룰 8 prompt finetune)
[ ] risk-critical bias 룰 (안전 룰 6) 이 실제 위약/해고/경업 카드에서 amber+ 잡는 비율 (sample 3 narrative 와 대조)
[ ] sample 3건의 risk_level 계산 결과가 spec-15 §10.2 narrative tier 와 일치 (spec-15 §10.5.2 iter 회로)
[ ] Document Parse 의 stamp / handwriting 신호 출력 여부 (미지원 시 metadata 두 필드 false 고정)
[ ] paragraphs 의 줄바꿈 분할 결과가 frontend ClauseViewer (spec-13 §13.1) 가 기대하는 모양과 일치
[ ] _locate_marks 의 substring search 미스 빈도 (목표 < 10%)
[ ] 다중 dimension 카드의 셀 자료 top-1 채택이 narrative 자연 정렬과 일치
[ ] Solar response_format=json_object 의 Upstage Solar Pro 3 지원 여부 (spec-7 §8 의 항목)
[ ] Solar seed 옵션 지원 여부 (미지원 시 결정성 보강 불가, retry 비용으로 흡수)
[ ] _RRF_K=60 의 적정성 (plan 실측 후 조정)
[ ] standards Chroma id 의 base_id 추출이 metadata.base_id 로 정상 동작 (spec-6 §5.5 정합)
[ ] 카드 동시 N=6 처리 시 Solar chat cap=5 + embed cap=1 의 latency 누적 (목표 ≤ 15s)
```

---

## 13. 미주

- (1) BM25 토큰화 — 한국어 형태소 분석기 (Mecab/Khaiii) 미도입. 단순 공백 + char-bigram 휴리스틱. 자료 분량 ~90 row 라 ROI 미발현 가정. plan 실측 후 retrieval 정확도 미달 시 별도 spec
- (2) `RRF_K=60` / `RRF_MIN_SCORE` 의 정확 수치는 plan 실측 후 finetune. 본 spec 는 *결합 알고리즘 + 임계 도입 의도* 만 박음
- (3) §5.5 의 3 기능 (temperature / seed / response_format) 전제 검증 결과는 spec-7 §8 의 실측 결과로 확정. 미지원으로 판명되면 본 spec 재오픈
- (4) Solar 의 highlights.text_span 매칭 실패 (paraphrase) 빈도가 10% 초과 시 D-3 안전 룰 8 prompt finetune. 본 spec 의 `_locate_marks` 룰 자체 변경 없음
- (5) Document Parse 의 stamp / handwriting 신호 미지원 시 metadata 두 필드 false 고정. spec-13 의 `ClauseMetadataBadges` 가 has_table 만 노출
- (6) 다중 dimension 카드의 risk silent miss = §4.5 의 `_select_priority_dimensions` 룰로 close. risk-critical (위약/해고/경업) 포함 카드는 risk-critical 자료를 우선 셀 노출. 일반 dimension 다중 매핑의 자료 쏠림은 가치 손상 작아 vector 자연 정렬 채택
- (7) (3) 과 동일 — §5.5 의 3 기능 묶음에 JSON mode 포함. 별도 미주 불필요
- (8) prebake (Mode A) 의 sample reports 도 본 spec 룰 적용. spec-15 §10.5.2 iter 회로가 narrative 일치 보장. prebake 의 Mode = `A`, job_id = None (spec-7 §2.6 cost log 정합)
- (9) Reranker 미도입 결정의 *재오픈 조건* — Upstage Reranker endpoint 가 공식 docs 에 명시되고 안정 응답 확인 시. plan 실측 또는 시연 후 별도 spec
- (10) carded N 의 상한 — 해커톤 wedge 의 근로계약서 조항 수 ~15 + dimension 매핑된 카드 ~6 가정. 100p 계약서 같은 대규모 입력 시 carded N=30+ 가능 → Solar chat cap=5 의 6 round (30s+) latency 누적. 시연 timeframe 외
- (11) standards collection 의 BM25 인덱싱 = DB 측 1 row (조항 단위 base_id). Chroma 는 row 복제 (chroma_id = `<base_id>__<dim>`). ID 공간 mismatch 해결 = `_expand_standards_bm25` (§4.3) 가 `Bm25Indexes.standards_base_to_chroma` prebake dict 로 base_id 1개 → chroma_id N개 확장. Dense top-K 무관. base_id 1개의 BM25 rank 가 N chroma_id 에 동등 기여하는 점수 인플레이션은 `_post_standards` (§4.5) 의 first-seen base_id dedup 으로 cleanup — 최종 1 base_id 만 채택
- (12) 옵션 Q (위반 카드만 노출) 선택 근거 — 본 서비스 핵심 가치 *위험 발견* 직격. green 카드는 *답이 아니라 부산물*. 4단 비교 패널이 *위험의 깊은 분석* 에 적합, *부합의 평평한 비교* 에 부적절. 안심 신호는 summary 라인 + `RiskSummary.green_count` 카운트 보존으로 cover
- (13) carded N=0 의 두 시나리오 구분 = §3.4 의 `NoClausesError` (분석 fail, 사용자 재업로드) vs §7.2 의 `visible_cards=[]` (분석 성공 + 모두 green, summary 라인 안심 메시지). 둘은 본질이 다름 — 응답 형태 / HTTP status / 사용자 메시지 모두 분리
- (14) `RiskSummary.total_clauses` 의 정의 = IE 추출 전체 조항 수 (사실 기술 + dim 매핑 + 미매핑 모두 포함). summary 라인 "총 N 조항 검토" 의 N source. `total_clauses - red - amber - green = unmapped_count` (사실 기술 조항). 본 spec 는 unmapped_count 별도 필드 미도입 — summary 라인이 *위반 + 부합* 만 표시하면 충분 가정
- (15) Solar commentary 의 외부 자료 환각 인용 (예: "근로기준법 제27조에 따르면..." / "대법원 2019두38000 ..." / `law.go.kr` 임의 URL) 위험 = prompt §5.2 안전 룰 "입력 자료 외 외부 자료 인용 금지" 단독 의존. 후처리 keyword strip 검증 미도입. 변호사법 §109 회피 narrative 직격 risk 인정 — plan 단계 실측에서 환각 빈도 측정 후 prompt finetune (발견 시 §5.2 룰 강화 또는 별도 spec 으로 keyword strip 도입)

# Spec 5 — PII Masking & Data Retention Policy

계약돋보기 backend 의 PII 처리·저장·외부 송신·동의 정책의 단일 진실 공급원. spec-3 §9 (`reports.report_json` 안 PII 마스킹 룰 / redact 대상 / `ip_hash` 알고리즘 — 후자는 spec-4 D-6 로 폐지됨), spec-4 위임 표의 "PII 마스킹 → spec-5" 를 닫는다.

본 spec 가 닫는 범위:
- redact 대상 필드 집합 (B 집합 — 강·중 식별자 카테고리)
- redact 함수의 단일 호출 위치 (egress mask 모델)
- Upstage 외부 송신 전 pre-mask 패턴 (9 패턴)
- opt-in 동의 모델 (모달 시안 / 흐름 / timeout / 디폴트 폐기)
- aggregated_stats 의 8 가드레일 룰 (k-anonymity, 차원 화이트리스트, outlier, 텍스트 quote 0, 사이드 채널, 시간 generalize, 차분 공격, sparse 수용)
- 위탁 고지 UI 정책 (inline 영구 + 매 업로드 체크박스)
- privacy policy 페이지의 최소 항목 목록
- application log / Sentry 의 PII 처리 룰
- 재식별 시도 금지 자체 정책
- 데이터 흐름 안 PII boundary 의 명세

위임 (본 spec 가 닫지 않는 범위):
- 컬럼 추가 / 제거 (`jobs.opt_in`, `aggregated_stats` 테이블) 의 SQL → spec-3 보정 (본 spec 가 trigger)
- 통계 추출 룰 / bucket / 차원 정의 → spec-6
- privacy policy 페이지의 구체 문구 / 레이아웃 → spec-12 / spec-13
- log retention 기간 → spec-14
- pipeline 안 redact 함수의 호출 시점·트랜잭션 경계 → spec-8
- IE 입력 스키마 (어떤 필드를 추출하나) → spec-6

선행 spec 보정 필요 (본 spec 의 결정이 trigger):
- spec-3: `jobs.opt_in` BOOLEAN NULL 컬럼 추가, `aggregated_stats` 테이블 추가, retention 룰에 opt-in 분기 추가
- spec-3 §9 의 "PII 위임" 표에서 `ip_hash` 항목 삭제 (spec-4 D-6 가 이미 컬럼 자체 폐지)

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| D-1 | PII 탐지 방법 | Hybrid — IE 스키마 path 기반 deterministic redact (parties.tenant.name 등) + regex high-precision 패턴 (RRN/계좌/카드 등) 의 backstop. NER 모델·LLM 호출 미도입 |
| D-2 | redact 대상 필드 집합 + 저장 모델 | B 집합 (강 식별자: RRN/외국인등록/여권/운전면허, 금융 식별자: 계좌/카드, 연락 식별자: 전화/이메일, 인적 식별자: 성명/서명·도장, 주소 식별자: 거주지·사업장 상세주소, 제3자 식별자: 사업자등록번호). 저장 모델 = F2-opt-in 안전형 (디폴트 폐기 + opt-in 시 7일 masked report + 영구 가명 집계 + 가드레일 8 룰). opt-in 모달 = 대등 표시 (두 버튼 동등) |
| D-3 | 마스킹 적용 시점 | Single source + egress mask — 메모리 안엔 clean report 유지, DB writer / logger / aggregated extractor egress 시 redact() 단일 함수 통과. live 응답·Solar 입력은 clean. opt-in 결정 timeout = 30 분 → 이후 자동 폐기 (opt-out 간주) |
| D-4 | IP 처리 정책 | spec-4 D-6 와 정합 — `jobs.ip_hash` 컬럼 / `idx_jobs_ip_created` 인덱스 / DAILY_SALT 알고리즘 *모두 미도입*. application log 의 raw IP 는 보존 (spec-14 가 retention 닫음). logger PII redact 룰에서 IP 는 예외 |
| D-5 | Upstage 외부 송신 정책 | 옵션 E — Document Parse 단계는 raw PDF binary 송신 (기술 제약, 불가피). IE / Solar 단계는 송신 전 10 패턴 pre-mask (RRN, 외국인등록, 여권, 운전면허, 사업자번호, 카드, 전화, 계좌, 이메일, reserve 1). 위탁 고지 UI = (α) inline 영구 안내 + 매 업로드 체크박스 ("위 내용을 확인했습니다" 미체크 시 분석 시작 비활성). privacy policy 페이지 footer 링크 상시 |

각 결정의 옵션 비교와 기각 이유는 brainstorming 세션에 보존. 본 문서는 결과만.

---

## 2. PII boundary map

```
사용자 업로드 (PDF/HWP/DOCX)
    │
    └─[로컬 libreoffice]──> PDF/A 변환
            │
            └─[POST /api/v1/jobs, 위탁 고지 체크박스 체크 후]
                    │
                    ├─[Upstage Document Parse, raw binary 송신]──> markdown text  (※)
                    │
                    └─[로컬 메모리 clean text]
                            │
                            ├─[로컬 9 패턴 pre-mask]──> masked text
                            │       │
                            │       ├─[Upstage IE 송신]──> parties / deposit / ... 정형 JSON
                            │       │
                            │       └─[Upstage Solar 송신, masked text + 비교 prompt]──> 비교 해설
                            │
                            └─[메모리 clean report 조립]
                                    │
                                    ├─[SSE / Tier 2 응답, clean]──> 사용자 화면 (자기 이름 그대로)
                                    │
                                    └─[opt-in 모달 대기 (timeout 30 분)]
                                            │
                                            ├─[opt-in = true]
                                            │   └─[egress redact()]
                                            │       ├─> reports.report_json   (masked, 7일 retention)
                                            │       └─> aggregated_stats     (가드레일 8 룰 통과 → 영구)
                                            │
                                            └─[opt-in = false (또는 timeout)]
                                                └─> 메모리 폐기. DB 쓰기 0.
            
[로깅 경로]
    pipeline / 핸들러 / 예외
        └─[logging.Formatter.format() override + Sentry before_send]
                └─[redact() 통과]──> 로그·Sentry (raw IP 는 예외로 보존, spec-14 retention)
```

(※) DP 단계 raw 송신은 §6 의 위탁 고지로 frame.

---

## 3. B 집합 — redact 대상 카테고리

| 카테고리 | 필드 | redact 룰 |
|---|---|---|
| **강 식별자** | 주민등록번호 | `\d{6}-[1-4]\d{6}` → `XXXXXX-XXXXXXX` |
| | 외국인등록번호 | `\d{6}-[5-8]\d{6}` → `XXXXXX-XXXXXXX` |
| | 여권번호 (KR) | `[A-Z]\d{8}` → `[REDACTED_PASSPORT]` |
| | 운전면허번호 | `\d{2}-\d{2}-\d{6}-\d{2}` → `[REDACTED_LICENSE]` |
| **금융 식별자** | 계좌번호 | 6자리 이상 연속 숫자 (-, 공백 허용) → `[REDACTED_ACCOUNT]` |
| | 카드번호 | `\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}` → `[REDACTED_CARD]` |
| **연락 식별자** | 휴대전화 | `01[016789]-?\d{3,4}-?\d{4}` → `010-XXXX-XXXX` |
| | 이메일 | local 부분 첫 2자 + `***@domain` |
| **인적 식별자** | 성명 (당사자) | IE 스키마 path (`*.name`) → `OOO` (3자). regex 본문 backstop 미도입 (false positive 우려) |
| | 서명 / 도장 이미지 | Document Parse 의 image region → placeholder (Tier 2 본 spec 범위 외, spec-13 가 표시 결정) |
| **주소 식별자** | 거주지 / 사업장 상세주소 | IE 스키마 path (`*.address`) → 시·도·구 까지 유지 + 그 뒤 `XXX` (예: "서울시 강남구 XXX") |
| **제3자 식별자** | 사업자등록번호 (고용주) | `\d{3}-\d{2}-\d{5}` → `[REDACTED_BIZNUM]`. 공시 정보이지만 lookup 으로 상호·대표자·주소 역추적 가능. 근로 wedge 의 *고용주 평판 leak* + *제3자 정보 처리 의무* 회피 |

**송신 그대로 (B 집합 제외)**:
- 법인등록번호 — 공시 정보. 본 wedge 단계 분석 차원이 아니므로 보존 정당
- 보증금·월세·임대료·계약기간·위약금 비율·근로조건 등 분석 차원 — PII 아님
- 표준조항·판례 인용 텍스트 — 외부 reference

---

## 4. redact() — egress mask 단일 함수

### 4.1 정의

`backend/src/app/pii/redact.py`. 단일 모듈, 단일 함수.

```python
# 의존: re, app.schemas.report

import re
from app.schemas.report import ReportResponse


_RRN          = re.compile(r"\b\d{6}-[1-4]\d{6}\b")
_FRN          = re.compile(r"\b\d{6}-[5-8]\d{6}\b")
_PASSPORT     = re.compile(r"\b[A-Z]\d{8}\b")
_LICENSE      = re.compile(r"\b\d{2}-\d{2}-\d{6}-\d{2}\b")
_BIZNUM       = re.compile(r"\b\d{3}-\d{2}-\d{5}\b")
_CARD         = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
_PHONE        = re.compile(r"\b01[016789]-?\d{3,4}-?\d{4}\b")
_ACCOUNT_RAW  = re.compile(r"\b\d{2,}(?:[\s\-]?\d{2,}){2,}\b")
_EMAIL        = re.compile(r"\b([A-Za-z0-9_.+-]{1,2})[A-Za-z0-9_.+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_ACCOUNT_MIN_DIGITS = 10  # 한국 은행 계좌 통상 10~14자리. 계약일자 (8자) / 우편번호 (9자) 와 분리


def _redact_account(text: str) -> str:
    """_ACCOUNT_RAW 매칭 후 *구분자 제거 자릿수* ≥ 10 인 경우만 redact.

    계약일자 2026-05-12 (8자) / 우편번호 06236-1234 (9자) 같은 분석 차원과의
    false positive 차단. 카드번호 (16자) / 사업자번호 (10자) 는 적용 순서상
    먼저 _CARD / _BIZNUM 으로 잡혀 ACCOUNT 가 안 봄.
    """
    def replace_if_long(m: "re.Match[str]") -> str:
        digits_only = re.sub(r"[\s\-]", "", m.group(0))
        return "[REDACTED_ACCOUNT]" if len(digits_only) >= _ACCOUNT_MIN_DIGITS else m.group(0)
    return _ACCOUNT_RAW.sub(replace_if_long, text)


def redact_text(text: str) -> str:
    """regex backstop. 본문 문자열 안 식별자를 결정적으로 가린다.

    적용 순서 중요: specific (RRN/카드/사업자번호/전화) → general (계좌). 일반 패턴이
    먼저 매칭되면 specific 라벨이 손실되기 때문 (예: PHONE 이 ACCOUNT 패턴에 잡힘).
    """
    if not text:
        return text
    text = _RRN.sub("XXXXXX-XXXXXXX", text)
    text = _FRN.sub("XXXXXX-XXXXXXX", text)
    text = _PASSPORT.sub("[REDACTED_PASSPORT]", text)
    text = _LICENSE.sub("[REDACTED_LICENSE]", text)
    text = _BIZNUM.sub("[REDACTED_BIZNUM]", text)
    text = _CARD.sub("[REDACTED_CARD]", text)
    text = _PHONE.sub("010-XXXX-XXXX", text)
    text = _redact_account(text)
    text = _EMAIL.sub(r"\1***@\2", text)
    return text


def redact_report(report: ReportResponse) -> ReportResponse:
    """ReportResponse 안 PII 필드를 가린다. IE 스키마 path 우선, 본문 텍스트는 regex backstop."""
    masked = report.model_copy(deep=True)
    _mask_parties(masked.parties)          # *.name → OOO, *.address → 시·도·구 + XXX
    masked.commentary = redact_text(masked.commentary)
    for clause in masked.clauses:
        clause.commentary_text = redact_text(clause.commentary_text)
        # source_text 는 *원본 인용* 이라 보존이 분석 가치. 단 §4.2 호출 site 정책상
        # source_text 도 redact_text 통과 (회복 불가능 PII 차단 안전판)
        clause.source_text = redact_text(clause.source_text)
    return masked
```

`_mask_parties` 의 정확 시그니처와 `ReportResponse` 의 schema 는 spec-10 가 닫는다. 본 spec 는 *마스킹 의도*만 박는다.

### 4.2 호출 site 표

redact() 는 **다음 4 지점에서만** 호출. *다른 위치 호출 금지*.

| Site | 호출 위치 | 비고 |
|---|---|---|
| DB write | `repositories/reports.insert(report)` 진입점 | repository layer 안 강제. 우회 못 함 |
| Logger formatter | `logging.Formatter.format()` override → `redact_text()` 메시지 통과 | 모든 log emit 자동. *IP 는 예외* (§7) |
| Sentry before_send | `sentry_sdk.init(before_send=...)` hook → `redact_text()` payload 통과 | exception payload 자동 |
| aggregated_stats extractor | `services/aggregator.py` 입력 | masked report 만 읽지만 안전판으로 한 번 더 |
| **prebake seed script** | `scripts/seed_reference.py` 의 prebake report 인서트 직전 | fixture PII 안전판. §6.6 의 P-2 룰 |
| **live restore (Mode B Tier 2 응답)** | `api/jobs.py` GET /api/v1/jobs/{id}/result — `OptInStore` 의 PendingOptIn 보유 시 `restore_for_live(report, parties_mapping)` walker | placeholder → 실제값. 6 필드 deep-walk: clauses[].source_text / paragraphs[].text / marks[].text_span / commentary_text / comparisons.standard.diff_text / comparisons.precedent.diff_text (안전판: comparisons.stat.diff_text). spec-9 §7.4 contract |

**호출 안 함 (의도된 clean 통과)**:
- SSE event publisher / Tier 2 응답 builder (`api/jobs.py` 응답 path) — *사용자 자신* 의 결과 stream 이라 clean 의도. 단 SSE event payload 가 *중간 부분 결과* (예: parties 추출 직후) 를 stream 한다면 그 단계도 clean. 어차피 동일 사용자 응답 channel
- Solar prompt builder — pre-mask 통과 + §5.4 의 `{PARTY_*}` placeholder 치환 후 입력. clean 토큰 절대 안 받음 (placeholder 형태로만)
- IE 호출 (이미 9 패턴 pre-mask 통과)
- libreoffice 변환 / Document Parse (raw binary 단계)

### 4.3 egress mask 모델의 정당화 (D-3 결정)

- **메모리 leak 위험 → 수용**: Railway 인스턴스 root 침해 시나리오는 어차피 redact 무관 (root 가 DB·환경변수·소스코드 모두 봄). 메모리 PII 는 process 사망 후 0.
- **opt-in 결정 전 crash → fail-safe**: 메모리 clean report 가 결정 수신 전에 process 사망 → 데이터 소실. 사용자 의도 무관하게 폐기 = privacy 더 안전한 방향이므로 수용.
- **호출 site 가 4 개** → code review 표면 좁음. PR 단계 `grep -rn "redact_text\|redact_report"` 로 위반 검출.

---

## 5. Upstage 외부 송신 pre-mask (D-5)

### 5.1 10 패턴

적용 순서는 specific → general (§4.1 의 코드 순서와 동일). 일반 패턴이 먼저 매칭되면 specific 라벨 손실.

| # | 필드 | regex | 송신 시 처리 |
|---|---|---|---|
| 1 | 주민등록번호 | `\d{6}-[1-4]\d{6}` | `[REDACTED_RRN]` |
| 2 | 외국인등록번호 | `\d{6}-[5-8]\d{6}` | `[REDACTED_FRN]` |
| 3 | 여권번호 | `[A-Z]\d{8}` | `[REDACTED_PASSPORT]` |
| 4 | 운전면허번호 | `\d{2}-\d{2}-\d{6}-\d{2}` | `[REDACTED_LICENSE]` |
| 5 | 사업자등록번호 | `\d{3}-\d{2}-\d{5}` | `[REDACTED_BIZNUM]` |
| 6 | 카드번호 | `\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}` | `[REDACTED_CARD]` |
| 7 | 휴대전화 | `01[016789]-?\d{3,4}-?\d{4}` | `[REDACTED_PHONE]` |
| 8 | 계좌번호 | 구분자 (공백/하이픈) 있는 숫자열 + *구분자 제거 자릿수 ≥ 10* (계약일자·우편번호 false positive 차단) | `[REDACTED_ACCOUNT]` |
| 9 | 이메일 | `[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}` | `[REDACTED_EMAIL]` |
| 10 | (자리 reserve — 향후 외국 신원 식별자) | - | - |

**송신 그대로**:
- 이름, 주소 — IE parties 추출 대상. mask 시 IE 사용 의미 자체 사라짐
- 법인등록번호 — 공시 정보 + 현 wedge 분석 차원 아님
- 계약 본문 (조항·날짜·금액)

### 5.2 송신 단계별

| 단계 | 송신 형태 | pre-mask 적용 가능성 | 결정 |
|---|---|---|---|
| Document Parse | PDF binary | 불가능 (binary 안 regex 못 잡음) | raw 송신, 위탁 고지로 frame |
| Information Extract | DP 결과 text + schema | 가능 | **9 패턴 적용** |
| Solar Pro 3 | masked text + 비교 prompt | 가능 (이미 IE 단계에서 적용된 text 재사용) | **9 패턴 적용 (재확인)** |

### 5.3 구현 위치

`backend/src/app/pii/pre_mask.py`. `redact_text()` 와 분리된 *송신 전용* 함수:

```python
def pre_mask_for_external(text: str, parties: PartiesDict | None = None) -> tuple[str, dict[str, str]]:
    """Upstage 송신 전. (i) 10 패턴 적용 + (ii) parties 가 주어지면 IE 추출 인적값 → enumerated placeholder 치환.

    반환:
        masked_text: 송신용 텍스트 (PII 마스킹 + placeholder 치환 완료)
        mapping:     {placeholder: 실제값} — `{"[PERSON_1]": "김민수", "[ADDRESS_1]": "서울시 강남구 ..."}`
                     spec-9 §7.4 흐름에서 `AnalysisResult.parties` source, spec-8 `PendingOptIn.parties` 로 전파.
                     parties 가 None 이면 빈 dict (10 패턴만 적용된 케이스 — Solar chat 의 후속 호출 등).

    redact_text 와 분리 이유:
    - redact_text 는 DB·로그용. 이름/주소도 OOO/시·도·구 마스킹 (B 집합 영구)
    - pre_mask_for_external 는 송신용. 이름/주소는 placeholder 치환 (live 응답 시 mapping 으로 복원 가능)
    """
    ...
```

호출 위치:
- IE 송신 직전: parties 미정 → `(masked, {}) = pre_mask_for_external(dp_text)` (10 패턴만)
- Solar 송신 직전: IE 결과의 parties 주입 → `(masked, mapping) = pre_mask_for_external(clause_text, parties)` 의 mapping 이 `AnalysisResult.parties` 누적

DP client 는 *호출 안 함* (binary 단계).

### 5.4 Solar 환각 PII 방어 (placeholder 흐름)

§4 의 `redact_report()` 와 §5.1~5.3 의 pre_mask 는 *본문에 있던 PII* 만 잡음. Solar 가 *본문에 없던 PII* 를 환각으로 만들면 둘 다 우회. 한국 이름 regex backstop 은 false positive 우려로 미도입 (§3), IE 스키마 path 도 환각 토큰을 알지 못함. 따라서 *prompt 단계의 placeholder 흐름* 으로 환각 표면 자체를 줄인다.

### 5.4.1 흐름

```
IE 결과 (정형 JSON):
  parties.tenant.name    = "홍길동"
  parties.landlord.name  = "이순신"
  parties.tenant.address = "서울시 강남구 테헤란로 14"
  ...

Solar 입력 (placeholder 치환):
  - parties.* 의 이름·주소 자리를 {PARTY_TENANT_NAME}, {PARTY_LANDLORD_NAME},
    {PARTY_TENANT_ADDRESS} 같은 placeholder 로 prompt 안에 등장
  - 본문 텍스트는 이미 §5.1 의 10 패턴 pre-mask 통과 (RRN/계좌/카드/사업자번호/전화/이메일은
    [REDACTED_*] 토큰으로 마스킹)
  - 즉 Solar 는 *placeholder + masked token + 비-PII 본문* 만 봄

Solar 응답 (한국어 비교 해설):
  - placeholder 가 *그대로 보존* 되도록 prompt 룰 강제 (§5.4.2)
  - 응답 예: "{PARTY_TENANT_NAME} 님의 시급은 표준 시급보다 낮습니다."

후처리:
  - live 응답 (사용자 화면): placeholder → IE 의 실제 값으로 복원 ("홍길동 님의 시급은...")
  - DB egress (redact_report 통과): placeholder → "OOO" 마스킹 ("OOO 님의 시급은...")
  - 즉 *clean source 의 단일 표현* 은 placeholder, *egress 시 분기*
```

### 5.4.2 Solar prompt 의 PII 방어 룰 (spec-5 가 닫는 정책)

spec-7 (upstage-integration) / spec-9 (comparison-engine) 가 구체 wording 을 닫지만 *반드시 포함* 해야 할 룰:

| 룰 | 내용 |
|---|---|
| **H-1** | 본문에서 본 `{PARTY_*}` 형식 placeholder 와 `[REDACTED_*]` 형식 토큰은 **그대로 보존** 한다. 풀어쓰거나 변형하지 않는다 |
| **H-2** | 비교 해설 안에서 *당사자 호칭* 은 (a) placeholder 직접 사용 (`{PARTY_TENANT_NAME}`) 또는 (b) *역할 호칭* ("임차인", "임대인", "근로자", "사용자(고용주)") 만 허용 |
| **H-3** | 본문에 없는 *고유명사* (인명·기관명·실제 주소·실제 사업자명) **생성 금지** |
| **H-4** | 표준조항·판례 인용 시엔 *원문 출처 인용* 만 허용 — 다른 사용자나 가상 인물의 사례 추가 금지 |

### 5.4.3 후처리 복원·마스킹

```python
# placeholder 흐름의 walker 패턴 (spec-9 §7.4 contract)
def restore_for_live(report: ReportResponse, parties_mapping: dict[str, str]) -> ReportResponse:
    """live 응답용 — placeholder 를 mapping 의 실제 값으로 deep-walk 복원.

    6 필드 deep-walk:
      1. clauses[].source_text
      2. clauses[].paragraphs[].text
      3. clauses[].paragraphs[].marks[].text_span
      4. clauses[].commentary_text
      5. clauses[].comparisons.standard.diff_text
      6. clauses[].comparisons.precedent.diff_text
      (안전판: clauses[].comparisons.stat.diff_text — Solar 환각 placeholder 대비)
    """
    ...


def mask_for_db(text: str) -> str:
    """DB egress 용 — placeholder → 영구 마스킹 (OOO / 시·도·구 XXX).
    실제 호출은 redact_report 안에서 이 함수와 redact_text 의 합."""
    text = re.sub(r"\[PERSON_\d+\]", "OOO", text)
    text = re.sub(r"\[ADDRESS_\d+\]", "시·도·구 XXX", text)
    return text
```

- live 응답 path: `restore_for_live(report, parties_mapping)` walker → 사용자 자기 이름·주소 자연 표시
- DB egress path: `mask_for_db()` 통과 → 영속 시 PII 없음
- 즉 메모리 안 *clean source* = Solar 의 placeholder 응답 (`[PERSON_1]` / `[ADDRESS_1]` enumerated 형태). 분기는 egress 시점에만

### 5.4.4 잔여 위험

- Solar 가 placeholder 를 *변형* 출력 (예: `[PARTY_TENANT_NAME]`, `〈PARTY_TENANT_NAME〉`) → 후처리 정규화로 흡수. 정확 정규화는 spec-7 가 닫음
- 룰 위반 시 환각 leak — 해커톤 timeframe 에선 운영자 manual review (시연 전 sample 응답 확인) 가 backstop. 운영 단계 trigger 는 §15 미주
- IE 가 *못 잡은* 본문 안 진짜 이름 → IE false negative 영역. spec-7 가 IE 정확도 검증

---

## 6. opt-in 동의 모델 (D-2)

### 6.1 디폴트 폐기 (F2-opt-in 안전형)

- 분석 완료 직후 결과를 사용자에게 stream (clean text). 그 직후 opt-in 모달 표시.
- 사용자가 명시 동의해야 영속.
- 미동의 / timeout 30 분 / 화면 닫기 → 메모리 폐기. DB 쓰기 0.

### 6.2 모달 시안 (대등 표시)

```
┌──────────────────────────────────────────────┐
│ 분석 결과를 익명 통계에 기여하시겠어요?       │
│                                              │
│ · 이름·주민번호·주소·연락처는 저장 전 모두    │
│   가려집니다 (가명 처리)                      │
│ · 같은 조건 사용자가 5명 미만이면 통계에서   │
│   제외됩니다 (k=5)                            │
│ · 저장 기간: 분석 결과 7일, 익명 통계 영구    │
│ · 본문 원문은 보존되지 않습니다               │
│                                              │
│ [기여하지 않고 삭제]    [기여하기]            │
└──────────────────────────────────────────────┘
```

- 두 버튼 *동등* 표시 (시각 무게·색·크기 동일, 좌·우 위치만 대조)
- 둘 다 명시 클릭. close 버튼 / overlay 클릭 dismiss = "기여하지 않고 삭제" 와 동등 (디폴트 폐기 방향)
- 정확 색·typography 는 spec-11 (design-system) 가 닫음

### 6.3 timeout 정책 + dismiss 매핑

- 분석 완료 → opt-in 결정 수신 사이 *동일 process 메모리 안* clean report 유지
- timeout 시작 시점 = **분석 완료 시점** (사용자에게 결과 stream 완료 즉시). 모달 표시 시점이 아님 (클라 응답 지연·재연결 등으로 모호해질 수 있음)
- 30 분 안 결정 없으면 *opt-out 간주, 메모리 폐기*. 서버 background task 가 `UPDATE jobs SET opt_in=false WHERE id=? AND opt_in IS NULL` 수행
- 30 분 = (a) 사용자가 결과 충분히 읽음 (b) 메모리 점유 과도 안 함 의 균형
- 단일 워커 (spec-1) 의 메모리 부담: 최악 케이스 ~100 KB report × 동시 미결정 수. 해커톤 규모 (~100 jobs/day) 에서 1MB 미만으로 무시 가능

**dismiss 매핑 (클라 측 hook 4 가지 모두 명시 발송)**:

| Hook | 클라 동작 | 서버 처리 |
|---|---|---|
| `[기여하기]` 클릭 | `fetch(POST /opt-in, {opt_in: true})` | opt_in=true → redact-then-insert |
| `[기여하지 않고 삭제]` 클릭 | `fetch(POST /opt-in, {opt_in: false})` | opt_in=false → 메모리 폐기 |
| 모달 close 버튼 | 위와 동일 (opt_in=false) | 동일 |
| 모달 overlay (바깥) 클릭 | 위와 동일 | 동일 |
| `beforeunload` (탭 닫기 / navigate away) | `navigator.sendBeacon('/opt-in', {opt_in: false})` — best effort | 동일 |
| 네트워크 끊김 (발송 실패) | - | timeout 30 분 후 자동 opt_in=false |

즉 *모든 dismiss = 명시 opt_in=false 발송*. timeout 30 분은 *발송 실패 시* 최후 backstop. 정상 흐름에선 거의 발동 안 함.

**서버 idempotency**:

같은 jobs.id 에 대해 `POST /opt-in` 이 여러 번 도착 가능 (예: button click + beforeunload sendBeacon 둘 다 발사). 서버는 *first-write-wins*:

```sql
UPDATE jobs SET opt_in = ? WHERE id = ? AND opt_in IS NULL;
```

이후 도착하는 호출은 `opt_in IS NULL` 조건 실패 → no-op. 사용자 응답은 200 OK (조용히 무시). 정확한 atomicity 는 spec-8 가 닫음.

**crash / restart safety (B + C 결합)**:

분석 완료 → opt-in 결정 사이에 process 가 죽으면 메모리 clean report 소실. DB jobs row 는 `status=done, opt_in=NULL` 로 dangling. 두 layer 로 대응.

| Layer | 동작 |
|---|---|
| **B. lifespan startup cleanup** | 새 process 가 시작되는 즉시 `UPDATE jobs SET opt_in = false WHERE status = 'done' AND opt_in IS NULL` 실행. 이전 process 의 미결정 jobs 를 effective opt-out 으로 일괄 종결. invariant 복구 (`opt_in IS NULL` 인 done jobs 0 건) |
| **C. opt-in 핸들러 메모리 검증** | `body.opt_in is True` 인 경우 memory_store 에 clean report 존재 확인. 없으면 **HTTP 410 Gone** + "분석 결과가 만료되었습니다. 다시 업로드해주세요." 응답. 사용자에게 *silent fail* 대신 *정직한 에러* |

조합 효과:
- 정상 흐름 (crash 없음): B / C 둘 다 발동 안 함
- crash 후 사용자가 "기여하기" 클릭: B 가 이미 false 마킹했지만 C 가 *먼저* 410 응답 → 사용자는 *정확한 안내* 봄
- crash 후 사용자 안 돌아옴: B 가 즉시 정리 → DB 운영 query 일관성 유지

spec-3 §5 retention 룰 (1) 보정 (§12):

```sql
-- 기존: running/queued 만 cancel
UPDATE jobs SET status = 'cancelled', ...
WHERE status IN ('queued', 'running');

-- 추가: opt-in 미결정 done jobs 도 effective opt-out
UPDATE jobs SET opt_in = false
WHERE status = 'done' AND opt_in IS NULL;
```

둘 다 lifespan startup 의 단일 트랜잭션 안에서 실행.

### 6.4 jobs.opt_in 컬럼 (spec-3 보정)

| 컬럼 | 타입 | 제약 | 의미 |
|---|---|---|---|
| opt_in | BOOLEAN | NULL 가능 | NULL = 미결정 / true = 동의 / false = 거부 (또는 timeout) |

retention 보정:
- `opt_in IS NULL` 또는 `opt_in = false` 인 jobs row 는 *report_id 가 NULL* (DB 쓰기 안 됨) 또는 *7일 retention 적용* (spec-3 §5 그대로)
- `opt_in = true` 인 jobs row 의 report_id 가 가리키는 reports row 는 *masked report* (egress mask 통과 후 insert)

### 6.6 prebake / Mode A 의 별도 트랙

INDEX "이미 정해진 사항" 의 데모 핵심 = **Mode A (샘플 직접 조회)**. 큐레이션 sample 3~5종을 prebake 한 fixture report 가 모든 사용자에게 즉시 응답되는 경로. 본 §6 의 opt-in 모델과 *분리된 트랙*.

| 룰 | 내용 |
|---|---|
| **P-1** | sample PDF 는 **운영자가 직접 작성한 fixture** 만 허용. 실제 계약서 익명화 사용 금지. fixture 안 이름·주소·계좌·RRN·전화·이메일·사업자번호는 *가짜 식별자* (예: "홍길동", "서울시 강남구 테헤란로 1번지", "000-0000-0000", "000-00-00000"). spec-15 §10.5.1 의 3 sample 가공 인적 정보 (회사명·근로자명·주소·10자리 사업자번호 — 예: 주식회사 테크스타트 / 김민수 / 서울특별시 종로구 세종대로 1 / 123-45-67890) 가 본 룰과 정합. P-2 second line of defense 가 이 가공 식별자에도 동일 발동 — sample reports 의 인적 정보 영역만 마스킹, 핵심 dimension 카드 영역 마스킹 노출 없음 (spec-15 §10.5.1 정합) |
| **P-2** | prebake 흐름도 `redact_report()` 통과 *강제*. seed script (`scripts/seed_reference.py`) 가 prebake report 를 DB 에 insert 하기 직전 호출. 운영자 실수 (실제 PII 포함 fixture) 대비 second line of defense. §4.2 호출 site 표에 등재 |
| **P-3** | prebake report 는 **opt-in 모델과 별도 트랙**. `samples.prebaked_report_id` 가 가리키는 reports row 는 `jobs.opt_in` 컬럼 무관, 영구 보존. retention 룰의 `NOT IN (SELECT prebaked_report_id FROM samples)` (spec-3 §5) 가 이미 보장 |
| **P-4** | Mode A 직접 조회 응답 = `redact_report` 통과 후의 *masked* report. 운영자 본인 입장에선 가짜 식별자라 가짜 mask. 사용자 입장에선 *다른 사용자의 분석 결과 미리보기* 라 mask 가 자연 — narrative 일관 |
| **P-5** | seed script 가 prebake 시 `redact_report` 명시 호출. 우회 금지 — code review 표면. PR 단계 `grep -rn "redact_report" scripts/` 로 검증 |

### 6.7 Mode 별 동의 흐름 매트릭스

INDEX "이미 정해진 사항" 의 Mode A (샘플 직접 조회) + Mode B (Tier 1 cache hit + Tier 2 라이브) 세 흐름에서 위탁 고지·opt-in·audit 적용 여부.

| 흐름 | 사용자 행동 | Upstage 송신 | 새 PII 영속 | 위탁 고지 (§9) | consent_acknowledged_at | opt-in 모달 (§6) | UI 추가 안내 |
|---|---|---|---|---|---|---|---|
| **Mode A** (sample 카드 클릭) | GET /reports/{prebaked_id} | 0 | 0 (영구 fixture) | X | 해당 없음 (jobs row 없음) | X | - |
| **Mode B Tier 1 cache hit** | PDF 업로드 → sha256 매칭 | 0 (cache hit) | 0 (기존 row 재사용) | O (업로드 의도엔 송신 가능성 포함) | O (jobs row insert 시 기록) | **X** (분석 발생 안 함 = 영속할 새 데이터 없음) | "동일 파일이 이미 분석되어 결과 재사용. Upstage 송신 없음" 라벨 |
| **Mode B Tier 2** (라이브) | PDF 업로드 → cache miss → 분석 | O | O (사용자 opt-in 선택) | O | O | O | (기존) |

**Tier 1 cache hit 의 안전성 narrative**: 후속 사용자의 응답 = 원본 사용자가 opt-in=true 한 *masked* report. 후속 사용자의 본문은 Upstage 에 송신 0, 우리 DB 에도 새 영속 0. 단 *위탁 고지 모달은 본* 상태 (업로드 직전 체크박스) → 사용자 인지엔 "송신 가능성" 만 존재. cache hit 응답 시 *"송신 없음"* 라벨로 안심 강화.

**Tier 1 cache hit 의 consent_acknowledged_at 기록 정당성**: spec-3 D-7 의 "jobs row 를 status=done 으로 직접 insert" 와 정합. *jobs row 가 만들어지면 audit trail 도 자동 기록* invariant 유지.

**Tier 1 cache hit 시 opt-in 미표시 이유**: 새 분석 결과가 *생성 안 됨* → 영속할 새 데이터 0 → 결정 대상 없음. 기존 cache 의 report 는 *이전 결정자* 의 opt-in=true 결과라 새 결정 받을 필요 없음.

### 6.8 발표 narrative 효과

3 단 방어 (§109 회피 / §34 회피 / opt-in 동의 기반 데이터 보존) → 4 단 방어:
1. §109 회피: 비교 사실만 제공, 법률 판단 안 함
2. §34 회피: 수수료 0 외부 무료 송출
3. **§26 위탁 고지: 사용자 명시 인지** (§6 inline 안내 + 체크박스)
4. **opt-in 명시 동의 + 가드레일: 사용자 능동 권한** (본 §6)

---

## 7. application log / Sentry 의 PII 처리 (D-4 보정)

### 7.1 logger formatter override

`backend/src/app/observability/log_format.py`:

```python
import logging
from app.pii.redact import redact_text


class PIIRedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        formatted = super().format(record)
        return redact_text(formatted)
```

- 모든 log emit 이 자동 통과
- `getMessage()` 직접 호출이 아니라 `format()` 단계에서 적용 → record 의 `args` 처리 후 결과 문자열에 적용

### 7.2 IP 는 예외

- D-4 결정: application log 의 raw IP 보존 (사후 abuse trace 운영자 가능성)
- `redact_text()` 의 9 패턴 중 *IP 패턴 미포함* → 자연 예외
- log retention 은 spec-14 가 닫음 (해커톤 환경 24h~7일 권장)

### 7.3 Sentry before_send

```python
import sentry_sdk
from app.pii.redact import redact_text


def _sentry_before_send(event, hint):
    # exception message / breadcrumbs / extra 의 string 값 redact
    if event.get("message"):
        event["message"] = redact_text(event["message"])
    for crumb in event.get("breadcrumbs", {}).get("values", []):
        if crumb.get("message"):
            crumb["message"] = redact_text(crumb["message"])
    return event


sentry_sdk.init(..., before_send=_sentry_before_send)
```

Sentry 활용 자체는 spec-14 가 결정 (해커톤 timeframe 에선 미도입 가능). 본 spec 는 *Sentry 가 도입되면 반드시 통과해야 할 hook* 만 명시.

### 7.4 호출 안 함 — 사용자 식별 가능 raw 데이터

- traceback 의 local variable repr 안 PII (Python `traceback.format_exc()` 의 변수 dump) → Sentry 의 `include_local_variables=False` 강제
- exception arg 안 raw 데이터 (예: `ValueError(f"invalid contract: {raw_text}")`) → 코드 단계에서 raw 를 exception 에 안 담음. spec-7 / spec-8 가 강제
- spec-14 §6 admin endpoint (`recent_errors[].error_type`) 노출 cross-ref: spec-14 가 `_record_job_error(job_id, exc)` helper 하나로 통일 — `error_type = type(exc).__name__` 만 jobs 컬럼에 영속, raw traceback 은 `log.exception()` stdout 만. admin 화면은 `error_type` 만 echo → 사용자 raw 텍스트가 admin 으로 누설될 경로 closed

---

## 8. aggregated_stats — 8 가드레일 룰

### 8.1 정의

`aggregated_stats` 테이블의 *publish 가능한 row 조건*. spec-6 가 구체 추출 룰을 정하더라도 *어길 수 없는 룰*.

| # | 룰 | 강제 방식 |
|---|---|---|
| 1 | k-anonymity ≥ 5 | 같은 (industry, contract_type, dimension_key, bucket) combination count < 5 인 row 는 *publish 안 함* 또는 `count="<5"` 로 suppress |
| 2 | 차원 화이트리스트 | 결합 가능 차원 = `(industry, contract_type) × <단일 차원>` 만. 3차원 이상 결합 row publish 금지. **`dimension_key` 에 식별자 류 (`business_id`, `employer_name`, `tenant_name` 등) 금지** — spec-6 가 어길 수 없음 |
| 3 | bucket 단위 강제 | continuous 변수 (보증금/월세/시급 등) 는 미리 정의된 bucket 으로만. raw value 노출 금지. bucket 정의는 spec-6 |
| 4 | outlier 자동 제거 | 분포 통계 (mean/median) publish 시 상·하위 5% trimmed mean. raw extreme value 노출 금지 |
| 5 | 텍스트 quote 0 | 본문·조항 인용 통계 *절대* 보존 안 함. top-K 표현 통계 금지. count·평균·분포만 |
| 6 | 시간 축 generalize | 계약일자 → 분기 단위. publish 시 일자·주 차원 노출 금지 |
| 7 | 사이드 채널 차단 | `aggregated_stats` 안 컬럼: cache_key / report_id / 사용자 식별 가능 컬럼 *0*. last_hit_at·hit_count 같은 운영 메타 publish 안 함 (운영자 DB 안에는 존재해도 외부 publish 표면엔 없음) |
| 8 | 차분 공격 완화 | aggregated_stats publish 는 *snapshot* 단위 (예: 분기 1회 batch). incremental update 시 prev snapshot 과 차분 row 가 룰 1 (k≥5) 만족 안 하면 publish 보류 |

### 8.2 wedge sparse 통계 수용

- 현 wedge = 근로계약서 (사회초년생). 절대 모수는 큼 (전 근로자) but *직종·산업·계약타입 세분화* 후엔 cell 별로 sparse 가능 (예: 영월 PC방 야간 알바 같은 좁은 조합)
- 8 룰 적용 시 *publish 가능 row 수가 cell 단위로 적을 수 있음*. 좁은 조합에 "흥미로운 통계 부족" 가능
- 이건 **buy 의도**: sparse 한 게 정상. 부족하면 publish 안 함. 시간 누적 → cell 채워짐
- 넓은 조합 (예: "전 직종 시급 분포") 은 모수 충분 → 1년차 부터 publish 가능. wedge 의 *대중적* 차원과 *세분 직종* 차원이 다른 속도로 채워짐을 수용
- flywheel narrative 는 1년차 부터 *넓은 조합* 에서 작동. 좁은 조합은 다년 누적 후 합류. "정직한 사용자 동의 기반 누적" 의 narrative 는 처음부터 가능

### 8.3 spec-6 가 닫는 구체

- industry · contract_type 의 enum 집합
- 각 차원의 bucket 정의 (예: 보증금 → `[0-1000만, 1000-3000만, 3000-1억, 1억-3억, 3억+]`)
- 추출 query (어느 IE 필드 → 어느 dimension_key)
- snapshot publish 주기 (분기 / 반기 / 연 1회)

본 spec 는 *8 룰 만* 박음. spec-6 는 *룰 안에서* 자유.

### 8.4 aggregated_stats 테이블 schema (spec-3 보정 trigger)

| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| id | TEXT | PK | UUID v4 hex |
| industry | TEXT | NOT NULL | spec-6 enum |
| contract_type | TEXT | NOT NULL | spec-6 enum |
| dimension_key | TEXT | NOT NULL | 예: `weekly_hours`, `deposit_bucket`, `penalty_months` |
| bucket | TEXT | NOT NULL | 예: `15-20h`, `1000-3000만`, `2` |
| count | INTEGER | NOT NULL | k≥5 강제 |
| snapshot_id | TEXT | NOT NULL | publish 단위 (예: `2026-Q2`) |
| created_at | DATETIME | NOT NULL DEFAULT CURRENT_TIMESTAMP | publish 시각 |

UNIQUE (industry, contract_type, dimension_key, bucket, snapshot_id).

스키마 SQL · index 정의 · alembic migration 은 spec-3 보정으로 추가.

---

## 9. 위탁 고지 UI (D-5)

### 9.1 채택: 옵션 (α) — inline 영구 + 매 업로드 체크박스

업로드 페이지의 영구 시각 요소. dismiss 불가. 분석 시작 버튼은 *체크박스 미체크 시 비활성*.

### 9.2 시안 (mockup `_mockup-spec-5-consent.html` 의 (α) frame)

```
[ 파일 선택 / 드래그 영역 ]
   └─ 선택된 파일 표시

[ 안내 박스 (inline, 영구 visible) ]
  분석 시작 전 알려드립니다
  · 본문은 분석을 위해 Upstage AI 에 일시 전송됩니다 (처리 위탁)
  · 주민번호·계좌·카드 등 민감 정보는 전송 전 가려집니다
  · 분석 후 데이터 저장 여부는 결과 화면에서 선택하실 수 있습니다
    (디폴트: 저장 안 함)
  [개인정보 처리방침 자세히] (footer 링크와 동일)

[v] 위 내용을 확인했습니다

[분석 시작 — 체크 후 활성화]
```

### 9.3 정책

- 안내 박스는 *환경* — 페이지 이동·dismiss·접기 불가
- 체크박스 default = unchecked, 매 업로드 마다 reset
- 분석 시작 버튼 disabled until checked
- footer 의 privacy policy 링크와 안내 박스 안 링크는 같은 페이지로 이동
- 모바일 layout 은 spec-11 / spec-13 가 닫음

### 9.4 §26 처리 위탁 고지 충족

- 개인정보보호법 §26-2 가 요구하는 항목 (위탁 업무 / 수탁자 / 데이터 범위) 은 *privacy policy 페이지* 에 명시
- inline 안내 박스 = privacy policy 의 *요약·진입점*
- 체크박스 = 명시 동의 layer (§26 의 *고지* 의무를 *명시 동의* 까지 강화 — 사후 분쟁 안전판)

### 9.5 서버 측 검증 + audit trail

체크박스 frontend 강제 만으로는 devtools bypass 가능 → 서버 측 evidence 가 §26 + 사후 분쟁 입증의 두 번째 layer.

| Layer | 명세 |
|---|---|
| **클라 → 서버** | `POST /api/v1/jobs` body 에 `consent_acknowledged: true` 필드 *필수*. 클라는 체크박스 체크 시에만 true 전송 |
| **서버 검증** | `consent_acknowledged != true` → **422 Unprocessable Entity**. jobs row 생성 안 함. 분석 미시작 |
| **audit trail** | jobs 테이블에 `consent_acknowledged_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP 컬럼. 분석 시작 시 timestamp 자동 기록. `consent_acknowledged_at IS NULL` 은 invariant 위반 (코드 버그) |
| **bypass 인정** | 사용자가 클라 측 변조로 강제 true 전송 가능. 우리 측 의무 = *고지 + 동의 인터페이스 제공* 충족. 추가 layer (zero-knowledge proof 등) 는 운영 단계 trigger (§15 미주) |

audit query:

```sql
-- 특정 jobs 의 사용자 동의 시점 입증
SELECT id, consent_acknowledged_at FROM jobs WHERE id = ?;
-- 분쟁 시 응답: "2026-05-12 14:23:11 UTC 에 consent_acknowledged 시그널 수신"
```

발표 narrative 효과: 체크박스가 *frontend 장식이 아니라 서버 audit trail 까지 박힌* 4 단 방어의 §26 layer 시각화.

---

## 10. privacy policy 페이지 — 최소 항목

spec-12 (frontend-architecture) / spec-13 (ui-interactions) 가 *작성*. 본 spec 는 *항목 목록*만 박음.

| # | 항목 | 본 spec 가 제공해야 할 내용 |
|---|---|---|
| 1 | 처리 목적 | 사용자 업로드 계약서의 분석·비교·해설 제공 |
| 2 | 처리 항목 | 계약서 본문, 위 §3 의 B 집합 식별자 (마스킹 후 영속) |
| 3 | 보유 기간 | opt-in=true: masked report 7일, 가명 집계 영구 / opt-in=false: 즉시 폐기 |
| 4 | 제3자 제공 | 없음 (§17 해당 없음) |
| 5 | **처리 위탁 (§26)** | 수탁자: Upstage AI Inc. / 업무: OCR·추출·비교 분석 / 송신 범위: §5.1 의 9 패턴 pre-mask 후 본문 + 분석 필수 필드 (이름·주소) |
| 6 | 정보주체 권리 | 익명 서비스라 *접근·정정·삭제 요청 처리 불가능* 명시. opt-in 결정 시점이 사실상 *유일한 삭제 권한 행사 지점* |
| 7 | 안전성 확보 조치 | egress mask · 9 패턴 pre-mask · 가드레일 8 룰 · APP_SECRET 분리 보관 |
| 8 | 재식별 시도 금지 | §11 본문 그대로 |
| 9 | 정책 변경 시 고지 | 해커톤 timeframe 외 — 운영 단계 추가 |

---

## 11. 재식별 시도 금지 자체 정책

- aggregated_stats 의 *어떤 row 도 개별 사용자에게 역추적되어선 안 됨*
- 운영자 (개발자 본인 포함) 의 재식별 시도 = 개인정보보호법 §28-5 위반 (3년 이하 징역 / 3천만 원 이하 벌금). 본인도 동일 적용
- 룰:
  - 운영 query 가 `aggregated_stats` 와 `reports.report_json` 을 *결합* 하는 쿼리 금지 (코드 review 표면)
  - 운영자가 raw report_json 을 *읽을 수 있는 시점* 은 7일 retention 안 디버깅·후속 처리 한정. 분석·집계·외부 공유 금지
  - 운영자가 raw IP 를 raw report 와 결합하는 쿼리 금지

본 정책은 *문서 선언* 이며 자동 강제는 안 함. PR review 의 명시 항목.

---

## 12. spec-3 보정 사항 (본 spec 가 trigger)

spec-5 확정 후 spec-3 에 적용할 패치:

| 패치 | 내용 |
|---|---|
| spec-3 D-1 의 "4 테이블" 표현 | "5 테이블 (jobs / cache_entries / reports / samples / aggregated_stats)" 로 갱신 |
| `jobs.opt_in` 컬럼 추가 | BOOLEAN NULL, NULL=미결정 / true=동의 / false=거부 |
| `jobs.consent_acknowledged_at` 컬럼 추가 | DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP. §9.5 의 audit trail. NULL 은 invariant 위반 |
| `aggregated_stats` 테이블 추가 | §8.4 의 schema |
| retention 룰 보정 | `opt_in IS NULL OR opt_in = false` 인 jobs 의 report_id 가 NULL 이면 무시 (DB 쓰기 안 됨). report_id 있고 opt_in = true 인 경우만 기존 7일 retention 적용 |
| retention 룰 (1) 확장 (startup cleanup) | spec-3 §5 의 (1) 에 다음 SQL 추가: `UPDATE jobs SET opt_in = false WHERE status = 'done' AND opt_in IS NULL` — 이전 process 미결정 jobs 의 effective opt-out 일괄 종결 |
| §9 위임 표에서 `ip_hash` 항목 삭제 | spec-4 D-6 와 정합 (이미 폐지된 컬럼). spec-5 는 redact 룰만 추가 |

spec-3 본문 §9 의 "위임 (spec-5 가 닫지 않는 범위)" 표가 본 spec 의 §1 결정 표로 모두 닫혔음을 spec-3 에 반영.

---

## 13. 의존 / 위임

### 본 spec 의 확정 사항 (후속 spec 의 전제)

- redact() 호출 site 가 §4.2 의 4 지점으로 제한 — 다른 위치 호출 금지
- pre_mask_for_external() 호출 site 가 IE / Solar 송신 직전 으로 제한
- 디폴트 = 분석 후 폐기. opt-in true 일 때만 영속
- aggregated_stats 의 8 가드레일 룰을 *후속 spec 어떤 결정도 어길 수 없음*
- 위탁 고지 inline 안내 박스 + 체크박스 = 업로드 페이지의 *환경*

### 본 spec 의 미해결 / 위임

| 위임 대상 | 항목 |
|---|---|
| spec-3 보정 | §12 의 패치 목록 |
| spec-6 (domain-schema) | aggregated_stats 의 dimension_key 집합, bucket 정의, snapshot publish 주기 |
| spec-7 (upstage-integration) | pre_mask_for_external() 의 호출 정확 위치 (IE client / Solar client 안), DP 의 raw 송신 흐름의 구체, §5.4 의 placeholder 치환·복원·마스킹 흐름의 구체 구현 위치, Solar 응답 placeholder 변형 (`[PARTY_*]`, `〈PARTY_*〉` 등) 의 후처리 정규화 |
| spec-9 (comparison-engine) | Solar prompt 의 §5.4.2 H-1~H-4 룰 정확 wording, 시연 전 sample 응답의 환각 검출 manual review 절차 |
| spec-8 (pipeline-orchestration) | opt-in 모달 대기 중 메모리 lifecycle, 30 분 timeout cron, opt-in=true 일 때의 redact-then-insert 트랜잭션 경계 |
| spec-10 (api-contract) | `ReportResponse` 의 schema (parties / clauses / commentary 의 정확 path), `POST /api/v1/jobs/{id}/opt-in` 엔드포인트 정의 (410 Gone 응답 포함 — 메모리 만료 시), `POST /api/v1/jobs` body 의 `consent_acknowledged: bool` 필수 필드 + 422 응답 정의 |
| spec-11 (design-system) | 위탁 고지 안내 박스 / 체크박스 / opt-in 모달의 정확 색·typography |
| spec-12 (frontend-architecture) | privacy policy 페이지 정적 경로, footer 링크 wiring |
| spec-13 (ui-interactions) | 안내 박스 영구 visible 강제 (스크롤·접기 불가), 체크박스 reset 시점, 체크박스 체크 시에만 POST body 에 `consent_acknowledged: true` 발송 wiring, opt-in 모달 dismiss 4 가지 hook (close 버튼 / overlay / beforeunload sendBeacon / button click) 의 정확 wiring, 모달 동등 표시의 정확 색·크기·간격, §6.7 Mode 매트릭스의 UI 분기 (Mode A 안내 박스·모달 미표시 / Tier 1 cache hit 시 "Upstage 송신 없음" 라벨 / Tier 2 기존 흐름) |
| spec-14 (observability) | application log retention, Sentry 도입 여부와 retention |

---

## 14. 실측 체크리스트 (plan 단계 검증)

```
[ ] redact_text() 10 패턴이 한국 근로계약서 sample 에서 false negative 0
[ ] redact_text() 의 false positive (정상 단어가 mask 됨) sample 검증 — 특히 계좌번호 패턴이 년도·전화·계약일자와 충돌하는지
[ ] PHONE 패턴이 ACCOUNT 패턴보다 *먼저* 적용되어 "010-1234-5678" 이 `[REDACTED_ACCOUNT]` 가 아닌 `010-XXXX-XXXX` 로 가려지는지 (라벨 정확도)
[ ] 사업자등록번호 (`123-45-67890`) 가 `[REDACTED_BIZNUM]` 으로 가려지는지. 운전면허 패턴 (`12-34-567890-12`) 과 boundary 충돌 없는지
[ ] 계약일자 (`2026-05-12`, 8자) 가 `[REDACTED_ACCOUNT]` 로 mask **안 됨** (≥10자리 룰)
[ ] 우편번호 (`06236-1234`, 9자) 가 `[REDACTED_ACCOUNT]` 로 mask **안 됨**
[ ] 진짜 계좌번호 (`123-456-789012`, 12자) 는 `[REDACTED_ACCOUNT]` 로 mask **됨**
[ ] pre_mask_for_external() 통과 후 IE 가 lease_term / start_date / end_date / hourly_wage 정확 추출 (계약일자가 보존됨을 IE 응답으로 확인)
[ ] Solar 응답 commentary 안에 IE 추출 당사자명이 `{PARTY_*_NAME}` placeholder 형태로 *보존* (clean 이름 그대로 나오지 않음)
[ ] live 응답의 restore_for_live() 통과 후 placeholder 가 IE 실제 값으로 복원
[ ] DB egress 시 mask_for_db() 통과 후 placeholder 가 `OOO` 로 마스킹
[ ] redact_report() 의 IE 스키마 path (`parties.*.name`, `parties.*.address`) 가 spec-10 의 ReportResponse 와 정확 매칭
[ ] pre_mask_for_external() 호출 후 IE 가 여전히 parties.name / parties.address 추출 가능 (이름·주소 보존 확인)
[ ] pre_mask_for_external() 호출 후 IE 응답에 [REDACTED_*] placeholder 가 그대로 남는지 (IE 가 마스킹된 토큰을 그대로 보존하는지)
[ ] logger formatter 가 모든 log emit 에 적용 — 임의 log.info("test 900101-1234567") 출력 시 RRN 마스킹 확인
[ ] Sentry before_send hook 이 exception payload 의 message·breadcrumb·extra 모두 통과
[ ] opt-in=false 또는 timeout 시 메모리 clean report 가 즉시 폐기 — gc 확인 (weakref 등 활용)
[ ] opt-in=true 시 reports.report_json 안에 B 집합 PII 0건 — sample upload 후 sqlite3 로 직접 확인
[ ] opt-in 모달 dismiss (close / overlay 클릭) = opt-out 매핑 동작
[ ] aggregated_stats publish 시 k<5 row 가 자동 suppress 또는 "<5" 표기
[ ] 안내 박스가 업로드 페이지에서 *항상* visible — 스크롤·접기 불가
[ ] 체크박스 unchecked 시 분석 시작 버튼 disabled (HTML attribute + 시각적 disabled 상태)
[ ] 체크박스 reset 시점: 업로드 새로 했을 때 / 페이지 reload 했을 때
[ ] privacy policy 페이지 footer 링크가 모든 페이지에 노출
[ ] application log 에 raw IP 가 보존 (PII redact 룰에서 IP 예외 확인)
[ ] POST /api/v1/jobs body 에 `consent_acknowledged: true` 미포함 시 422 응답 + jobs row 미생성
[ ] POST /api/v1/jobs 성공 시 jobs.consent_acknowledged_at 가 NOT NULL 로 자동 기록 (CURRENT_TIMESTAMP)
[ ] opt-in 모달 dismiss 4 hook (close / overlay / beforeunload / button) 이 *모두* opt_in=false POST 발송 — Network 탭 확인
[ ] 같은 jobs.id 에 opt-in POST 가 동시·반복 발송돼도 first-write-wins (두 번째는 200 OK 조용히 무시)
[ ] lifespan startup 직후 `UPDATE jobs SET opt_in=false WHERE status='done' AND opt_in IS NULL` 실행되어 이전 process 미결정 jobs 가 0 건이 됨
[ ] process restart 시뮬레이션 후 사용자가 "기여하기" 호출 시 410 Gone 응답 (메모리 비어있을 때)
[ ] raw report 안 ReportResponse → redact_report 의 deep copy 가 메모리 leak 없음 (대용량 sample 100MB 가정 100건)
```

---

## 15. 미주 (plan / 후속 spec 에서 채울 빈칸)

- IE 가 `[REDACTED_RRN]` 같은 placeholder 토큰을 입력으로 받았을 때의 추출 동작 — 실측 필요. IE 가 토큰을 빈 값으로 처리하면 OK, 추가 환각 시도하면 prompt engineering 으로 명시적 무시 지시 (spec-7)
- Solar 가 비교 해설 생성 시 환각으로 PII 재구성 — §5.4 의 placeholder 흐름 + H-1~H-4 룰로 해결. 잔여 위험: placeholder 변형 출력 (spec-7 의 후처리 정규화) / NER backstop 도입 trigger (공개 운영 단계 + 시연 sample 응답에 환각 1건이라도 검출 시)
- regex `_ACCOUNT` 패턴의 계약일자·우편번호 false positive — §4.1 의 `_redact_account` 가 ≥10 자리 강제로 해결. 잔여: 10자리 미만 짧은 계좌 (인터넷전문은행 일부) 는 mask 안 됨 — IE 스키마 path 의 payment_account 가 backstop. 한국 은행 계좌 자릿수 분포 corpus 실측 시 8 자리로 낮출지 검토
- 한국 성씨 사전 기반 이름 mask 의 backstop 도입 여부 — 현재 미도입 (false positive 우려). IE 스키마 path 만으로 충분한지는 실측 후 결정
- opt-in 모달 dismiss UX 의 정확 매핑 — close 버튼 명시 표시? overlay 클릭 무효? spec-13 가 닫음
- 30 분 timeout 의 사용자 경험 — 사용자가 결과 다시 보러 와서 "통계 기여" 결정하려 했는데 timeout 됐을 때의 안내 메시지 (spec-13)
- prebake fixture 의 검증 — P-1 룰이 "가짜 식별자" 만 허용. 실제 작성 시 운영자 자체 review (`grep -rn "주민\|RRN\|전화\|01[0-9]" data/samples/`) 로 가짜 placeholder 외 raw 숫자열 없는지 확인. fixture 검증 CI 가 추가되면 spec-16 (dev-and-test-strategy) 보정
- opt-in 결정의 사용자 인증 — 현 spec 은 jobs.id (UUID v4, 122-bit entropy) 단독 식별으로 충분 (해커톤 시연 timeframe). 운영 단계 진입 (장기 운영, 다중 운영자, 외부 공격자 표면) 시 *consent_token* 또는 *sha256 proof* layer 추가 검토. trigger 조건: (a) public launch 또는 (b) 시연 후 service 유지 결정 또는 (c) jobs.id 의 log·SSE·analytics 노출 표면 확장

# 복잡한 근로계약서 PDF 합성 — 설계

## 1. 목적

Upstage Document Parse + Information Extract API 와 OpenAI ChatGPT API 의 한국어 근로계약서 처리 성능 차이를 측정하기 위한 **입력 PDF 1건**을 합성한다.

도장 2개 + 사인 2개 + 손글씨 특약 3줄 + 별지 표가 혼재된 어려움 강도 **L3** 수준 PDF. 일반적인 디지털 PDF 보다 OCR/시각 인식 측면에서 의미 있게 어려운 시험대.

본 spec 범위: **PDF 합성 1건만**. 벤치마크 호출 코드, 메트릭, 자동 채점 로직, 발표 자료는 후속 spec 으로 분리한다 (§9 참조).

## 2. 산출물

| 경로 | 내용 |
| -- | -- |
| `backend/seed/samples/sample-4-complex.html` | HTML 소스 (Playwright 입력) |
| `backend/seed/sample_pdfs/sample-4-complex-A.pdf` | Pillow 코드로 만든 도장/사인 사용 변형 |
| `backend/seed/sample_pdfs/sample-4-complex-B.pdf` | 외부 도구로 만든 도장/사인 사용 변형 |
| `backend/seed/samples/sources/stamps/sample-4/{*.png}` | 도장 PNG asset (A·B 분리 폴더) |
| `backend/seed/samples/sources/signatures/sample-4/{*.png}` | 사인 PNG asset (A·B 분리 폴더) |
| `backend/seed/samples/sample-4-complex.gt.json` | 정답지 (후속 자동 채점 base) |
| `backend/scripts/gen_stamps.py` | A 방식 도장/사인 PNG 생성기 (Pillow) |
| `backend/scripts/render_sample4.py` | Playwright HTML→PDF 렌더러 (A·B 두 변형 출력) |
| `backend/seed/README.md` | sample-4 항목 추가 |

A·B 두 변형은 모두 보존하고, 발표 시 시각적 임팩트 더 좋은 쪽을 채택한다. 채택 후에도 다른 변형은 비교 자료로 디스크에 남긴다.

## 3. 본문 콘텐츠 (가공 dummy)

- **회사**: (주)스타티오
- **대표**: 김민수
- **근로자**: 이지영 (생년월일·주소·연락처는 마스킹 처리된 dummy)
- **직무**: 마케팅 콘텐츠 매니저
- **월 임금**: 2,800,000원 (포괄임금제 아님)
- **근로시간**: 09:00 ~ 18:00 (휴게 60분)
- **근무지**: 서울특별시 강남구
- **계약기간**: 2026-06-01 ~ 2027-05-31
- **베이스 양식**: 노동부 표준근로계약서 (양식 자체는 저작권 free, 텍스트 그대로 활용)
- **페이지 구성**: 본문 1쪽 + **별지 임금명세표 1쪽** = 총 2쪽

**손글씨 특약 3줄** (회색지대 — 적법성 모호):

1. 수습기간 6개월, 수습 중 임금 80%
2. 야간/주말 근무 시 추가수당은 별도 협의
3. 퇴사 시 30일 전 서면 통보

위 특약은 위법 가능성이 있으나 명백한 위반은 아닌 회색지대 내용. 후속 분석 단계 데모에서 "Upstage 가 손글씨 잡았기 때문에 표시 가능 / GPT 는 못 잡으면 분석 단계까지 누락" 메시지에 활용 가능.

## 4. L3 시각 효과 명세

### 4.1 도장 (2개)

| 도장 | 위치 | 효과 |
| -- | -- | -- |
| 회사 직인 (원형, "(주)스타티오") | page 1, 대표 서명란 옆 | `transform: rotate(5deg)`, `opacity: 0.85`, `filter: blur(0.5px)`, **표 셀 우상단 침범** |
| 대표 인장 (원형, "김민수") | page 1, 대표 서명란 위 | `transform: rotate(-3deg)`, `opacity: 0.9`, 회사 직인과 일부 겹침 |

색상은 한국 인주 빨강 근사 (`#C0392B` 또는 `#C8102E`).

### 4.2 사인 (2개)

| 사인 | 위치 | 효과 |
| -- | -- | -- |
| 대표 김민수 사인 | page 1, 대표 서명란 | 도장과 일부 겹침, 한글 손글씨 폰트 |
| 근로자 이지영 사인 | page 1, 근로자 서명란 | 한글 손글씨 폰트 |

### 4.3 손글씨 특약 (3줄)

- 위치: 본문 우측 여백 또는 조항 사이 빈 공간
- 폰트: 한글 캘리그라피 free 폰트 (예: Google Fonts `Gaegu`, SIL OFL)
- 스타일: `font-size: 14~16px`, `transform: rotate(-2deg)`, 색 `#222` (옅은 검정으로 펜 잉크 흉내)

### 4.4 별지 (page 2) — 임금명세표

- 표 형식 (기본급/식대/교통비/공제 항목/실수령)
- 표 셀 1개에 **추가 도장 침범 케이스** (대표 인장 변형 1개를 셀 우하단에 겹침) → 표 보존 능력 비교에 유용

## 5. 도장 / 사인 PNG 생성 — A · B 두 방식 병행

### 5.1 A. 코드 자동 (Pillow)

`backend/scripts/gen_stamps.py`

도장 생성 요건:
- 원형: `PIL.ImageDraw.ellipse`, 빨강 두께 4px
- 회사명/대표명을 원 둘레 또는 중앙에 배치 (한글 free 폰트)
- 약간 비대칭: 좌표에 random offset ±2px (시드 고정)
- `PIL.ImageFilter.GaussianBlur(radius=0.5)` 로 색번짐
- 알파 0.85 로 반투명
- 회전 5도는 CSS 측 `transform` 에서 처리 (PNG 자체는 정원형 유지)

사인 생성 요건:
- 한글 손글씨 free 폰트 (예: Gaegu, Sunflower)
- `PIL.ImageFont.truetype` 으로 이름 출력 → 투명 배경 PNG

산출 위치: `backend/seed/samples/sources/stamps/sample-4/A/{company.png, ceo.png, ceo-table.png}`, `signatures/sample-4/A/{ceo.png, employee.png}`

### 5.2 B. 외부 도구

- 도장: stampng.com 또는 donue.co.kr (전자계약 도뉴) 에서 회사명/대표명 입력 → PNG 다운
- 사인: signature.com 또는 한글 사인 생성기에서 그려 다운

산출 위치: `backend/seed/samples/sources/stamps/sample-4/B/{...}`, `signatures/sample-4/B/{...}`

외부 도구 약관 확인 후 사용 (사이트마다 free 사용 범위 다름).

## 6. Ground truth JSON 스키마

`backend/seed/samples/sample-4-complex.gt.json`

```json
{
  "sample_id": "sample-4-complex",
  "difficulty": "L3",
  "scenario": "회색지대",
  "pages": 2,
  "fields": {
    "company_name": "(주)스타티오",
    "ceo_name": "김민수",
    "employee_name": "이지영",
    "job_title": "마케팅 콘텐츠 매니저",
    "monthly_wage": 2800000,
    "work_hours": "09:00-18:00",
    "break_minutes": 60,
    "workplace": "서울특별시 강남구",
    "contract_start": "2026-06-01",
    "contract_end": "2027-05-31"
  },
  "handwritten_clauses": [
    "수습기간 6개월, 수습 중 임금 80%",
    "야간/주말 근무 시 추가수당은 별도 협의",
    "퇴사 시 30일 전 서면 통보"
  ],
  "stamps": [
    {"type": "회사직인", "page": 1, "label": "(주)스타티오", "position": "대표 서명란 옆", "overlaps_table": true},
    {"type": "대표인장", "page": 1, "label": "김민수", "position": "대표 서명란 위", "overlaps_table": false},
    {"type": "대표인장", "page": 2, "label": "김민수", "position": "임금명세표 우하단 셀", "overlaps_table": true}
  ],
  "signatures": [
    {"signer": "대표 김민수", "page": 1},
    {"signer": "근로자 이지영", "page": 1}
  ],
  "tables": [
    {
      "page": 2,
      "title": "임금명세표",
      "rows": [
        {"항목": "기본급", "금액": 2800000},
        {"항목": "식대", "금액": 100000},
        {"항목": "교통비", "금액": 50000},
        {"항목": "국민연금", "금액": -126000},
        {"항목": "건강보험", "금액": -99000},
        {"항목": "소득세", "금액": -30000},
        {"항목": "실수령", "금액": 2695000}
      ]
    }
  ]
}
```

후속 spec 의 자동 채점 로직이 위 ground truth 와 API 응답을 diff 한다.

## 7. 작업 순서 (참고)

1. 노동부 표준근로계약서 양식 텍스트 확보 → HTML 골격 작성
2. §3 dummy 콘텐츠 채움
3. `backend/scripts/gen_stamps.py` 작성 → A 방식 도장·사인 PNG 생성
4. B 방식 외부 도구로 도장·사인 PNG 다운 → `sources/.../B/` 저장
5. HTML 에 도장/사인 `position: absolute` 배치 + 손글씨 특약 CSS overlay
6. 별지 임금명세표 표 추가 (page 2) + 표 셀 도장 침범 케이스 1개
7. `backend/scripts/render_sample4.py` 로 Playwright PDF 렌더 → A·B 변형 2개 출력
8. Ground truth JSON 작성 (§6 스키마)
9. PDF 두 변형 시각 비교 후 발표 채택본 결정 (둘 다 보존)
10. `backend/seed/README.md` 에 sample-4 항목 추가

## 8. DoD (완료 기준)

- [ ] `sample-4-complex-A.pdf` 생성됨, 2페이지, 두 도장 + 두 사인 + 손글씨 특약 3줄 + 표 셀 도장 침범 시각 확인
- [ ] `sample-4-complex-B.pdf` 생성됨, 2페이지, 동일 항목 시각 확인
- [ ] `sample-4-complex.gt.json` §6 스키마 모든 필드 채움
- [ ] `gen_stamps.py` 와 `render_sample4.py` 가 reproducible (동일 입력 → 동일 출력 PNG/PDF)
- [ ] 사용 한글 폰트의 라이선스 free 확인 (Gaegu/Sunflower 등 SIL OFL 또는 Apache)
- [ ] 외부 도구 (stampng.com 등) 사용 시 약관에서 발표 자료 사용 가능 여부 확인
- [ ] `backend/seed/README.md` 에 sample-4 신규 항목 추가
- [ ] PDF 두 변형을 직접 시각 검토 후 발표 채택본 결정 (DECISIONS.md 또는 별도 메모에 사유 기록)

## 9. Out of scope (후속 spec)

다음은 본 spec 범위 외, 별도 spec 으로 분리한다:

- Upstage Document Parse + Information Extract API 호출 코드
- OpenAI ChatGPT (GPT-5/GPT-4o) Vision API 호출 코드
- 자동 채점 로직 (gt.json vs API 응답 diff)
- 평가 메트릭 정의 (필드 일치율, 표 셀 정확도, 도장/사인 인식률, 응답 시간, 비용)
- 발표 자료 (도표·시각화)
- AIHub 71834 (계약 법률 문서 서식 데이터) 통합 — 사용자 다운 진행 중, 받은 후 별도 spec

## 10. 참고

- 기존 `backend/seed/sample_pdfs/sample-1~3` 의 Playwright 렌더 흐름 재활용
- 노동부 표준근로계약서 양식: 양식 자체는 공공저작물로 저작권 free
- 한글 손글씨 폰트 후보: [Gaegu (Google Fonts, SIL OFL)](https://fonts.google.com/specimen/Gaegu), [Sunflower (SIL OFL)](https://fonts.google.com/specimen/Sunflower)
- 도장 외부 생성 후보: stampng.com, donue.co.kr (전자계약 도뉴)

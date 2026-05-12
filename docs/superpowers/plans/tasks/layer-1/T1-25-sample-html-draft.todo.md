---
name: T1-25-sample-html-draft
layer: 1
spec_refs: [spec-15 §10.2, spec-15 §10.5]
depends_on: [T1-16-domain-constants]
status: todo
---

# T1-25 — sample HTML 3건 초안 (narrative 매트릭스 1차)

**Goal:** `data/seeds/samples/sample-{1,2,3}.html` 3건 초안 — sample-1 정상 (위반 0 / 부합 N), sample-2 amber (1-3건 주의), sample-3 red (1건 이상 위약 예정). Layer 2 prebake 의 실 Solar 출력과 대조 후 iterative 조정.

## Files

- Create: `data/seeds/samples/sample-1-normal.html`, `data/seeds/samples/sample-2-warn.html`, `data/seeds/samples/sample-3-violation.html`

## Acceptance test

```bash
# 3 파일 존재
for f in sample-1-normal sample-2-warn sample-3-violation; do
  test -f "data/seeds/samples/${f}.html"
done

# sample-1: "위반 0" 문구
grep -q "위반 0" data/seeds/samples/sample-1-normal.html
grep -q "부합" data/seeds/samples/sample-1-normal.html

# sample-2: 주의 카드 1-3건
grep -q "주의" data/seeds/samples/sample-2-warn.html

# sample-3: 위약 예정 risk_critical 등장
grep -q "위약" data/seeds/samples/sample-3-violation.html

# 모든 파일에 <html> 태그 + 보고서 summary 영역 존재
for f in sample-1-normal sample-2-warn sample-3-violation; do
  grep -q "<html" "data/seeds/samples/${f}.html"
  grep -q -i "summary\|요약" "data/seeds/samples/${f}.html"
done
```

```python
# tests/domain/test_seed_data_samples.py
from pathlib import Path
import re

def test_sample_1_normal_narrative():
    html = Path('data/seeds/samples/sample-1-normal.html').read_text()
    # spec-15 §10.2 sample 1: "총 N 조항 검토 · 위반 0 · 부합 N" summary
    assert re.search(r'총\s*\d+\s*조항', html)
    assert '위반 0' in html
    assert '부합' in html

def test_sample_2_warn_narrative():
    html = Path('data/seeds/samples/sample-2-warn.html').read_text()
    # 1-3건 주의 카드
    warn_count = len(re.findall(r'주의|amber', html, flags=re.I))
    assert warn_count >= 1

def test_sample_3_violation_has_penalty_predetermined():
    html = Path('data/seeds/samples/sample-3-violation.html').read_text()
    assert '위약' in html  # penalty_predetermined risk_critical
    # red severity 표시
    assert re.search(r'red|위반', html, flags=re.I)

def test_all_samples_have_summary_section():
    for name in ['sample-1-normal', 'sample-2-warn', 'sample-3-violation']:
        html = Path(f'data/seeds/samples/{name}.html').read_text()
        assert '<html' in html.lower()
        assert re.search(r'summary|요약', html, flags=re.I)
```

## DoD

- [ ] G-1: acceptance test (bash + pytest) 통과
- [ ] G-2: 3 파일 모두 valid HTML5 (DOCTYPE + html/head/body 태그). 깨진 태그 없음
- [ ] G-3: N/A (HTML 정적 파일, mypy/ruff 대상 아님)
- [ ] G-4: spec-15 §10.2 — sample 1 narrative "총 N 조항 검토 · 위반 0 · 부합 N" summary 라인 정확 포함. spec-15 §10.5 — 3 매트릭스 (normal / warn / violation) 톤이 placeholder 텍스트에 반영

## Implementation pointer

- spec-15 §10.2 narrative 매트릭스:
  - **sample-1 (정상)**: 표준 조항과 모두 부합, RiskList 빈 영역 안내 ("위험 조항이 발견되지 않았습니다"), summary = "총 12 조항 검토 · 위반 0 · 부합 12". 카드는 표준조항 비교 (녹색 마크 카드만)
  - **sample-2 (주의)**: amber 우세 (1-3건). 예: 주휴수당 조항 누락, 연차 부여 일수 미달. summary = "총 12 조항 검토 · 주의 2 · 부합 10". 카드는 주의 (amber) 2장 + 부합 카드
  - **sample-3 (위반)**: red 우세 (위약 예정 1건 이상). 예: "근로계약 위반 시 위약금 100만원 부과" → penalty_predetermined risk_critical violation. summary = "총 12 조항 검토 · 위반 1 · 주의 2 · 부합 9"
- HTML 구조 (모든 sample 공통):
  ```html
  <!DOCTYPE html>
  <html lang="ko">
  <head><meta charset="utf-8"><title>계약돋보기 샘플 리포트</title></head>
  <body>
    <header><h1>계약돋보기 분석 리포트</h1></header>
    <section class="summary"><p>총 N 조항 검토 · ...</p></section>
    <section class="risk-list">
      <!-- sample-1: 빈 영역 / sample-2,3: 카드 -->
    </section>
    <section class="comparison-table">
      <!-- 표준 조항 vs 사용자 조항 비교 -->
    </section>
    <footer><small>본 리포트는 사실 비교만 제공합니다. 법률 판단은 변호사 자문이 필요합니다.</small></footer>
  </body>
  </html>
  ```
- 본 task 는 "초안" 단계 — Layer 2 prebake (실 Solar 출력) 결과와 대조하여 narrative 톤·문구 iterative 조정 (Layer 2 후속 task 에서 PR)
- 한국어 placeholder text 사용, 이모지/이모티콘 금지

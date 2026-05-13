---
name: T2-17-restore-walker-bind
layer: 2
spec_refs: [spec-8 §7.1, spec-10 §6.1]
depends_on: [T1-03-restore-walker, T2-15-optin-store]
status: todo
---

# T2-17 — restore_report_for_live(clean_report, parties) 래퍼

**Goal:** `optin/restore.py` 에 `restore_report_for_live(clean_report: str, parties: list[str]) -> ReportResponse` — Layer 1 walker (T1-03) 호출 wrapper + jobs.status / completed_at 기반 410 분기 source (Layer 3 endpoint 가 사용).

## Files

- Create: `backend/src/app/optin/restore.py`
- Create: `backend/tests/optin/test_restore.py`

## Acceptance test

```python
# tests/optin/test_restore.py
import pytest
from datetime import datetime, timedelta
from app.optin.restore import (
    restore_report_for_live, is_expired_for_live,
)

def test_restore_replaces_party_placeholders_in_paragraphs():
    clean = '{"contract_type":"employment","parties_count":2,"carded_clauses":1,"risk_summary":{"total_clauses":1,"red":0,"amber":0,"green":1,"overall":"low"},"cards":[{"id":"c-1","title":"제1조","paragraphs":[{"text":"$PARTY_0$ 과 $PARTY_1$ 간","marks":[]}],"metadata":{"severity":"green","comparable":true,"dimensions":["wage_weekly_rest"]},"comparisons":{"standard":null,"precedent":null,"stat":null},"summary":"","commentary":""}]}'
    rr = restore_report_for_live(clean, parties=["홍길동", "ACME"])
    text = rr.cards[0].paragraphs[0].text
    assert "홍길동" in text
    assert "$PARTY_0$" not in text

def test_restore_returns_validated_report_response():
    clean = _minimal_clean_json()
    rr = restore_report_for_live(clean, parties=[])
    assert rr.contract_type == "employment"

def test_is_expired_within_30min_false():
    j = _fake_job(status="done", completed_at=datetime.utcnow() - timedelta(minutes=10))
    assert is_expired_for_live(j) is False

def test_is_expired_after_30min_true():
    j = _fake_job(status="done", completed_at=datetime.utcnow() - timedelta(minutes=31))
    assert is_expired_for_live(j) is True

def test_is_expired_non_done_status_true():
    j = _fake_job(status="cancelled", completed_at=None)
    assert is_expired_for_live(j) is True

def test_restore_invalid_json_raises():
    with pytest.raises(ValueError):
        restore_report_for_live("not json", parties=[])
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: T1-03 walker 실호출 (mock 아님)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-8 §7.1 의 parties = 별개 필드 (ReportResponse 안에 두지 않음) — restore 시점에만 합쳐짐

## Implementation pointer

- spec-8 §7.1: `restore_report_for_live(clean_report, entry.parties)` 정확한 시그니처
- spec-10 §6.1: 410 분기 = `status != 'done'` 또는 `now - completed_at > 30min`
- walker 호출 = T1-03 `walk_replace_placeholders(node, parties)` — JSON 파싱 후 dict 트리를 walk 하며 `$PARTY_N$` 치환
- 결과는 `ReportResponse.model_validate(restored_dict)` 로 다시 Pydantic 검증
- `is_expired_for_live` 는 Layer 3 endpoint 가 직접 호출 — 본 모듈은 boolean 만 반환

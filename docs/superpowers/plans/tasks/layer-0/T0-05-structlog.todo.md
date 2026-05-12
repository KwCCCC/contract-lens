---
name: T0-05-structlog
layer: 0
spec_refs: [spec-14 §2.1, spec-14 D-1]
depends_on: [T0-04-settings]
status: todo
---

# T0-05 — structlog 7 필수 필드 + factory

**Goal:** `backend/src/app/logging.py` structlog factory + JSON output + 7 필수 필드 (`timestamp`, `level`, `logger`, `event`, `job_id`, `stage`, `mode`) + lifespan 부착 helper.

## Files

- Create: `backend/src/app/logging.py`, `backend/tests/test_logging.py`

## Acceptance test

```python
# tests/test_logging.py
import json, structlog
from app.logging import configure_logging, get_logger

def test_required_fields(capsys):
    configure_logging(level='INFO')
    log = get_logger('test').bind(job_id='j-1', stage='parsing', mode='B')
    log.info('parse_started', file='/tmp/a.pdf')
    out = capsys.readouterr().out.strip()
    record = json.loads(out)
    for k in ('timestamp', 'level', 'logger', 'event', 'job_id', 'stage', 'mode'):
        assert k in record, f"missing {k}"
    assert record['event'] == 'parse_started'
    assert record['mode'] == 'B'

def test_exception_redaction():
    # raw exception 은 stdout 만, structured field 미영속
    log = get_logger('test')
    try:
        raise ValueError('secret PII 010-1234-5678')
    except ValueError:
        log.exception('caught')
```

## DoD

- [ ] G-1: 위 두 test 통과
- [ ] G-2: `tests/test_logging.py` 추가 case (level filtering, bind chain) 통과
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: 7 필드 모두 모든 output 에 존재 (`get_logger` 가 항상 bind chain 시작점)

## Implementation pointer

- spec-14 §2.1 7 필드 표
- structlog `ProcessorChain`: TimeStamper(fmt='iso') → add_log_level → CallsiteParameterAdder → JSONRenderer
- `mode` 필드 = 'A' (Mode A samples), 'B' (Mode B 업로드), '_' (admin/system)
- `configure_logging(level)` 1회 lifespan startup 호출
- `get_logger(name) -> structlog.BoundLogger` factory
- `log.exception()` 은 traceback 포함 stdout. DB 영속은 spec-14 Q1 `_record_job_error` 가 별도 (T3-18)

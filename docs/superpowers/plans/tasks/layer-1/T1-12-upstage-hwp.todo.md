---
name: T1-12-upstage-hwp
layer: 1
spec_refs: [spec-7 §3.4 추가, spec-1 §3.4]
depends_on: [T1-11-upstage-libreoffice]
status: todo
---

# T1-12 — HWP → PDF 휴리스틱 5MB/10MB + two-phase validate

**Goal:** `upstage/hwp.py` 의 `convert_hwp(file_path: Path) -> Path` — HWP 파일을 PDF 로 변환. 5MB 이하 = pyhwp/textract 직접 시도, 10MB 이하 = libreoffice fallback, 그 이상 = `UpstageError` raise. two-phase validate (변환 전 후).

## Files

- Create: `backend/src/app/upstage/hwp.py`, `backend/tests/upstage/test_hwp.py`

## Acceptance test

```python
# tests/upstage/test_hwp.py
import pytest
from pathlib import Path
from app.upstage.hwp import convert_hwp, HWP_SMALL_LIMIT, HWP_LARGE_LIMIT

def test_size_limit_constants():
    assert HWP_SMALL_LIMIT == 5 * 1024 * 1024
    assert HWP_LARGE_LIMIT == 10 * 1024 * 1024

@pytest.mark.asyncio
async def test_convert_hwp_signature():
    import inspect
    sig = inspect.signature(convert_hwp)
    assert sig.parameters['file_path'].annotation is Path
    assert sig.return_annotation is Path

@pytest.mark.asyncio
async def test_convert_hwp_oversize_raises(tmp_path):
    big = tmp_path / 'big.hwp'
    big.write_bytes(b'\x00' * (HWP_LARGE_LIMIT + 1))
    from app.upstage.errors import UpstageError
    with pytest.raises(UpstageError):
        await convert_hwp(big)

@pytest.mark.asyncio
async def test_convert_hwp_small_uses_direct_path(tmp_path, monkeypatch):
    small = tmp_path / 's.hwp'
    small.write_bytes(b'\x00' * 1024)
    called = {'direct': 0, 'libre': 0}
    async def fake_direct(p):
        called['direct'] += 1
        out = p.with_suffix('.pdf'); out.write_bytes(b'%PDF')
        return out
    async def fake_libre(p):
        called['libre'] += 1
        out = p.with_suffix('.pdf'); out.write_bytes(b'%PDF')
        return out
    monkeypatch.setattr('app.upstage.hwp._convert_direct', fake_direct)
    monkeypatch.setattr('app.upstage.hwp._convert_via_libreoffice', fake_libre)
    await convert_hwp(small)
    assert called['direct'] == 1
    assert called['libre'] == 0

@pytest.mark.asyncio
async def test_convert_hwp_medium_uses_libreoffice(tmp_path, monkeypatch):
    med = tmp_path / 'm.hwp'
    med.write_bytes(b'\x00' * (HWP_SMALL_LIMIT + 1024))
    called = {'libre': 0}
    async def fake_libre(p):
        called['libre'] += 1
        out = p.with_suffix('.pdf'); out.write_bytes(b'%PDF')
        return out
    monkeypatch.setattr('app.upstage.hwp._convert_via_libreoffice', fake_libre)
    await convert_hwp(med)
    assert called['libre'] == 1
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: two-phase validate test — 변환 후 PDF 가 `%PDF` 헤더로 시작하지 않으면 raise
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-7 §3.4 — 5MB/10MB 휴리스틱 + two-phase validate (전: 헤더 `HWP Document File`, 후: `%PDF`) 명시적 검사

## Implementation pointer

- spec-1 §3.4: HWP 처리 전략 — pyhwp 가 깨지면 textract / libreoffice fallback
- `HWP_SMALL_LIMIT = 5 * 1024 * 1024`, `HWP_LARGE_LIMIT = 10 * 1024 * 1024`
- 흐름:
  1. file_path.stat().st_size 확인 → LARGE 초과 시 `UpstageError('hwp_oversize')` raise
  2. phase-1 validate: 파일 헤더 확인 (HWP signature `HWP Document File` 또는 OLE compound document magic)
  3. SMALL 이하: `_convert_direct(path)` — pyhwp 또는 textract import 시도, 실패 시 libreoffice fallback
  4. SMALL ~ LARGE: `_convert_via_libreoffice(path)` (T1-11 의 `convert_doc` 호출)
  5. phase-2 validate: 변환된 PDF 가 `%PDF` 헤더로 시작하는지 확인 후 반환
- pyhwp/textract import 는 lazy (optional dependency), ImportError 시 libreoffice fallback

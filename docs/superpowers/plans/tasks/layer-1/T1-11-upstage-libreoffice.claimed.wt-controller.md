---
name: T1-11-upstage-libreoffice
layer: 1
spec_refs: [spec-7 §3.4]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-11 — LibreOffice DOC/DOCX → PDF subprocess

**Goal:** `upstage/libreoffice.py` 의 `convert_doc(file_path: Path) -> Path` — asyncio.create_subprocess_exec 으로 libreoffice 호출, timeout=60s, SIGTERM 5s grace, warmup helper (lifespan startup 용).

## Files

- Create: `backend/src/app/upstage/libreoffice.py`, `backend/tests/upstage/test_libreoffice.py`

## Acceptance test

```python
# tests/upstage/test_libreoffice.py
import asyncio, pytest
from pathlib import Path
from app.upstage.libreoffice import convert_doc, warmup_libreoffice, LIBREOFFICE_TIMEOUT

def test_timeout_constant():
    assert LIBREOFFICE_TIMEOUT == 60.0

@pytest.mark.asyncio
async def test_convert_doc_signature():
    import inspect
    sig = inspect.signature(convert_doc)
    assert sig.parameters['file_path'].annotation is Path
    assert sig.return_annotation is Path

@pytest.mark.asyncio
async def test_convert_doc_calls_libreoffice(tmp_path, monkeypatch):
    src = tmp_path / 'sample.docx'
    src.write_bytes(b'PK stub')
    captured = {}
    async def fake_exec(*args, **kw):
        captured['args'] = args
        class P:
            returncode = 0
            async def wait(self): return 0
            async def communicate(self): return (b'', b'')
            def terminate(self): pass
            def kill(self): pass
        # libreoffice 가 PDF 를 만들어줬다고 가정
        out = src.with_suffix('.pdf'); out.write_bytes(b'%PDF stub')
        return P()
    monkeypatch.setattr(asyncio, 'create_subprocess_exec', fake_exec)
    result = await convert_doc(src)
    assert result.suffix == '.pdf'
    assert 'libreoffice' in str(captured['args'][0]) or 'soffice' in str(captured['args'][0])

@pytest.mark.asyncio
async def test_convert_doc_timeout_sigterm(tmp_path, monkeypatch):
    src = tmp_path / 'sample.docx'
    src.write_bytes(b'PK stub')
    async def fake_exec(*args, **kw):
        class P:
            returncode = None
            terminated = False
            killed = False
            async def wait(self):
                if self.killed:
                    return -9
                await asyncio.sleep(10)
                return 0
            def terminate(self): self.terminated = True
            def kill(self): self.killed = True
        return P()
    monkeypatch.setattr(asyncio, 'create_subprocess_exec', fake_exec)
    monkeypatch.setattr('app.upstage.libreoffice.LIBREOFFICE_TIMEOUT', 0.1)
    monkeypatch.setattr('app.upstage.libreoffice.SIGTERM_GRACE', 0.1)
    with pytest.raises(TimeoutError):
        await convert_doc(src)
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: warmup_libreoffice 단위 test (한 번 호출 시 LibreOffice profile 디렉토리 생성 검증)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-7 §3.4 — subprocess exec + 60s timeout + 5s SIGTERM grace + warmup helper 4 요소 존재

## Implementation pointer

- spec-7 §3.4: `asyncio.create_subprocess_exec(Settings.LIBREOFFICE_PATH, '--headless', '--convert-to', 'pdf', '--outdir', tmpdir, src)`
- `LIBREOFFICE_TIMEOUT: float = 60.0`, `SIGTERM_GRACE: float = 5.0`
- timeout 흐름: `asyncio.wait_for(proc.wait(), timeout=LIBREOFFICE_TIMEOUT)` → except TimeoutError → `proc.terminate()` → `asyncio.wait_for(proc.wait(), SIGTERM_GRACE)` → 여전히 살아있으면 `proc.kill()` → raise TimeoutError
- `warmup_libreoffice()`: lifespan startup 에서 1회 호출하여 LibreOffice 의 user profile 디렉토리를 미리 생성 (첫 호출 비용 분산)
- 변환 결과 PDF 는 입력과 동일 디렉토리에 `<stem>.pdf` 로 저장 후 반환
- Settings.LIBREOFFICE_PATH 가 없으면 `which libreoffice` / `which soffice` fallback

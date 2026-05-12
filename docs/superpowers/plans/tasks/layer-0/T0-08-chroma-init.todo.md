---
name: T0-08-chroma-init
layer: 0
spec_refs: [spec-6 §3, spec-6 §4, spec-6 §7.0, spec-1 §7]
depends_on: [T0-07-alembic-init]
status: todo
---

# T0-08 — Chroma 3 collection init + lifespan fail-fast

**Goal:** `scripts/init-db.sh` 가 Chroma PersistentClient (`data/chroma/`) 의 3 collection (`standards` / `precedents` / `stats`) 을 생성. backend lifespan startup 이 부재 시 fail-fast (process exit 1 or healthcheck 502).

## Files

- Create: `backend/src/app/chroma_init.py` (생성 helper + lifespan check)
- Modify: `scripts/init-db.sh`, `backend/src/app/main.py` (lifespan 에 chroma check 부착 — T0-09 와 합칠 수도)

## Acceptance test

```bash
rm -rf data/chroma
bash scripts/init-db.sh
cd backend && uv run python -c "
import chromadb
c = chromadb.PersistentClient(path='../data/chroma')
names = sorted(col.name for col in c.list_collections())
assert names == ['precedents', 'standards', 'stats'], names
print('ok')
"

# fail-fast 검증
rm -rf data/chroma
uv run python -c "
from app.chroma_init import verify_collections
try:
    verify_collections('../data/chroma')
    print('FAIL: should have raised')
    exit(1)
except RuntimeError as e:
    print('ok: fail-fast', e)
"
```

## DoD

- [ ] G-1: 위 명령 통과
- [ ] G-2: `tests/test_chroma_init.py` (정상 / 부재 / 부분 부재 3 시나리오) 통과
- [ ] G-3: ruff/mypy clean
- [ ] G-4: spec-6 §3 collection 이름 3개 정확 (`standards`/`precedents`/`stats`), spec-6 §7.0 영속 디스크 mount 경로 = `data/chroma/` (Railway 의 `/data/chroma/` mount 와 spec-1 §7 정합)

## Implementation pointer

- spec-6 §7.0: backend 미가동 환경 전제 + 로컬 산출 → 서버 영속 디스크 복사. 본 task 는 init scaffold 만, 실 데이터 적재는 T1-21
- spec-1 §7: Railway `/data` volume → `CHROMA_PATH` env (T0-04) = `/data/chroma` (production) 또는 `data/chroma` (local)
- `verify_collections(path)`: 3 collection 모두 존재해야 ok, 1개라도 부재 시 `RuntimeError('chroma collection missing: ...')`
- lifespan startup 에서 `verify_collections(settings.chroma_path)` 호출 후 실패 시 healthcheck 가 503 으로 응답 (`/healthz` 가 chroma 상태도 본다 — 단순화 위해 startup 실패 = process exit)

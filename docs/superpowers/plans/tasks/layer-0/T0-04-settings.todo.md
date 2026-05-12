---
name: T0-04-settings
layer: 0
spec_refs: [spec-1 §8, spec-7 §3.4, spec-9 §4, spec-14 D-3, spec-15 §3.6]
depends_on: [T0-02-backend-pyproject]
status: todo
---

# T0-04 — pydantic-settings Settings

**Goal:** `backend/src/app/config.py` 단일 `Settings(BaseSettings)` 클래스 — spec-1 §8 환경변수 표 전체.

## Files

- Create: `backend/src/app/config.py`
- Modify: `.env.example` (T0-01 의 placeholder 를 spec-1 §8 의 *모든* env 로 확장)

## Acceptance test

```bash
cd backend
uv run python -c "
from app.config import Settings
s = Settings()
assert s.upstage_api_key  # .env 에서 로드
assert s.admin_token
assert s.lawsearch_api_key
assert s.libreoffice_path
assert s.upstage_parse_cap == 1
assert s.upstage_extract_cap == 2
assert s.upstage_classify_cap == 2
assert s.upstage_chat_cap == 5
assert s.upstage_embed_cap == 1
assert s.rrf_k == 60
assert s.compare_seed is not None
print('ok')
"
uv run pytest tests/test_settings.py -v
```

## DoD

- [ ] G-1: 위 acceptance test 통과
- [ ] G-2: `tests/test_settings.py` 단위 (env 부재 시 ValidationError / 정상 로드 / 타입 검증) 통과
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-1 §8 표의 *모든* env 가 Settings 의 field 로 존재 + `.env.example` 1:1 (자동 비교: `grep -c '^[A-Z_]*=' .env.example` == Settings field count)

## Implementation pointer

- spec-1 §8 env 표 — 필수 vs 옵션 분리
- 필수: `UPSTAGE_API_KEY`, `ADMIN_TOKEN`, `LAWSEARCH_API_KEY` (작업 시점 prebake 용), `LIBREOFFICE_PATH`, `DATABASE_URL` (기본 `sqlite:///data/contract.db`), `CHROMA_PATH` (기본 `data/chroma`), `CORS_ALLOWED_ORIGINS` (CSV list)
- Upstage cap 5: `UPSTAGE_PARSE_CAP=1`, `_EXTRACT_CAP=2`, `_CLASSIFY_CAP=2`, `_CHAT_CAP=5`, `_EMBED_CAP=1`
- libreoffice: `LIBREOFFICE_WARMUP=true`, `HWP_SIZE_THRESHOLD_MB=5`, `HWPX_SIZE_THRESHOLD_MB=10`
- RAG: `RRF_K=60`, `RRF_MIN_SCORE=0.01`, `COMPARE_SEED=42`, `SOLAR_SEED_SUPPORTED=true`
- API: `API_BASE_PREFIX=/api/v1`, `LOG_LEVEL=INFO`, `MAX_UPLOAD_MB=30`, `MAX_PAGES=100`
- Pydantic v2 + `pydantic-settings` `BaseSettings` (`model_config = SettingsConfigDict(env_file='.env', extra='ignore')`)
- `@lru_cache` decorator `get_settings()` 으로 lifespan 부착

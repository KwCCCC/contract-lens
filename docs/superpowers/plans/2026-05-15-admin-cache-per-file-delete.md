# Admin 캐시 패널 파일별 삭제 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 관리자 `/admin` 페이지의 응답 캐시 매핑을 sha256(파일) 단위로 삭제할 수 있게 한다. 기존 "전체 초기화" 버튼은 유지하면서, 최근 100건 목록 + 행별 삭제 버튼을 같은 패널에 추가한다.

**Architecture:** `cache_entries` 테이블에 두 개의 신규 admin 엔드포인트(`GET /api/v1/admin/cache/entries`, `DELETE /api/v1/admin/cache/entries/{sha256}`)를 추가하고, 프론트엔드 `CacheClearPanel` 한 컴포넌트를 확장하여 테이블 + 행별 삭제 버튼을 렌더링한다. 데이터 모델·라우터·관리자 인증 로직은 변경 없음.

**Tech Stack:** FastAPI + SQLModel(SQLite), pytest + pytest-asyncio + httpx ASGITransport, React + Vite + Vitest + Testing Library, Tailwind utility classes.

**Spec:** `docs/superpowers/specs/2026-05-15-admin-cache-per-file-delete-design.md`

---

## File Map

**Backend (수정)**
- `backend/src/app/cache/repository.py` — `list_recent`, `delete_by_sha` 함수 추가
- `backend/src/app/api/endpoints/admin.py` — `CacheEntryItem`, `CacheEntriesResponse`, `CacheEntryDeleteResponse` + 두 엔드포인트 추가

**Backend (신규)**
- `backend/tests/api/test_admin_cache_entries.py` — 두 엔드포인트의 TDD 테스트

**Frontend (수정)**
- `frontend/src/features/admin/CacheClearPanel.tsx` — list/delete 상태 + 테이블 + 행별 삭제 버튼
- `frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx` — 신규 동작 테스트 추가

기존 `backend/tests/api/test_admin_cache_clear.py` 와 기존 frontend 테스트는 그대로 유지(회귀 방지).

---

## Task 1: repository 함수 추가 (`list_recent`, `delete_by_sha`)

**Files:**
- Modify: `backend/src/app/cache/repository.py`
- Create: `backend/tests/cache/test_repository_list_and_delete.py`

- [ ] **Step 1: 테스트 파일 생성 (failing)**

`backend/tests/cache/test_repository_list_and_delete.py`:

```python
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.cache.repository import (
    delete_by_sha,
    insert_cache_entry,
    list_recent,
)
from app.models import CacheEntry, Report


def _make_session(tmp_path: Path) -> Session:
    engine = create_engine(
        f"sqlite:///{tmp_path}/t.db", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(engine)
    return Session(engine)


def _seed(session: Session, n: int) -> list[str]:
    shas: list[str] = []
    base = datetime(2026, 5, 15, tzinfo=UTC)
    for i in range(n):
        report = Report(clean_report="{}")
        session.add(report)
        session.commit()
        session.refresh(report)
        sha = f"{i:064x}"
        entry = CacheEntry(
            sha256=sha,
            report_id=report.id,
            hit_count=i,
            created_at=base + timedelta(minutes=i),
        )
        session.add(entry)
        shas.append(sha)
    session.commit()
    return shas


def test_list_recent_empty(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        items, total = list_recent(session, limit=100)
    assert items == []
    assert total == 0


def test_list_recent_returns_created_at_desc(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        shas = _seed(session, 3)
        items, total = list_recent(session, limit=100)
    assert total == 3
    # 가장 늦게 만든 것이 첫번째
    assert [e.sha256 for e in items] == list(reversed(shas))


def test_list_recent_limit_caps_items_but_not_total(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        _seed(session, 101)
        items, total = list_recent(session, limit=100)
    assert len(items) == 100
    assert total == 101


def test_delete_by_sha_existing(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        shas = _seed(session, 3)
        deleted = delete_by_sha(session, sha=shas[0])
        session.commit()
        items, total = list_recent(session, limit=100)
    assert deleted is True
    assert total == 2
    assert all(e.sha256 != shas[0] for e in items)


def test_delete_by_sha_missing(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        _seed(session, 2)
        deleted = delete_by_sha(session, sha="ff" * 32)
        session.commit()
        _, total = list_recent(session, limit=100)
    assert deleted is False
    assert total == 2
```

- [ ] **Step 2: 테스트 실행 → fail 확인**

Run:
```
cd backend && uv run pytest tests/cache/test_repository_list_and_delete.py -v
```
Expected: 5개 모두 `ImportError: cannot import name 'list_recent'` 또는 `delete_by_sha` 로 fail

- [ ] **Step 3: repository에 두 함수 추가**

`backend/src/app/cache/repository.py` 전체:

```python
from __future__ import annotations

from sqlalchemy import delete, func
from sqlmodel import Session, select

from app.models import CacheEntry, Report


def lookup_cache(session: Session, *, sha: str) -> Report | None:
    entry = session.exec(
        select(CacheEntry).where(CacheEntry.sha256 == sha)
    ).first()
    if entry is None:
        return None
    return session.get(Report, entry.report_id)


def insert_cache_entry(session: Session, *, sha: str, report_id: str) -> None:
    session.add(CacheEntry(sha256=sha, report_id=report_id, hit_count=0))


def increment_hit_count(session: Session, *, sha: str) -> None:
    entry = session.get(CacheEntry, sha)
    if entry is None:
        return
    entry.hit_count += 1
    session.add(entry)


def clear_all(session: Session) -> int:
    result = session.exec(delete(CacheEntry))
    return int(result.rowcount or 0)


def list_recent(
    session: Session, *, limit: int = 100
) -> tuple[list[CacheEntry], int]:
    items = session.exec(
        select(CacheEntry)
        .order_by(CacheEntry.created_at.desc())  # type: ignore[union-attr]
        .limit(limit)
    ).all()
    total = int(session.exec(select(func.count()).select_from(CacheEntry)).one())
    return list(items), total


def delete_by_sha(session: Session, *, sha: str) -> bool:
    entry = session.get(CacheEntry, sha)
    if entry is None:
        return False
    session.delete(entry)
    return True
```

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd backend && uv run pytest tests/cache/test_repository_list_and_delete.py -v
```
Expected: 5 PASS

- [ ] **Step 5: lint/typecheck**

Run:
```
cd backend && uv run ruff check src/app/cache/repository.py tests/cache/test_repository_list_and_delete.py
cd backend && uv run mypy src/app/cache/repository.py
```
Expected: no issues

- [ ] **Step 6: 커밋**

```
git add backend/src/app/cache/repository.py backend/tests/cache/test_repository_list_and_delete.py
git commit -m "feat(cache): add list_recent + delete_by_sha repository helpers"
```

---

## Task 2: `GET /api/v1/admin/cache/entries` 엔드포인트

**Files:**
- Modify: `backend/src/app/api/endpoints/admin.py`
- Create: `backend/tests/api/test_admin_cache_entries.py`

- [ ] **Step 1: 테스트 파일 생성 (failing)**

`backend/tests/api/test_admin_cache_entries.py`:

```python
from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.config import get_settings
from app.db import get_session
from app.models import CacheEntry, Report

SessionOverride = Callable[[], Iterator[Session]]


def _make_session_factory(
    tmp_path: Path,
) -> tuple[SessionOverride, Callable[[], Session]]:
    engine = create_engine(
        f"sqlite:///{tmp_path}/t.db", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(engine)

    def _override() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    def _factory() -> Session:
        return Session(engine)

    return _override, _factory


def _build_app(
    tmp_path: Path, *, seed: int = 0
) -> tuple[FastAPI, Callable[[], Session]]:
    from app.api.endpoints.admin import router as admin_router
    from app.api.exceptions import register_exception_handlers

    override, factory = _make_session_factory(tmp_path)
    with factory() as session:
        base = datetime(2026, 5, 15, tzinfo=UTC)
        for i in range(seed):
            report = Report(clean_report="{}")
            session.add(report)
            session.commit()
            session.refresh(report)
            session.add(
                CacheEntry(
                    sha256=f"{i:064x}",
                    report_id=report.id,
                    hit_count=i,
                    created_at=base + timedelta(minutes=i),
                )
            )
        session.commit()

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(admin_router, prefix="/api/v1")
    app.dependency_overrides[get_session] = override
    return app, factory


@pytest.mark.asyncio
async def test_entries_unauthorized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/cache/entries")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_entries_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=0)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/api/v1/admin/cache/entries", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    body = r.json()
    assert body == {"items": [], "total": 0}


@pytest.mark.asyncio
async def test_entries_returns_recent_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=3)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/api/v1/admin/cache/entries", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    assert [it["sha256"] for it in body["items"]] == [
        f"{2:064x}",
        f"{1:064x}",
        f"{0:064x}",
    ]
    first = body["items"][0]
    assert set(first.keys()) == {"sha256", "report_id", "hit_count", "created_at"}
    assert first["hit_count"] == 2


@pytest.mark.asyncio
async def test_entries_caps_at_100(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=101)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/api/v1/admin/cache/entries", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 100
    assert body["total"] == 101
```

- [ ] **Step 2: 테스트 실행 → fail 확인**

Run:
```
cd backend && uv run pytest tests/api/test_admin_cache_entries.py -v
```
Expected: 4 tests fail (404 또는 라우트 미존재)

- [ ] **Step 3: admin.py 에 응답 모델 + 엔드포인트 추가**

`backend/src/app/api/endpoints/admin.py` 의 import에 다음 추가:

```python
from app.cache import repository as cache_repo
```
(이미 있음 — 그대로)

파일 맨 아래 (기존 `CacheClearResponse` 아래) 추가:

```python
class CacheEntryItem(BaseModel):
    sha256: str = Field(..., description="64자 sha256 hex digest")
    report_id: str = Field(..., description="매핑된 reports.id")
    hit_count: int = Field(..., description="누적 캐시 히트 수")
    created_at: datetime = Field(..., description="cache_entries.created_at (UTC)")


class CacheEntriesResponse(BaseModel):
    items: list[CacheEntryItem] = Field(
        ..., description="최근 created_at DESC 정렬, 최대 100건"
    )
    total: int = Field(..., description="cache_entries 전체 행 수")


_CACHE_ENTRIES_LIMIT = 100


@router.get(
    "/cache/entries",
    response_model=CacheEntriesResponse,
    operation_id="admin_list_cache_entries",
)
def list_cache_entries(session: SessionDep) -> CacheEntriesResponse:
    items, total = cache_repo.list_recent(session, limit=_CACHE_ENTRIES_LIMIT)
    return CacheEntriesResponse(
        items=[
            CacheEntryItem(
                sha256=e.sha256,
                report_id=e.report_id,
                hit_count=e.hit_count,
                created_at=e.created_at,
            )
            for e in items
        ],
        total=total,
    )
```

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd backend && uv run pytest tests/api/test_admin_cache_entries.py -v
```
Expected: 4 PASS

- [ ] **Step 5: 회귀 확인**

Run:
```
cd backend && uv run pytest tests/api/test_admin_cache_clear.py -v
```
Expected: 3 PASS (기존 동작 그대로)

- [ ] **Step 6: lint/typecheck**

Run:
```
cd backend && uv run ruff check src/app/api/endpoints/admin.py tests/api/test_admin_cache_entries.py
cd backend && uv run mypy src/app/api/endpoints/admin.py
```
Expected: no issues

- [ ] **Step 7: 커밋**

```
git add backend/src/app/api/endpoints/admin.py backend/tests/api/test_admin_cache_entries.py
git commit -m "feat(admin): add GET /admin/cache/entries listing endpoint"
```

---

## Task 3: `DELETE /api/v1/admin/cache/entries/{sha256}` 엔드포인트

**Files:**
- Modify: `backend/src/app/api/endpoints/admin.py`
- Modify: `backend/tests/api/test_admin_cache_entries.py`

- [ ] **Step 1: 테스트 추가 (failing)**

`backend/tests/api/test_admin_cache_entries.py` 맨 아래에 추가:

```python
@pytest.mark.asyncio
async def test_delete_entry_unauthorized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.delete(f"/api/v1/admin/cache/entries/{0:064x}")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_delete_entry_existing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, factory = _build_app(tmp_path, seed=3)
    target = f"{1:064x}"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.delete(
            f"/api/v1/admin/cache/entries/{target}",
            headers={"x-admin-token": "s"},
        )
    assert r.status_code == 200
    assert r.json() == {"deleted": True}
    with factory() as session:
        remaining = [
            it.sha256
            for it in session.exec(__import__("sqlmodel").select(CacheEntry)).all()
        ]
    assert target not in remaining
    assert len(remaining) == 2


@pytest.mark.asyncio
async def test_delete_entry_missing_returns_false(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, factory = _build_app(tmp_path, seed=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.delete(
            f"/api/v1/admin/cache/entries/{'ff' * 32}",
            headers={"x-admin-token": "s"},
        )
    assert r.status_code == 200
    assert r.json() == {"deleted": False}
    with factory() as session:
        rows = session.exec(__import__("sqlmodel").select(CacheEntry)).all()
    assert len(rows) == 2
```

- [ ] **Step 2: 테스트 실행 → fail 확인**

Run:
```
cd backend && uv run pytest tests/api/test_admin_cache_entries.py -v -k delete_entry
```
Expected: 3 tests fail (404 또는 method not allowed)

- [ ] **Step 3: admin.py에 DELETE 엔드포인트 추가**

`backend/src/app/api/endpoints/admin.py` 의 `list_cache_entries` 아래에 추가:

```python
class CacheEntryDeleteResponse(BaseModel):
    deleted: bool = Field(
        ..., description="존재해서 삭제했으면 true, 없었으면 false (idempotent)"
    )


@router.delete(
    "/cache/entries/{sha256}",
    response_model=CacheEntryDeleteResponse,
    operation_id="admin_delete_cache_entry",
)
def delete_cache_entry(sha256: str, session: SessionDep) -> CacheEntryDeleteResponse:
    deleted = cache_repo.delete_by_sha(session, sha=sha256)
    session.commit()
    return CacheEntryDeleteResponse(deleted=deleted)
```

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd backend && uv run pytest tests/api/test_admin_cache_entries.py -v
```
Expected: 7 PASS (Task 2 4건 + Task 3 3건)

- [ ] **Step 5: 회귀 + lint/type**

Run:
```
cd backend && uv run pytest tests/api -v
cd backend && uv run ruff check src/app/api/endpoints/admin.py
cd backend && uv run mypy src/app/api/endpoints/admin.py
```
Expected: 모두 통과

- [ ] **Step 6: 커밋**

```
git add backend/src/app/api/endpoints/admin.py backend/tests/api/test_admin_cache_entries.py
git commit -m "feat(admin): add DELETE /admin/cache/entries/{sha256} endpoint"
```

---

## Task 4: 프론트엔드 — 목록 fetch + 행 렌더 + 빈 상태

**Files:**
- Modify: `frontend/src/features/admin/CacheClearPanel.tsx`
- Modify: `frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx`

- [ ] **Step 1: 테스트 추가 (failing)**

`frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx` 의 `describe` 안 마지막에 추가:

```typescript
test("마운트 시 GET /admin/cache/entries 호출 + 행 렌더", async () => {
  fetchSpy.mockResolvedValueOnce({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => ({
      items: [
        {
          sha256: "a3f9b1c4d2e8" + "0".repeat(52),
          report_id: "rpt-1",
          hit_count: 3,
          created_at: "2026-05-15T05:32:00Z",
        },
        {
          sha256: "7e21fa09b8c4" + "0".repeat(52),
          report_id: "rpt-2",
          hit_count: 12,
          created_at: "2026-05-14T02:08:00Z",
        },
      ],
      total: 2,
    }),
  });

  render(<CacheClearPanel />);

  await waitFor(() => {
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });
  const call = fetchSpy.mock.calls[0] as [unknown, RequestInit];
  expect(String(call[0])).toMatch(/\/admin\/cache\/entries$/);

  await waitFor(() => {
    expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(2);
  });

  const rows = screen.getAllByTestId("cache-entry-row");
  expect(rows[0].textContent).toMatch(/a3f9b1c4d2e8/);
  expect(rows[0].textContent).toMatch(/3/);
  const link = rows[0].querySelector("a[data-testid='cache-entry-report-link']");
  expect(link).not.toBeNull();
  expect(link?.getAttribute("href")).toBe("/report/rpt-1");
  expect(link?.getAttribute("target")).toBe("_blank");
});

test("목록 비어있으면 안내 문구 표시", async () => {
  fetchSpy.mockResolvedValueOnce({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => ({ items: [], total: 0 }),
  });
  render(<CacheClearPanel />);
  await waitFor(() => {
    expect(screen.getByTestId("cache-entries-empty")).toBeInTheDocument();
  });
});

test("total > items.length 일 때 추가 안내 표시", async () => {
  fetchSpy.mockResolvedValueOnce({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => ({
      items: [
        {
          sha256: "a".repeat(64),
          report_id: "r",
          hit_count: 0,
          created_at: "2026-05-15T05:00:00Z",
        },
      ],
      total: 247,
    }),
  });
  render(<CacheClearPanel />);
  await waitFor(() => {
    expect(screen.getByTestId("cache-entries-overflow").textContent).toMatch(
      /247/,
    );
  });
});
```

기존 `"버튼 렌더 + 설명 문구 노출"` 테스트도 마운트 시 fetch 가 호출되도록 바뀐다. 그 테스트를 다음으로 교체:

```typescript
test("버튼 렌더 + 설명 문구 노출", async () => {
  fetchSpy.mockResolvedValueOnce({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => ({ items: [], total: 0 }),
  });
  render(<CacheClearPanel />);
  expect(screen.getByTestId("cache-clear-button")).toBeInTheDocument();
  expect(screen.getByTestId("cache-clear-panel").textContent).toMatch(
    /응답 캐시/,
  );
  await waitFor(() => {
    expect(fetchSpy).toHaveBeenCalled();
  });
});
```

그리고 기존 `"confirm 거절 → fetch 호출 안 함"` 테스트도 마운트 시점 fetch 가 1번 일어남을 반영하도록 교체:

```typescript
test("confirm 거절 → POST 호출 안 함 (전체 초기화)", async () => {
  fetchSpy.mockResolvedValueOnce({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => ({ items: [], total: 0 }),
  });
  confirmSpy.mockReturnValue(false);
  render(<CacheClearPanel />);
  await waitFor(() => {
    expect(fetchSpy).toHaveBeenCalledTimes(1); // GET entries
  });
  fireEvent.click(screen.getByTestId("cache-clear-button"));
  expect(fetchSpy).toHaveBeenCalledTimes(1); // 추가 호출 없음
});
```

그리고 기존 `"confirm 수락 → POST /admin/cache/clear + 성공 메시지"` 테스트는 첫 번째 fetch 가 GET entries 라는 점을 반영해 다음으로 교체:

```typescript
test("confirm 수락 → POST /admin/cache/clear + 성공 메시지", async () => {
  confirmSpy.mockReturnValue(true);
  fetchSpy
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ items: [], total: 0 }),
    })
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ deleted: 7 }),
    })
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ items: [], total: 0 }),
    });

  render(<CacheClearPanel />);
  await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(1));

  fireEvent.click(screen.getByTestId("cache-clear-button"));
  await waitFor(() => {
    expect(
      fetchSpy.mock.calls.some(
        (c) =>
          String(c[0]).match(/\/admin\/cache\/clear$/) &&
          (c[1] as RequestInit).method === "POST",
      ),
    ).toBe(true);
  });

  await waitFor(() => {
    expect(screen.getByTestId("cache-clear-result").textContent).toMatch(/7/);
  });
});
```

기존 `"실패 → 에러 메시지"` 도 첫 fetch(GET entries) 가 빈 응답이라는 점을 반영해 교체:

```typescript
test("실패 → 에러 메시지", async () => {
  confirmSpy.mockReturnValue(true);
  fetchSpy
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ items: [], total: 0 }),
    })
    .mockResolvedValueOnce({
      ok: false,
      status: 500,
      statusText: "Internal Server Error",
      headers: new Headers(),
      json: async () => ({}),
    });

  render(<CacheClearPanel />);
  await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(1));

  fireEvent.click(screen.getByTestId("cache-clear-button"));

  await waitFor(() => {
    expect(screen.getByTestId("cache-clear-error")).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: 테스트 실행 → fail 확인**

Run:
```
cd frontend && pnpm test -- CacheClearPanel
```
Expected: 신규 3개(`마운트 시 GET`, `목록 비어있으면`, `total > items.length`)는 fail. 기존 4개 중 일부는 `fetchSpy not called` 또는 첫 호출이 GET 가 아니라는 이유로 fail.

- [ ] **Step 3: 컴포넌트 확장**

`frontend/src/features/admin/CacheClearPanel.tsx` 전체 교체:

```typescript
import { useEffect, useState } from "react";

import { adminFetch } from "./adminFetch";

type CacheEntry = {
  sha256: string;
  report_id: string;
  hit_count: number;
  created_at: string;
};

type EntriesResponse = {
  items: CacheEntry[];
  total: number;
};

type ClearState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "success"; deleted: number }
  | { kind: "error"; message: string };

type ListState =
  | { kind: "loading" }
  | { kind: "loaded"; items: CacheEntry[]; total: number }
  | { kind: "error"; message: string };

const CONFIRM_CLEAR_ALL =
  "응답 캐시 매핑을 모두 삭제합니다. 기존 보고서 URL은 유지되지만, 다음 분석은 캐시 미스로 진행됩니다. 진행할까요?";

function formatCreatedAt(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function CacheClearPanel() {
  const [clearState, setClearState] = useState<ClearState>({ kind: "idle" });
  const [listState, setListState] = useState<ListState>({ kind: "loading" });

  async function loadEntries() {
    setListState({ kind: "loading" });
    try {
      const res = await adminFetch<EntriesResponse>(
        "/api/v1/admin/cache/entries",
      );
      setListState({ kind: "loaded", items: res.items, total: res.total });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "캐시 목록을 불러오지 못했습니다.";
      setListState({ kind: "error", message });
    }
  }

  useEffect(() => {
    void loadEntries();
  }, []);

  async function handleClearAll() {
    if (!window.confirm(CONFIRM_CLEAR_ALL)) return;
    setClearState({ kind: "loading" });
    try {
      const res = await adminFetch<{ deleted: number }>(
        "/api/v1/admin/cache/clear",
        { method: "POST" },
      );
      setClearState({ kind: "success", deleted: res.deleted });
      await loadEntries();
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "캐시 초기화에 실패했습니다.";
      setClearState({ kind: "error", message });
    }
  }

  return (
    <section
      data-testid="cache-clear-panel"
      className="bg-white border border-slate-200 rounded-lg p-5"
    >
      <h3 className="text-sm font-semibold text-slate-700 uppercase tracking-wider mb-3">
        유지보수
      </h3>
      <p className="text-sm text-slate-600 mb-4">
        DB에 저장된 응답 캐시 매핑(sha256 -&gt; 보고서)을 항목별로, 또는 전체
        한꺼번에 삭제할 수 있습니다. 삭제 후 같은 파일을 다시 분석하면 캐시
        미스로 새로 처리됩니다.
      </p>
      <div className="flex items-center gap-3 mb-5">
        <button
          type="button"
          data-testid="cache-clear-button"
          onClick={handleClearAll}
          disabled={clearState.kind === "loading"}
          className="text-sm font-medium px-3 py-2 rounded-md border border-red-300 text-red-700 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {clearState.kind === "loading"
            ? "초기화 중..."
            : "응답 캐시 전체 초기화"}
        </button>
        {clearState.kind === "success" && (
          <span
            data-testid="cache-clear-result"
            className="text-sm text-emerald-700"
          >
            {clearState.deleted}건 삭제됨
          </span>
        )}
        {clearState.kind === "error" && (
          <span
            data-testid="cache-clear-error"
            className="text-sm text-red-700"
          >
            실패: {clearState.message}
          </span>
        )}
      </div>

      <div className="border-t border-slate-100 pt-4">
        <div className="flex items-baseline justify-between mb-2">
          <div className="text-sm font-semibold text-slate-700">
            캐시 엔트리
          </div>
          {listState.kind === "loaded" && (
            <div className="text-xs text-slate-500">
              최근 {listState.items.length}건 / 전체 {listState.total}건
            </div>
          )}
        </div>

        {listState.kind === "loading" && (
          <p className="text-sm text-slate-500">불러오는 중...</p>
        )}
        {listState.kind === "error" && (
          <p
            data-testid="cache-entries-error"
            className="text-sm text-red-700"
          >
            목록 로드 실패: {listState.message}
          </p>
        )}
        {listState.kind === "loaded" && listState.items.length === 0 && (
          <p
            data-testid="cache-entries-empty"
            className="text-sm text-slate-500"
          >
            캐시 항목이 없습니다.
          </p>
        )}
        {listState.kind === "loaded" && listState.items.length > 0 && (
          <>
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-2 pr-3 font-medium">sha256</th>
                  <th className="py-2 pr-3 font-medium">생성일</th>
                  <th className="py-2 pr-3 font-medium text-right">hits</th>
                  <th className="py-2 pr-3 font-medium">보고서</th>
                  <th className="py-2 pl-3 font-medium text-right">&nbsp;</th>
                </tr>
              </thead>
              <tbody className="text-slate-700">
                {listState.items.map((e) => (
                  <tr
                    key={e.sha256}
                    data-testid="cache-entry-row"
                    className="border-b border-slate-100"
                  >
                    <td className="py-2 pr-3 font-mono text-slate-600">
                      {e.sha256.slice(0, 12)}
                      <span className="text-slate-400">…</span>
                    </td>
                    <td className="py-2 pr-3">
                      {formatCreatedAt(e.created_at)}
                    </td>
                    <td className="py-2 pr-3 text-right">{e.hit_count}</td>
                    <td className="py-2 pr-3">
                      <a
                        data-testid="cache-entry-report-link"
                        href={`/report/${e.report_id}`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-blue-600 hover:underline"
                      >
                        열기 ↗
                      </a>
                    </td>
                    <td className="py-2 pl-3 text-right">
                      {/* 행별 삭제 버튼은 다음 task 에서 추가 */}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {listState.total > listState.items.length && (
              <p
                data-testid="cache-entries-overflow"
                className="text-xs text-slate-500 mt-3"
              >
                전체 {listState.total}건 중 최근 {listState.items.length}건을
                표시합니다. 더 많이 정리하려면 위의 "전체 초기화"를
                사용하세요.
              </p>
            )}
          </>
        )}
      </div>
    </section>
  );
}
```

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd frontend && pnpm test -- CacheClearPanel
```
Expected: 모든 테스트 PASS

- [ ] **Step 5: lint/typecheck**

Run:
```
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```
Expected: no issues

- [ ] **Step 6: 커밋**

```
git add frontend/src/features/admin/CacheClearPanel.tsx frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx
git commit -m "feat(admin): list cache entries with empty/overflow states"
```

---

## Task 5: 프론트엔드 — 행별 삭제 버튼

**Files:**
- Modify: `frontend/src/features/admin/CacheClearPanel.tsx`
- Modify: `frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx`

- [ ] **Step 1: 테스트 추가 (failing)**

`__tests__/CacheClearPanel.test.tsx` 의 `describe` 안 마지막에 추가:

```typescript
test("행 삭제 버튼: confirm → DELETE 호출 → 행 사라짐", async () => {
  confirmSpy.mockReturnValue(true);
  fetchSpy
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({
        items: [
          {
            sha256: "a".repeat(64),
            report_id: "r1",
            hit_count: 1,
            created_at: "2026-05-15T05:00:00Z",
          },
          {
            sha256: "b".repeat(64),
            report_id: "r2",
            hit_count: 2,
            created_at: "2026-05-14T05:00:00Z",
          },
        ],
        total: 2,
      }),
    })
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ deleted: true }),
    });

  render(<CacheClearPanel />);
  await waitFor(() => {
    expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(2);
  });

  const deleteButtons = screen.getAllByTestId("cache-entry-delete");
  fireEvent.click(deleteButtons[0]);

  await waitFor(() => {
    const calls = fetchSpy.mock.calls;
    const deleteCall = calls.find(
      (c) =>
        String(c[0]).match(
          new RegExp(`/admin/cache/entries/${"a".repeat(64)}$`),
        ) && (c[1] as RequestInit).method === "DELETE",
    );
    expect(deleteCall).toBeDefined();
  });

  await waitFor(() => {
    expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(1);
  });
});

test("행 삭제 confirm 취소 → DELETE 호출 안 함", async () => {
  confirmSpy.mockReturnValue(false);
  fetchSpy.mockResolvedValueOnce({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "application/json" }),
    json: async () => ({
      items: [
        {
          sha256: "a".repeat(64),
          report_id: "r1",
          hit_count: 1,
          created_at: "2026-05-15T05:00:00Z",
        },
      ],
      total: 1,
    }),
  });
  render(<CacheClearPanel />);
  await waitFor(() => {
    expect(screen.getAllByTestId("cache-entry-row")).toHaveLength(1);
  });

  const deleteBtn = screen.getByTestId("cache-entry-delete");
  fireEvent.click(deleteBtn);
  expect(fetchSpy).toHaveBeenCalledTimes(1); // 마운트 시 GET 만
});
```

- [ ] **Step 2: 테스트 실행 → fail 확인**

Run:
```
cd frontend && pnpm test -- CacheClearPanel
```
Expected: 새 2개 test fail (`cache-entry-delete` data-testid 없음)

- [ ] **Step 3: 컴포넌트 수정 — 행 삭제 버튼 + 핸들러**

`frontend/src/features/admin/CacheClearPanel.tsx` 안:

(1) 상태 추가 — 컴포넌트 함수 안, `const [listState, setListState]` 아래:

```typescript
const [deletingShas, setDeletingShas] = useState<Set<string>>(new Set());
```

(2) 헤더 영역 상수 추가 — 파일 상수 영역(`CONFIRM_CLEAR_ALL` 아래)에:

```typescript
const CONFIRM_DELETE_ONE =
  "이 캐시 항목을 삭제할까요? 다음에 같은 파일을 분석하면 캐시 미스로 처리됩니다.";
```

(3) 핸들러 추가 — `handleClearAll` 아래:

```typescript
async function handleDeleteOne(sha256: string) {
  if (!window.confirm(CONFIRM_DELETE_ONE)) return;
  setDeletingShas((prev) => {
    const next = new Set(prev);
    next.add(sha256);
    return next;
  });
  try {
    await adminFetch<{ deleted: boolean }>(
      `/api/v1/admin/cache/entries/${sha256}`,
      { method: "DELETE" },
    );
    setListState((prev) => {
      if (prev.kind !== "loaded") return prev;
      return {
        kind: "loaded",
        items: prev.items.filter((e) => e.sha256 !== sha256),
        total: Math.max(0, prev.total - 1),
      };
    });
  } catch {
    /* 삭제 실패 시 행은 유지 — 사용자가 다시 시도 */
  } finally {
    setDeletingShas((prev) => {
      const next = new Set(prev);
      next.delete(sha256);
      return next;
    });
  }
}
```

(4) 빈 td(`행별 삭제 버튼은 다음 task 에서 추가`) 자리를 다음으로 교체:

```tsx
<td className="py-2 pl-3 text-right">
  <button
    type="button"
    data-testid="cache-entry-delete"
    onClick={() => void handleDeleteOne(e.sha256)}
    disabled={deletingShas.has(e.sha256)}
    className="text-xs font-medium px-2.5 py-1 rounded border border-red-300 text-red-700 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed"
  >
    {deletingShas.has(e.sha256) ? "삭제 중..." : "삭제"}
  </button>
</td>
```

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd frontend && pnpm test -- CacheClearPanel
```
Expected: 모든 테스트 PASS

- [ ] **Step 5: lint/typecheck**

Run:
```
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```
Expected: no issues

- [ ] **Step 6: 커밋**

```
git add frontend/src/features/admin/CacheClearPanel.tsx frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx
git commit -m "feat(admin): add per-row delete button for cache entries"
```

---

## Task 6: 수동 검증 + 최종 통합 테스트

**Files:** (변경 없음, 검증만)

- [ ] **Step 1: 전체 백엔드 테스트**

Run:
```
cd backend && uv run pytest -q
```
Expected: 전체 PASS

- [ ] **Step 2: 전체 프론트엔드 테스트**

Run:
```
cd frontend && pnpm test
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```
Expected: 전체 PASS

- [ ] **Step 3: 로컬 dev server 로 수동 확인**

터미널 A:
```
cd backend && uv run uvicorn app.main:app --reload
```
터미널 B:
```
cd frontend && pnpm dev
```

브라우저:
1. `/admin` 진입, 관리자 토큰 입력
2. 유지보수 섹션 — "캐시 엔트리" 테이블에 최근 항목들이 보이는지
3. 빈 DB 라면 "캐시 항목이 없습니다." 노출 확인
4. 한 분석을 돌려 캐시 엔트리 1건 만든 뒤 새로고침 → 테이블에 행 등장
5. 행의 "열기 ↗" → 새 탭에서 보고서 페이지 열림
6. 행의 "삭제" → confirm 다이얼로그 → 확인 → 행 사라짐 + 전체 카운트 -1
7. "전체 초기화" → confirm → 결과 메시지 + 목록 빈 상태로 갱신

- [ ] **Step 4: 검증 결과 보고**

수동 검증 결과를 사용자에게 보고하고 (golden path + 에지 케이스), 이상 없으면 plan 완료.

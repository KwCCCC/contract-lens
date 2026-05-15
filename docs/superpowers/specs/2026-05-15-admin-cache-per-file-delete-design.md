# Admin 캐시 패널 — 파일별 삭제 디자인

## 1. 목적

관리자 페이지 `/admin` 의 "유지보수" 섹션에 있는 응답 캐시 초기화 기능을 확장한다. 현재는 `cache_entries` 테이블 전체를 한 번에 삭제하는 단일 버튼만 있다. 운영 중에는 특정 파일(sha256) 매핑만 무효화하고 싶은 경우가 잦으므로, 행 단위 삭제를 추가한다.

## 2. 범위

- 백엔드: `cache_entries` 행 목록 조회 + 단건 삭제 엔드포인트 추가
- 프론트엔드: 기존 `CacheClearPanel`에 목록 테이블과 행별 삭제 버튼 추가
- 기존 "전체 초기화" 엔드포인트·버튼은 그대로 유지
- 데이터베이스 스키마 변경 없음 (`cache_entries` 컬럼 그대로 사용)

## 3. 데이터 모델

`app.models.cache_entry.CacheEntry` (기존):

```python
class CacheEntry(SQLModel, table=True):
    __tablename__ = "cache_entries"
    sha256: str = Field(primary_key=True)
    report_id: str = Field(foreign_key="reports.id")
    hit_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=utcnow, index=True)
```

원본 파일명은 저장되지 않는다. 식별자는 sha256(앞 12자)과 생성일시, hit_count, 그리고 보고서 링크로 충분하다.

## 4. 백엔드 API

prefix: `/api/v1/admin` (기존). 모든 엔드포인트에 `verify_admin_token` 의존성 적용.

### 4.1 목록 조회 (신규)

```
GET /api/v1/admin/cache/entries
```

응답:

```python
class CacheEntryItem(BaseModel):
    sha256: str           # 64자 전체 (UI에서 앞 12자만 표시)
    report_id: str
    hit_count: int
    created_at: datetime

class CacheEntriesResponse(BaseModel):
    items: list[CacheEntryItem]   # 최대 100건
    total: int                    # 전체 행 수
```

쿼리 동작:
- `ORDER BY created_at DESC LIMIT 100`
- 별도 `SELECT COUNT(*)` 로 total 계산
- 빈 테이블이면 `items=[], total=0`

### 4.2 단건 삭제 (신규)

```
DELETE /api/v1/admin/cache/entries/{sha256}
```

응답:

```python
class CacheEntryDeleteResponse(BaseModel):
    deleted: bool   # 행이 존재해서 실제로 삭제했으면 true, 없었으면 false
```

동작:
- 존재 여부와 무관하게 200 반환 (idempotent). 동시에 누가 지웠거나 이미 사라진 경우에도 UI 가 깨지지 않음
- 404 는 사용하지 않음
- 트랜잭션 커밋 후 응답

### 4.3 전체 삭제 (기존, 변경 없음)

```
POST /api/v1/admin/cache/clear  →  { deleted: int }
```

## 5. 리포지토리

`app.cache.repository` 에 두 함수 추가:

```python
def list_recent(session: Session, *, limit: int = 100) -> tuple[list[CacheEntry], int]:
    """최근 created_at 순 limit건과 전체 카운트를 반환."""
    ...

def delete_by_sha(session: Session, *, sha: str) -> bool:
    """sha256으로 단건 삭제. 존재해서 삭제했으면 True, 없었으면 False."""
    ...
```

기존 `clear_all`, `lookup_cache`, `insert_cache_entry`, `increment_hit_count` 는 변경 없음.

## 6. 프론트엔드

`frontend/src/features/admin/CacheClearPanel.tsx` 를 확장한다 (별도 컴포넌트 분리 없음 — 한 패널 안에 묶여 있는 편이 자연스럽고 파일도 작다).

### 6.1 레이아웃

```
[유지보수]
DB에 저장된 응답 캐시 매핑을 항목별로, 또는 전체 한꺼번에 삭제할 수 있습니다.
삭제 후 같은 파일을 다시 분석하면 캐시 미스로 새로 처리됩니다.

[ 응답 캐시 전체 초기화 ]

────────────────────────
캐시 엔트리          최근 100건 / 전체 N건

sha256        | 생성일           | hits | 보고서   |
a3f9b1c4d2e8… | 2026-05-15 14:32 |   3  | 열기 ↗  | [삭제]
7e21fa09b8c4… | 2026-05-15 11:08 |  12  | 열기 ↗  | [삭제]
...

(total > 100 일 때) 전체 N건 중 최근 100건을 표시합니다. 더 많이 정리하려면
"전체 초기화"를 사용하세요.
```

### 6.2 컬럼

- **sha256**: 앞 12자 + `…`, monospace
- **생성일**: `YYYY-MM-DD HH:mm` (로컬 타임존 변환)
- **hits**: `hit_count` 그대로
- **보고서**: `<a href="/report/{report_id}" target="_blank" rel="noreferrer">열기 ↗</a>`. 새 탭에서 일반 `ReportPage` 가 열림 (별도 인증 불필요)
- **삭제 버튼**: 행 우측. 빨간 테두리·텍스트, 기존 "전체 초기화" 버튼과 동일 톤

### 6.3 상태와 동작

state 분리:
- `clearAll` 상태 (기존): idle / loading / success / error
- `list` 상태 (신규): loading / loaded({items, total}) / error
- `deleting` (신규): `Set<sha256>` — 진행 중인 sha 표시 (해당 행의 버튼 disabled)

상호작용:
1. 마운트 시 `GET /api/v1/admin/cache/entries` 호출
2. 행 삭제 버튼 클릭
   - `window.confirm("이 캐시 항목을 삭제할까요? 다음에 같은 파일을 분석하면 캐시 미스로 처리됩니다.")`
   - 확인 시 `DELETE /api/v1/admin/cache/entries/{sha}`
   - 응답 후 로컬 `items` 에서 해당 행 제거 + `total -= 1` (응답의 `deleted` 값과 무관 — UI 일관성 우선)
   - 실패 시 행에 인라인 에러 표시
3. "전체 초기화" 성공 후 → 목록 재호출
4. 빈 상태: 테이블 자리에 "캐시 항목이 없습니다." 안내
5. 로딩: 테이블 자리에 "불러오는 중..." 안내

`adminFetch` 는 기존 그대로 사용 (관리자 토큰 헤더 자동 부착).

## 7. 테스트

### 7.1 백엔드 (`backend/tests/api/test_admin_cache_entries.py` 신규)

- 401: 토큰 없이 GET → 401
- 401: 토큰 없이 DELETE → 401
- 빈 테이블: `items=[]`, `total=0`
- 3건 시드: `items` 길이 3, `created_at DESC` 정렬, `total=3`
- 101건 시드: `items` 길이 100, `total=101`
- DELETE 존재하는 sha: `deleted: true`, 다른 행은 유지
- DELETE 없는 sha: `deleted: false`
- DELETE 후 GET: total/items 가 동기화

기존 `test_admin_cache_clear.py` 는 변경 없음.

### 7.2 프론트엔드 (`CacheClearPanel.test.tsx` 확장)

- 마운트 시 `GET /entries` 호출 + 행 렌더 (sha 앞 12자, 생성일, hits, 링크)
- 빈 응답 → "캐시 항목이 없습니다." 표시
- total > items.length → "전체 N건 중 최근 100건 표시" 안내
- 행 삭제 버튼 → confirm 다이얼로그 → DELETE 호출 → 행이 사라짐
- confirm 취소 시 DELETE 호출되지 않음
- "전체 초기화" 성공 후 목록 재호출 발생

`global.fetch` mock + `window.confirm` mock 으로 테스트.

## 8. 보안·운영 고려

- 두 신규 엔드포인트 모두 `verify_admin_token` 의존성 적용
- DELETE 는 idempotent — 동시성 안전
- 목록 LIMIT 100 은 응답 크기·렌더링 비용 상한선 (운영 중 caches 가 수천 건이 돼도 페이지가 멈추지 않음). 더 많이 정리하려면 "전체 초기화" 사용

## 9. 비범위

- 페이지네이션 (이전/다음 버튼)
- 검색·필터 (sha 일부 검색, 날짜 범위 등)
- 다중 선택 삭제 (체크박스)
- 보고서 미리보기 모달
- 캐시 엔트리에 원본 파일명 컬럼 추가

# 관리자 페이지 - 응답 캐시 초기화 버튼

## 1. 목적

관리자가 `cache_entries` 테이블 (sha256 -> report_id 매핑)을 한 번에 비울 수 있는 버튼을 관리자 페이지에 추가한다. 주 용도는 데모/검증 시 "동일 파일을 다시 라이브 분석으로 보여주기".

## 2. 범위

- 삭제 대상: `cache_entries` 행 **만**.
- 보존 대상: `reports`, `jobs`, `cost_events` 등 다른 모든 테이블.
- 부수효과: 기존 보고서 URL은 유효, 다음 동일 파일 업로드는 캐시 미스로 풀 파이프라인 재실행.

## 3. 백엔드

### 3.1 Repository

`backend/src/app/cache/repository.py`에 함수 추가:

```python
def clear_all(session: Session) -> int:
    """cache_entries 전체 삭제. 삭제된 행 수 반환."""
```

구현: `session.exec(delete(CacheEntry))` 후 `rowcount` 반환. SQLAlchemy 2.x 스타일 사용.

### 3.2 Endpoint

`backend/src/app/api/endpoints/admin.py`에 추가:

```
POST /admin/cache/clear
- 인증: 기존 verify_admin_token 의존성 그대로
- 요청 body: 없음
- 응답: { "deleted": int }
- operation_id: admin_clear_cache
```

응답 모델: `CacheClearResponse(deleted: int)`.

### 3.3 테스트

`backend/tests/api/` 내 admin 라우트 테스트 패턴 따라 `test_admin_cache_clear.py` 1개 추가:

- 케이스 1: cache_entries 3행 시드 -> POST -> 응답 `{"deleted": 3}`, DB 0행
- 케이스 2: 빈 상태 -> POST -> `{"deleted": 0}`
- 케이스 3: admin token 없이 호출 -> 401/403

## 4. 프론트엔드

### 4.1 UI 위치

`AdminPage.tsx` 의 `AdminDashboard` 컴포넌트 하단에 신규 `<section>` 추가 (제목: "유지보수").

### 4.2 컴포넌트

`frontend/src/features/admin/CacheClearPanel.tsx` 신규 파일:

- 카드 레이아웃 (기존 다른 섹션과 동일한 `bg-white border border-slate-200 rounded-lg p-5`)
- 짧은 설명 텍스트 + "응답 캐시 초기화" 버튼 (위험 톤: 빨강 outline)
- 클릭 시 `window.confirm` 다이얼로그:
  > "응답 캐시 매핑을 모두 삭제합니다. 기존 보고서 URL은 유지되지만, 다음 분석은 캐시 미스로 진행됩니다. 진행할까요?"
- 확인 시 `POST /admin/cache/clear` 호출 (`adminFetch` 사용)
- 결과 inline 메시지: 성공 시 "N건 삭제됨" (3초 후 사라짐), 실패 시 에러 메시지
- 호출 중 버튼 disabled + spinner

### 4.3 상태 관리

- 로컬 useState로 충분 (idle/loading/success/error). React Query mutation 도입은 과함.
- 성공 후 KPI 갱신 필요 없음 (cache_entries 는 health-snapshot 에 노출 안 됨).

### 4.4 테스트

`frontend/src/features/admin/__tests__/CacheClearPanel.test.tsx` 1개:

- 버튼 렌더 확인
- 클릭 -> confirm mock accept -> fetch 호출 확인 -> 성공 메시지 표시

## 5. 접근성 / 안전장치

- 확인 다이얼로그 1회 (`window.confirm`) 면 충분. 더 무거운 모달은 과함.
- 운영 사고 방지: admin token 게이트가 이미 존재. 추가 가드 불필요.

## 6. Out of scope

- `reports`, `jobs`, `cost_events` 삭제 기능
- 특정 sha 한 건만 무효화하는 selective invalidation
- 캐시 만료 정책 (TTL)
- 캐시 통계 (총 행 수, hit rate) 노출

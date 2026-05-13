import { test } from "@playwright/test";

test.skip("Opt-in modal: 저장 동의 → POST /api/v1/jobs/{id}/opt-in (staging T-S3)", async () => {
  // backend 가동 의존. D-83 staging T-S3 에서 활성화.
  // skeleton: SSE 의 opt_in_pending 이벤트 → OptInModal 표시 → 저장/저장안함 → API 호출
});

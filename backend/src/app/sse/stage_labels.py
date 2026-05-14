from __future__ import annotations

from app.models.job import JobStage

STAGE_LABELS: dict[JobStage, str] = {
    JobStage.QUEUED: "분석 요청 접수",
    JobStage.FORMAT_CONVERSION: "문서 형식 변환 중",
    JobStage.VALIDATE_POST_CONVERSION: "변환 무결성 검증 중",
    JobStage.PARSING: "표·조항 구조 인식 중",
    JobStage.EXTRACTING: "계약 당사자 정보 추출 중",
    JobStage.CLASSIFYING: "조항 토픽 분류 중",
    JobStage.RETRIEVING: "표준조항·판례·업종 통계 매칭 중",
    JobStage.COMPARING: "표준·판례 대비 차이 해석 중",
    JobStage.ASSEMBLING: "분석 리포트 정리 중",
    JobStage.DONE: "분석 완료",
}

assert set(STAGE_LABELS.keys()) == set(JobStage), (
    "STAGE_LABELS drifted from JobStage enum"
)

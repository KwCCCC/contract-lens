from __future__ import annotations

import importlib

from app.models.job import JobStage
from app.sse.stage_labels import STAGE_LABELS


def test_all_10_stages_present() -> None:
    assert set(STAGE_LABELS.keys()) == set(JobStage)
    assert len(STAGE_LABELS) == 10


def test_korean_labels_match_spec_10_5_1_1() -> None:
    assert STAGE_LABELS[JobStage.QUEUED] == "분석 요청 접수"
    assert STAGE_LABELS[JobStage.FORMAT_CONVERSION] == "문서 형식 변환 중"
    assert STAGE_LABELS[JobStage.VALIDATE_POST_CONVERSION] == "변환 무결성 검증 중"
    assert STAGE_LABELS[JobStage.PARSING] == "표·조항 구조 인식 중"
    assert STAGE_LABELS[JobStage.EXTRACTING] == "계약 당사자 정보 추출 중"
    assert STAGE_LABELS[JobStage.CLASSIFYING] == "조항 토픽 분류 중"
    assert STAGE_LABELS[JobStage.RETRIEVING] == "표준조항·판례·업종 통계 매칭 중"
    assert STAGE_LABELS[JobStage.COMPARING] == "표준·판례 대비 차이 해석 중"
    assert STAGE_LABELS[JobStage.ASSEMBLING] == "분석 리포트 정리 중"
    assert STAGE_LABELS[JobStage.DONE] == "분석 완료"


def test_no_empty_label() -> None:
    for k, v in STAGE_LABELS.items():
        assert v.strip(), f"empty label for {k}"


def test_import_time_drift_guard() -> None:
    import app.sse.stage_labels as mod

    importlib.reload(mod)
    assert hasattr(mod, "STAGE_LABELS")

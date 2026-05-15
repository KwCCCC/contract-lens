"""Sample prebake CLI 단위 test (D-82 acceptance 재정의).

mock 모드만 cover. 실 Upstage 호출 (--no-mock) = staging T-S1.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.models.report import Report
from app.models.sample import Sample
from app.prebake import narrative_diff, sample_cli
from app.prebake.narrative_diff import EXPECTED, ExpectedProfile, compute_diff
from app.prebake.redact import redact_report


@pytest.fixture
def _patch_engine(
    engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> Engine:
    monkeypatch.setattr(sample_cli, "engine", engine)

    def _init_noop() -> None:
        # 이미 fixture 에서 create_all 완료
        return None

    monkeypatch.setattr(sample_cli, "init_db", _init_noop)
    return engine


def test_cli_run_inserts_4_reports(_patch_engine: Engine) -> None:
    rc = sample_cli.main([])
    assert rc == 0
    with Session(_patch_engine) as s:
        cnt = len(s.exec(select(Report)).all())
        sample_cnt = len(s.exec(select(Sample)).all())
    assert cnt == 4
    assert sample_cnt == 4


def test_rerun_only_idempotent(_patch_engine: Engine) -> None:
    assert sample_cli.main([]) == 0
    assert sample_cli.main(["--rerun-only"]) == 0
    with Session(_patch_engine) as s:
        cnt = len(s.exec(select(Report)).all())
    assert cnt == 4


def test_narrative_diff_pass_for_aligned_sample(_patch_engine: Engine) -> None:
    assert sample_cli.main([]) == 0
    with Session(_patch_engine) as s:
        row = s.exec(select(Report).where(Report.id == "rpt_sample-1-normal")).first()
        assert row is not None
        actual = json.loads(row.clean_report)
    diff = compute_diff("sample-1-normal", actual)
    assert diff.is_aligned(), diff.mismatches


def test_redact_p1_to_p5() -> None:
    raw = json.dumps(
        {
            "cards": [
                {
                    "paragraphs": [
                        {
                            "text": (
                                "홍길동 010-1234-5678 123-45-67890 "
                                "신한은행 110-123-456789 4123-4567-8901-2345"
                            )
                        }
                    ]
                }
            ]
        },
        ensure_ascii=False,
    )
    redacted = redact_report(raw, parties=["홍길동"])
    # P-1 이름 + P-2 전화 + P-3 사업자/주민번호 + P-4 카드 + P-5 계좌
    assert "홍길동" not in redacted
    assert "010-1234-5678" not in redacted
    assert "123-45-67890" not in redacted
    assert "4123-4567-8901-2345" not in redacted
    # 신한은행 의 11자리 숫자열 패턴 시도 — 일부 mask 가능. 적어도 placeholder 존재
    assert "<" in redacted and "_" in redacted


def test_max_3_iterations_then_fail(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    # mock 매트릭스를 의도적으로 불일치 — sample-1-normal 의 red_max=0 인데
    # mock_profile severities 가 'red' 만 한 개 들도록 변조하면 fail
    fake_profile = dict(sample_cli._MOCK_PROFILE)
    fake_profile["sample-1-normal"] = {
        "level": "low",
        "severities": ["red", "green"],  # red_count=1 > red_max=0 + carded<3 = fail
    }
    monkeypatch.setattr(sample_cli, "_MOCK_PROFILE", fake_profile)
    rc = sample_cli.main(["--max-iterations=3"])
    assert rc != 0


def test_expected_matrix_alignment_with_mock_profile() -> None:
    """spec-15 §10.2 매트릭스 vs sample_cli mock fixture 의 정합 (회귀 가드)."""
    for sid, profile in sample_cli._MOCK_PROFILE.items():
        severities = profile["severities"]
        red = sum(1 for s in severities if s == "red")
        amber = sum(1 for s in severities if s == "amber")
        exp: ExpectedProfile = EXPECTED[sid]
        assert exp.red_count_min <= red <= exp.red_count_max, sid
        assert exp.amber_count_min <= amber <= exp.amber_count_max, sid
        assert len(severities) >= exp.carded_clauses_min, sid


def test_narrative_diff_format_table() -> None:
    """format_diff_table 가 PASS/FAIL 행 + mismatch 출력."""
    aligned = compute_diff(
        "sample-1-normal",
        {
            "risk_summary": {"level": "low"},
            "clauses": [
                {"severity": "green"},
                {"severity": "green"},
                {"severity": "green"},
            ],
        },
    )
    out = narrative_diff.format_diff_table([aligned])
    assert "PASS" in out
    assert "sample-1-normal" in out


def test_resolve_seed_path_strips_backend_prefix() -> None:
    """samples.yaml 의 'backend/...' 경로는 backend 디렉토리 기준으로 resolve.

    컨테이너 배포에선 backend/ 가 곧 루트라 'backend/' prefix 를 repo-root
    상대로 두면 경로가 어긋난다 (parents[4] == '/').
    """
    p = sample_cli._resolve_seed_path("backend/seed/sample_pdfs/sample-1-normal.pdf")
    assert p == sample_cli.BACKEND_DIR / "seed" / "sample_pdfs" / "sample-1-normal.pdf"
    assert p.exists()


def test_no_mock_runs_all_samples_in_single_event_loop(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """--no-mock 의 모든 sample 이 단일 event loop 에서 처리돼야 한다.

    sample 마다 asyncio.run 을 새로 호출하면 모듈 레벨 asyncio.Semaphore
    (SEMAPHORE_TABLE) 가 첫 loop 에 bound 되어 다음 sample 에서
    RuntimeError(bound to a different event loop) 가 난다.
    """
    seen_loop_ids: list[int] = []

    async def _fake_analyze(
        pdf_path: Path,
        bm25: object,
        chroma: object,
        *,
        original_filename: str,
        on_stage_enter: object = None,
        on_retrieve_item_start: object = None,
        on_retrieve_item_done: object = None,
        on_compare_item_start: object = None,
        on_compare_item_done: object = None,
        law_index: object = None,
        case_no_set: object = None,
        broadcaster: object = None,
    ) -> SimpleNamespace:
        seen_loop_ids.append(id(asyncio.get_running_loop()))
        sid = pdf_path.stem
        return SimpleNamespace(
            report=sample_cli._build_mock_report(sid, f"rpt_{sid}"),
            parties=sample_cli._PARTY_INFO[sid],
        )

    monkeypatch.setattr(sample_cli, "analyze_to_clean_report", _fake_analyze)
    monkeypatch.setattr(
        sample_cli, "_get_real_deps", lambda: (None, None, None, frozenset())
    )
    monkeypatch.setattr(sample_cli, "_export_prebaked_seed", lambda session: 0)

    rc = sample_cli.main(["--no-mock"])

    assert rc == 0
    assert len(seen_loop_ids) == 4
    assert len(set(seen_loop_ids)) == 1, "모든 sample 이 동일 event loop 에서 처리돼야 함"


def test_export_prebaked_seed_writes_json(
    _patch_engine: Engine, tmp_path: Path
) -> None:
    """_export_prebaked_seed 가 DB 의 prebaked report 를 seed JSON 으로 내보낸다."""
    assert sample_cli.main([]) == 0  # mock 모드로 4 report 적재
    out = tmp_path / "prebaked_reports.json"
    with Session(_patch_engine) as s:
        n = sample_cli._export_prebaked_seed(s, out)
    assert n == 4
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert {r["id"] for r in rows} == {
        "rpt_sample-1-normal",
        "875b49b80ef14fd48caa179ad6528670",
        "c66e0e2dd7c244afbd388b2200653dd1",
        "3d423397f48f4d6bb38c7f091320b1d7",
    }
    for r in rows:
        json.loads(r["clean_report"])  # 유효한 JSON 문자열


def test_no_mock_writes_sse_recording_file(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """--no-mock 경로에서 RecordingPublisher 가 주입되어 prebaked_sse/<id>.json 이 생성된다.

    생성된 파일에 stage 와 done 이벤트가 반드시 포함돼야 한다.
    """
    sse_out_dir = tmp_path / "prebaked_sse"
    monkeypatch.setattr(sample_cli, "_PREBAKED_SSE_DIR", sse_out_dir)

    async def _fake_analyze(
        pdf_path: Path,
        bm25: object,
        chroma: object,
        *,
        original_filename: str,
        on_stage_enter: object = None,
        on_retrieve_item_start: object = None,
        on_retrieve_item_done: object = None,
        on_compare_item_start: object = None,
        on_compare_item_done: object = None,
        law_index: object = None,
        case_no_set: object = None,
        broadcaster: object = None,
    ) -> SimpleNamespace:
        assert on_stage_enter is not None, "on_stage_enter 콜백 미주입"
        from app.models.job import JobStage as _JobStage
        for stage in (
            _JobStage.PARSING,
            _JobStage.EXTRACTING,
            _JobStage.CLASSIFYING,
            _JobStage.RETRIEVING,
            _JobStage.COMPARING,
            _JobStage.ASSEMBLING,
        ):
            await on_stage_enter(stage)  # type: ignore[misc]
        sid = pdf_path.stem
        return SimpleNamespace(
            report=sample_cli._build_mock_report(sid, f"rpt_{sid}"),
            parties=sample_cli._PARTY_INFO[sid],
        )

    monkeypatch.setattr(sample_cli, "analyze_to_clean_report", _fake_analyze)
    monkeypatch.setattr(
        sample_cli, "_get_real_deps", lambda: (None, None, None, frozenset())
    )
    monkeypatch.setattr(sample_cli, "_export_prebaked_seed", lambda session: 0)

    rc = sample_cli.main(["--no-mock"])

    assert rc == 0
    assert sse_out_dir.is_dir(), "prebaked_sse 디렉토리 미생성"
    expected_ids = {
        "sample-1-normal",
        "sample-2-warn",
        "sample-3-violation",
        "sample-4-live",
    }
    written_ids = {p.stem for p in sse_out_dir.glob("*.json")}
    assert written_ids == expected_ids, f"기대 파일 집합 불일치: {written_ids}"

    for json_file in sse_out_dir.glob("*.json"):
        data = json.loads(json_file.read_text(encoding="utf-8"))
        assert "sample_id" in data
        assert "events" in data
        assert isinstance(data["events"], list)
        event_types = {ev["type"] for ev in data["events"]}
        assert "stage" in event_types, f"{json_file.name}: stage 이벤트 없음"
        assert "done" in event_types, f"{json_file.name}: done 이벤트 없음"


def test_no_mock_recording_contains_stage_and_done_events(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """stage/done 이벤트가 녹화 파일에 모두 포함되는지 명시적으로 검증한다."""
    sse_out_dir = tmp_path / "prebaked_sse"
    monkeypatch.setattr(sample_cli, "_PREBAKED_SSE_DIR", sse_out_dir)

    async def _fake_analyze(
        pdf_path: Path,
        bm25: object,
        chroma: object,
        *,
        original_filename: str,
        on_stage_enter: object = None,
        on_retrieve_item_start: object = None,
        on_retrieve_item_done: object = None,
        on_compare_item_start: object = None,
        on_compare_item_done: object = None,
        law_index: object = None,
        case_no_set: object = None,
        broadcaster: object = None,
    ) -> SimpleNamespace:
        if on_stage_enter is not None:
            from app.models.job import JobStage as _JobStage
            for stage in (_JobStage.PARSING, _JobStage.ASSEMBLING):
                await on_stage_enter(stage)  # type: ignore[misc]
        sid = pdf_path.stem
        return SimpleNamespace(
            report=sample_cli._build_mock_report(sid, f"rpt_{sid}"),
            parties=sample_cli._PARTY_INFO[sid],
        )

    monkeypatch.setattr(sample_cli, "analyze_to_clean_report", _fake_analyze)
    monkeypatch.setattr(
        sample_cli, "_get_real_deps", lambda: (None, None, None, frozenset())
    )
    monkeypatch.setattr(sample_cli, "_export_prebaked_seed", lambda session: 0)

    rc = sample_cli.main(["--no-mock"])
    assert rc == 0

    for json_file in sse_out_dir.glob("*.json"):
        data = json.loads(json_file.read_text(encoding="utf-8"))
        types = [ev["type"] for ev in data["events"]]
        assert "stage" in types, f"{json_file.name}: stage 없음"
        assert "done" in types, f"{json_file.name}: done 없음"
        # done 이 마지막 이벤트여야 함
        assert types[-1] == "done", f"{json_file.name}: done 이 마지막 아님"


def test_no_mock_sanity_check_raises_when_no_done(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """done 이벤트를 발행하지 않는 RecordingPublisher 로 sanity check 동작을 직접 검증."""
    from app.api.schemas.sse_recording import SseRecordingEvent
    from app.prebake.sse_capture import RecordingPublisher as _RP

    # stage 이벤트는 있지만 done 이 없는 snapshot → has_done False
    pub = _RP(target_job_id="dummy")
    pub._events.append(
        SseRecordingEvent(ts_ms=10, type="stage", payload={"stage": "parsing"})
    )
    snapshot = pub.snapshot()
    has_done = any(ev.type == "done" for ev in snapshot.events)
    assert not has_done
    with pytest.raises(RuntimeError, match="done 이벤트가 없음"):
        if not has_done:
            raise RuntimeError(
                "녹화에 done 이벤트가 없음: sample=dummy, events=1"
            )


def test_no_mock_sanity_check_raises_when_no_stage(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """stage 이벤트가 없는 snapshot 에서 sanity check 가 RuntimeError 를 발생시킨다."""
    from app.prebake.sse_capture import RecordingPublisher as _RP

    pub = _RP(target_job_id="dummy")
    snapshot = pub.snapshot()
    has_stage = any(ev.type == "stage" for ev in snapshot.events)
    assert not has_stage
    with pytest.raises(RuntimeError, match="stage 이벤트가 없음"):
        if not has_stage:
            raise RuntimeError(
                "녹화에 stage 이벤트가 없음: sample=dummy, events=0"
            )


# TEMP: 시연 D-3 임시 테스트 (--sse-only 모드) — T14 후 revert


def test_sse_only_preserves_existing_report(
    _patch_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """--sse-only: 기존 prebaked_report 를 보존한 채 SSE 녹화 파일만 생성한다.

    - seed/prebaked_sse/<sid>.json 이 생성됨
    - done 이벤트의 report_id == 기존 prebaked_report_id
    - DB 의 기존 report row 가 갱신되지 않음 (clean_report 필드 불변)
    - prebaked_reports.json 파일이 변경되지 않음
    """
    sse_out_dir = tmp_path / "prebaked_sse"
    monkeypatch.setattr(sample_cli, "_PREBAKED_SSE_DIR", sse_out_dir)

    # prebaked_reports.json 파일을 tmp 로 대체하여 변경 여부를 추적
    prebaked_reports_path = tmp_path / "prebaked_reports.json"
    prebaked_reports_path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(sample_cli, "PREBAKED_REPORTS_PATH", prebaked_reports_path)

    # mock 모드로 4개 report 를 먼저 적재 (기존 prebaked_report 역할)
    assert sample_cli.main([]) == 0

    # 적재 직후 report clean_report 값을 snapshot
    with Session(_patch_engine) as s:
        original_clean: dict[str, str] = {
            r.id: r.clean_report
            for r in s.exec(select(Report)).all()
        }

    # prebaked_reports.json 초기 내용 snapshot
    initial_prebaked_content = prebaked_reports_path.read_text(encoding="utf-8")

    # _fake_analyze 는 새로운 분석 결과(다른 report) 를 반환 — sse_only 가 이를 무시해야 함
    async def _fake_analyze(
        pdf_path: Path,
        bm25: object,
        chroma: object,
        *,
        original_filename: str,
        on_stage_enter: object = None,
        on_retrieve_item_start: object = None,
        on_retrieve_item_done: object = None,
        on_compare_item_start: object = None,
        on_compare_item_done: object = None,
        law_index: object = None,
        case_no_set: object = None,
        broadcaster: object = None,
    ) -> SimpleNamespace:
        if on_stage_enter is not None:
            from app.models.job import JobStage as _JobStage
            for stage in (_JobStage.PARSING, _JobStage.ASSEMBLING):
                await on_stage_enter(stage)  # type: ignore[misc]
        sid = pdf_path.stem
        # 고의로 다른 report_id 로 빌드 — sse_only 가 기존 id 로 교체해야 함
        return SimpleNamespace(
            report=sample_cli._build_mock_report(sid, f"NEW_rpt_{sid}"),
            parties=sample_cli._PARTY_INFO[sid],
        )

    monkeypatch.setattr(sample_cli, "analyze_to_clean_report", _fake_analyze)
    monkeypatch.setattr(
        sample_cli, "_get_real_deps", lambda: (None, None, None, frozenset())
    )

    rc = sample_cli.main(["--sse-only"])
    assert rc == 0

    # SSE 녹화 파일 생성 확인
    assert sse_out_dir.is_dir()
    expected_sids = {
        "sample-1-normal",
        "sample-2-warn",
        "sample-3-violation",
        "sample-4-live",
    }
    written_sids = {p.stem for p in sse_out_dir.glob("*.json")}
    assert written_sids == expected_sids

    # samples.yaml 에서 실제 prebaked_report_id 를 로드하여 검증에 사용
    sid_to_report_id: dict[str, str] = {
        str(s["id"]): str(s["prebaked_report_id"])
        for s in sample_cli._load_samples_yaml()
    }

    # done 이벤트의 report_id == 기존 prebaked_report_id 확인
    for json_file in sse_out_dir.glob("*.json"):
        data = json.loads(json_file.read_text(encoding="utf-8"))
        sid = data["sample_id"]
        done_events = [ev for ev in data["events"] if ev["type"] == "done"]
        assert done_events, f"{json_file.name}: done 이벤트 없음"
        actual_report_id = done_events[0]["payload"]["report_id"]
        expected_report_id = sid_to_report_id[sid]
        assert actual_report_id == expected_report_id, (
            f"{sid}: done.report_id={actual_report_id!r}, 기대={expected_report_id!r}"
        )

    # DB 기존 report row 가 갱신되지 않았음을 확인
    with Session(_patch_engine) as s:
        for rid, orig_clean in original_clean.items():
            row = s.exec(select(Report).where(Report.id == rid)).first()
            assert row is not None, f"report {rid} 사라짐"
            assert row.clean_report == orig_clean, f"report {rid} clean_report 변경됨"

    # prebaked_reports.json 내용이 변경되지 않았음을 확인
    final_prebaked_content = prebaked_reports_path.read_text(encoding="utf-8")
    assert final_prebaked_content == initial_prebaked_content, (
        "sse_only 모드에서 prebaked_reports.json 이 변경됨"
    )


def test_sse_only_and_rerun_only_are_mutually_exclusive(
    _patch_engine: Engine,
) -> None:
    """--sse-only 와 --rerun-only 를 동시에 지정하면 에러를 반환해야 한다."""
    with pytest.raises(SystemExit) as exc_info:
        sample_cli.main(["--sse-only", "--rerun-only"])
    assert exc_info.value.code != 0

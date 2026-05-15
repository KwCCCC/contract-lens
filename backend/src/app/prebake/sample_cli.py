"""Sample prebake CLI (spec-15 §3.6 단계 (2), §10.5.2).

usage:
  python -m app.prebake.sample_cli                # default --mock --use-existing-pdf
  python -m app.prebake.sample_cli --rerun-only   # 이미 prebake 된 sample skip
  python -m app.prebake.sample_cli --no-mock      # 실 Upstage 호출 (staging T-S1)
  python -m app.prebake.sample_cli --sse-only     # TEMP: SSE 녹화만 재캡처, report 보존 (시연 D-3, T14 후 revert)

D-82: 본 chain 의 default 는 mocked Upstage. 실 호출 (--no-mock) 은 시연 D-3
(2026-05-19) 매뉴얼 staging task 에서.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import yaml
from sqlmodel import Session, select

from app.api.schemas.report import (
    ClauseCard,
    ClauseMetadata,
    Comparisons,
    Paragraph,
    PrecedentCell,
    ReportResponse,
    RiskSummary,
    StandardCell,
    StatCell,
)
from app.chroma_init import (
    init_collections,
    load_chroma_collections,
    verify_collections,
)
from app.config import get_settings
from app.db import engine, init_db
from app.models.job import JobStage
from app.models.report import Report
from app.models.sample import Sample
from app.prebake.narrative_diff import DiffResult, compute_diff, format_diff_table
from app.prebake.redact import redact_report
from app.prebake.sse_capture import RecordingPublisher, dump_recording
from app.services.analyze import analyze_to_clean_report
from app.services.multiagent.law_index import load_law_index
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes, build_bm25_indexes
from app.sse.events import DoneEvent, StageEvent
from app.sse.stage_labels import STAGE_LABELS

# __file__ == <backend>/src/app/prebake/sample_cli.py — parents[3] 는 항상
# backend 콘텐츠 루트 (<repo>/backend 또는 컨테이너 WORKDIR /app).
BACKEND_DIR = Path(__file__).resolve().parents[3]

# --no-mock 실행이 생성하는 SSE 녹화 파일 디렉토리. tests 에서 monkeypatch 가능.
_PREBAKED_SSE_DIR = BACKEND_DIR / "seed" / "prebaked_sse"


def _resolve_seed_path(rel: str) -> Path:
    """samples.yaml 의 repo-root 상대 'backend/...' 경로를 BACKEND_DIR 기준으로 resolve.

    backend/ 가 repo 하위든 컨테이너 루트든 동일하게 동작.
    """
    parts = Path(rel).parts
    if parts and parts[0] == "backend":
        parts = parts[1:]
    return BACKEND_DIR.joinpath(*parts)


SAMPLES_YAML = BACKEND_DIR / "seed" / "samples.yaml"
# --no-mock 실행이 생성하고 커밋하는 prebaked report seed. 배포 startup 의
# load_prebaked 가 이 파일을 prod DB 에 upsert 한다.
PREBAKED_REPORTS_PATH = BACKEND_DIR / "seed" / "prebaked_reports.json"

# spec-15 §10.5.1: 가공 인적 정보 (redact 검증용)
_PARTY_INFO: dict[str, dict[str, str]] = {
    "sample-1-normal": {
        "company": "주식회사 테크스타트",
        "worker": "김민수",
        "phone": "010-1234-5678",
        "biz_num": "123-45-67890",
    },
    "sample-2-warn": {
        "company": "카페 모닝브루",
        "worker": "박지영",
        "phone": "010-2345-6789",
        "biz_num": "234-56-78901",
    },
    "sample-3-violation": {
        "company": "주식회사 IT파트너스",
        "worker": "이도현",
        "phone": "010-3456-7890",
        "biz_num": "345-67-89012",
    },
    "sample-4-live": {
        "company": "리테일포레스트",
        "worker": "최수아",
        "phone": "010-4567-8901",
        "biz_num": "456-78-90123",
    },
}


def _load_samples_yaml() -> list[dict[str, Any]]:
    with open(SAMPLES_YAML, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    samples = data.get("samples", [])
    if not isinstance(samples, list):
        raise ValueError(f"samples.yaml malformed: {SAMPLES_YAML}")
    return [s for s in samples if isinstance(s, dict)]


def _seed_samples_table(session: Session, samples: Iterable[dict[str, Any]]) -> int:
    """samples.yaml → samples 테이블 idempotent INSERT/UPDATE."""
    count = 0
    for s in samples:
        sid = str(s["id"])
        existing = session.exec(select(Sample).where(Sample.id == sid)).first()
        if existing is None:
            row = Sample(
                id=sid,
                title=s["title"],
                industry=s["industry"],
                description=s["description"],
                prebaked_report_id=s.get("prebaked_report_id"),
                risk_summary=s.get("risk_summary", ""),
                display_order=int(s.get("display_order", 0)),
            )
            session.add(row)
        else:
            existing.title = s["title"]
            existing.industry = s["industry"]
            existing.description = s["description"]
            existing.prebaked_report_id = s.get("prebaked_report_id")
            existing.risk_summary = s.get("risk_summary", "")
            existing.display_order = int(s.get("display_order", 0))
            session.add(existing)
        count += 1
    session.commit()
    return count


def _empty_comparisons() -> Comparisons:
    return Comparisons(
        standard=StandardCell(relevant=False),
        precedent=PrecedentCell(relevant=False),
        stat=StatCell(relevant=False),
    )


def _build_mock_clause(
    sample_id: str,
    idx: int,
    severity: Literal["red", "amber", "green"],
    summary: str,
    party_text: str,
) -> ClauseCard:
    src_text = f"제{idx}조 ({summary}) — {party_text}"
    return ClauseCard(
        id=f"{sample_id}-c{idx}",
        clause_order=idx,
        page=1,
        dimension_keys=["wage"] if idx == 1 else ["work_hours"],
        severity=severity,
        summary=summary,
        source_text=src_text,
        paragraphs=[Paragraph(text=src_text, marks=[])],
        commentary_text=f"{summary} 관련 해설",
        comparisons=_empty_comparisons(),
        metadata=ClauseMetadata(),
    )


# 매트릭스 (narrative_diff.EXPECTED 와 정합)
_MOCK_PROFILE: dict[str, dict[str, Any]] = {
    "sample-1-normal": {
        "level": "low",
        "severities": ["green", "green", "green", "amber"],  # 4 clauses, 1 amber
    },
    "sample-2-warn": {
        "level": "medium",
        "severities": ["amber", "amber", "amber", "amber", "green"],  # 5 clauses
    },
    "sample-3-violation": {
        "level": "high",
        "severities": ["red", "red", "red", "red", "red", "amber"],  # 6 clauses
    },
    "sample-4-live": {
        "level": "medium",
        "severities": ["amber", "amber", "amber", "green", "green"],  # 5 clauses, 3 amber
    },
}


def _build_mock_report(sample_id: str, report_id: str) -> ReportResponse:
    profile = _MOCK_PROFILE[sample_id]
    parties = _PARTY_INFO[sample_id]
    severities = profile["severities"]
    party_text = (
        f"{parties['company']} (대표 {parties['worker']}, "
        f"{parties['phone']}, 사업자번호 {parties['biz_num']})"
    )
    clauses = [
        _build_mock_clause(sample_id, idx + 1, sev, f"조항 {idx + 1}", party_text)
        for idx, sev in enumerate(severities)
    ]
    red = sum(1 for c in clauses if c.severity == "red")
    amber = sum(1 for c in clauses if c.severity == "amber")
    green = sum(1 for c in clauses if c.severity == "green")
    risk = RiskSummary(
        level=profile["level"],
        total_clauses=len(clauses),
        red_count=red,
        amber_count=amber,
        green_count=green,
        score=(red * 30 + amber * 10),
    )
    return ReportResponse(
        id=report_id,
        created_at=datetime.now(UTC),
        original_filename=f"{sample_id}.pdf",
        risk_summary=risk,
        clauses=clauses,
    )


def _report_exists(session: Session, report_id: str) -> bool:
    return session.exec(select(Report).where(Report.id == report_id)).first() is not None


def _upsert_report(session: Session, report_id: str, clean_json: str) -> None:
    existing = session.exec(select(Report).where(Report.id == report_id)).first()
    if existing is None:
        row = Report(id=report_id, clean_report=clean_json)
        session.add(row)
    else:
        existing.clean_report = clean_json
        session.add(existing)
    session.commit()


def _process_sample_mock(
    session: Session, sample: dict[str, Any], *, rerun_only: bool
) -> DiffResult:
    sid = str(sample["id"])
    report_id = str(sample["prebaked_report_id"])
    if rerun_only and _report_exists(session, report_id):
        existing = session.exec(select(Report).where(Report.id == report_id)).first()
        assert existing is not None
        actual = json.loads(existing.clean_report)
        return compute_diff(sid, actual)
    report = _build_mock_report(sid, report_id)
    raw_json = report.model_dump_json()
    parties = _PARTY_INFO[sid]
    party_strings = [parties["company"], parties["worker"]]
    redacted_json = redact_report(raw_json, party_strings)
    _upsert_report(session, report_id, redacted_json)
    actual = json.loads(redacted_json)
    return compute_diff(sid, actual)


def _make_seq_counter() -> tuple[list[int], Any]:
    """단조 증가 seq 카운터를 반환한다. (counter[0], async callable)"""
    counter = [0]

    async def _next() -> int:
        counter[0] += 1
        return counter[0]

    return counter, _next


async def _zero_seq() -> int:
    return 0


_REAL_BM25: Bm25Indexes | None = None
_REAL_CHROMA: ChromaCollections | None = None
_REAL_LAW_INDEX: Any = None
_REAL_CASE_NO_SET: frozenset[str] | None = None


def _get_real_deps() -> tuple[Bm25Indexes, ChromaCollections, Any, frozenset[str]]:
    """multiagent 분석 의존성 — 라이브 pipeline.py / main.py lifespan 과 동일 구성."""
    global _REAL_BM25, _REAL_CHROMA, _REAL_LAW_INDEX, _REAL_CASE_NO_SET
    if _REAL_BM25 is None:
        _REAL_BM25 = build_bm25_indexes()
    if _REAL_CHROMA is None:
        chroma_path = get_settings().chroma_path
        init_collections(chroma_path)
        verify_collections(chroma_path)
        _REAL_CHROMA = load_chroma_collections(chroma_path)
    if _REAL_CASE_NO_SET is None:
        settings = get_settings()
        law_path = _resolve_seed_path(settings.multi_agent_law_articles_path)
        _REAL_LAW_INDEX = load_law_index(law_path) if law_path.exists() else None
        prec_path = _resolve_seed_path(settings.seeds_dir) / "precedents.json"
        if prec_path.exists():
            raw = json.loads(prec_path.read_text(encoding="utf-8"))
            _REAL_CASE_NO_SET = frozenset(
                r["case_no"] for r in raw if "case_no" in r
            )
        else:
            _REAL_CASE_NO_SET = frozenset()
    return _REAL_BM25, _REAL_CHROMA, _REAL_LAW_INDEX, _REAL_CASE_NO_SET


async def _process_sample_real(
    session: Session,
    sample: dict[str, Any],
    *,
    rerun_only: bool,
    sse_only: bool = False,  # TEMP: 시연 D-3 임시 — T14 후 revert
) -> DiffResult:
    """실 Upstage 호출 + multiagent 경로 (라이브 pipeline.py 와 동일).

    bm25+chroma+law_index+precedents 환경 + .env 필수. 본 chain 의 default
    scope 밖 — CLI 에서 --no-mock 시에만 호출.

    sse_only=True (TEMP): 기존 prebaked_report 가 있을 때만 동작. 분석 pipeline 은
    그대로 실행(SSE 캡처 목적)하되, done 이벤트의 report_id 를 기존 id 로 강제 교체,
    DB upsert 및 prebaked_reports.json write 를 skip 한다.
    """
    sid = str(sample["id"])
    report_id = str(sample["prebaked_report_id"])

    # TEMP: sse_only — 기존 report 가 없으면 skip (캡처 대상 없음)
    preserved_clean_json: str | None = None
    if sse_only:
        existing_report = session.exec(
            select(Report).where(Report.id == report_id)
        ).first()
        if existing_report is None:
            logging.getLogger(__name__).warning(
                "sse_only: prebaked_report 없음, skip — sample=%s report_id=%s",
                sid,
                report_id,
            )
            # 기존 report 없으므로 diff 계산 불가 — 빈 결과 반환
            return compute_diff(sid, {})
        preserved_clean_json = existing_report.clean_report

    if rerun_only and _report_exists(session, report_id):
        existing = session.exec(select(Report).where(Report.id == report_id)).first()
        assert existing is not None
        actual = json.loads(existing.clean_report)
        return compute_diff(sid, actual)

    pdf_rel = sample.get("pdf_path")
    if not pdf_rel:
        raise ValueError(f"sample {sid} missing pdf_path in samples.yaml")
    pdf_path = _resolve_seed_path(pdf_rel)
    if not pdf_path.exists():
        raise FileNotFoundError(f"sample PDF not found: {pdf_path}")

    bm25, chroma, law_index, case_no_set = _get_real_deps()
    publisher = RecordingPublisher(target_job_id=report_id)
    _counter, _next_seq = _make_seq_counter()

    # run_pipeline 흐름과 동일하게 FORMAT_CONVERSION 부터 시작
    await publisher.publish(
        report_id,
        StageEvent(
            seq=await _next_seq(),
            stage=JobStage.FORMAT_CONVERSION,
            stage_label=STAGE_LABELS[JobStage.FORMAT_CONVERSION],
            started_at=datetime.now(UTC),
        ),
    )
    await publisher.publish(
        report_id,
        StageEvent(
            seq=await _next_seq(),
            stage=JobStage.VALIDATE_POST_CONVERSION,
            stage_label=STAGE_LABELS[JobStage.VALIDATE_POST_CONVERSION],
            started_at=datetime.now(UTC),
        ),
    )

    async def _on_stage(stage: JobStage) -> None:
        await publisher.publish(
            report_id,
            StageEvent(
                seq=await _next_seq(),
                stage=stage,
                stage_label=STAGE_LABELS[stage],
                started_at=datetime.now(UTC),
            ),
        )

    broadcaster = MultiAgentBroadcaster(
        publisher=publisher, job_id=report_id, seq_factory=_next_seq
    )
    result = await analyze_to_clean_report(
        pdf_path,
        bm25,
        chroma,
        original_filename=pdf_path.name,
        on_stage_enter=_on_stage,
        law_index=law_index,
        case_no_set=case_no_set,
        broadcaster=broadcaster,
    )
    report = result.report.model_copy(update={"id": report_id})

    # DONE stage + done 이벤트 — run_pipeline 의 _complete_pipeline_pending_optin 흐름 모사
    # TEMP (sse_only): done 이벤트의 report_id 는 기존 prebaked_report_id 로 강제 유지.
    # report_id == sample["prebaked_report_id"] 이므로 sse_only 여부와 무관하게 동일.
    await publisher.publish(
        report_id,
        StageEvent(
            seq=await _next_seq(),
            stage=JobStage.DONE,
            stage_label=STAGE_LABELS[JobStage.DONE],
            started_at=datetime.now(UTC),
        ),
    )
    await publisher.publish(
        report_id,
        DoneEvent(
            seq=await _next_seq(),
            job_id=report_id,
            report_id=report_id,
            report=report,
        ),
    )

    raw_json = report.model_dump_json()
    party_strings = [v for v in result.parties.values() if v]
    redacted_json = redact_report(raw_json, party_strings)

    if sse_only:
        # TEMP: DB upsert 및 prebaked_reports.json write skip — 기존 report 보존
        pass
    else:
        _upsert_report(session, report_id, redacted_json)

    # sanity check: stage 와 done 이벤트가 반드시 존재해야 함
    snapshot = publisher.snapshot()
    has_stage = any(ev.type == "stage" for ev in snapshot.events)
    has_done = any(ev.type == "done" for ev in snapshot.events)
    if not has_stage:
        raise RuntimeError(
            f"녹화에 stage 이벤트가 없음: sample={sid}, events={len(snapshot.events)}"
        )
    if not has_done:
        raise RuntimeError(
            f"녹화에 done 이벤트가 없음: sample={sid}, events={len(snapshot.events)}"
        )

    # SSE 이벤트 녹화를 seed 파일로 저장
    sse_out = _PREBAKED_SSE_DIR / f"{sid}.json"
    dump_recording(snapshot, sse_out, sample_id=sid)

    if sse_only and preserved_clean_json is not None:
        # TEMP: diff 는 보존된 기존 report 기준으로 계산
        actual = json.loads(preserved_clean_json)
    else:
        actual = json.loads(redacted_json)
    return compute_diff(sid, actual)


def _export_prebaked_seed(
    session: Session, path: Path = PREBAKED_REPORTS_PATH
) -> int:
    """DB 의 prebaked report row 를 배포용 seed JSON 으로 내보낸다.

    load_prebaked 가 배포 startup 에서 이 파일을 prod DB 에 upsert 한다.
    """
    rows: list[dict[str, str]] = []
    for s in _load_samples_yaml():
        rid = str(s["prebaked_report_id"])
        rep = session.exec(select(Report).where(Report.id == rid)).first()
        if rep is not None:
            rows.append({"id": rep.id, "clean_report": rep.clean_report})
    path.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return len(rows)


async def _run_samples(
    session: Session,
    samples: list[dict[str, Any]],
    *,
    no_mock: bool,
    rerun_only: bool,
    max_iterations: int,
    sse_only: bool = False,  # TEMP: 시연 D-3 임시 — T14 후 revert
) -> list[DiffResult]:
    """모든 sample 을 단일 event loop 에서 처리.

    sample 마다 asyncio.run 을 새로 호출하면 모듈 레벨 Semaphore 가 다른
    loop 에 bound 되어 깨진다 (seed_cli 와 동일하게 asyncio.run 1회 원칙).
    """
    results: list[DiffResult] = []
    for s in samples:
        for _iteration in range(max(1, max_iterations)):
            if no_mock:
                diff = await _process_sample_real(
                    session, s, rerun_only=rerun_only, sse_only=sse_only
                )
            else:
                diff = _process_sample_mock(session, s, rerun_only=rerun_only)
            if diff.is_aligned():
                break
            # mock 모드는 매트릭스 정합 fixture 이므로 일치 보장.
            # real 모드는 HTML 수정 staging T-S2 필요 — 본 chain 에서는 fail.
        results.append(diff)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sample prebake CLI (spec-15 §3.6)")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument(
        "--rerun-only",
        action="store_true",
        help="이미 prebake 된 sample 은 skip (idempotent)",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=3,
        help="narrative diff 불일치 시 최대 재시도 (mock 모드는 의미 없음)",
    )
    parser.add_argument(
        "--no-mock",
        action="store_true",
        help="실 Upstage 호출 (staging T-S1, D-82). default = mock",
    )
    # TEMP: 시연 D-3 임시 플래그 — T14 실 녹화 후 revert 예정
    parser.add_argument(
        "--sse-only",
        action="store_true",
        help=(
            "TEMP: SSE 녹화만 재캡처. 기존 prebaked_report/prebaked_reports.json 보존. "
            "--no-mock 강제. --rerun-only 와 mutual exclusive."
        ),
    )
    args = parser.parse_args(argv)

    # TEMP: mutual exclusion 검증
    if args.sse_only and args.rerun_only:
        parser.error("--sse-only 와 --rerun-only 는 함께 사용할 수 없음")

    # TEMP: --sse-only 는 --no-mock 강제
    if args.sse_only:
        args.no_mock = True

    init_db()
    samples = _load_samples_yaml()
    with Session(engine) as session:
        # reports 먼저 INSERT (samples.prebaked_report_id FK 제약 충족)
        results = asyncio.run(
            _run_samples(
                session,
                samples,
                no_mock=args.no_mock,
                rerun_only=args.rerun_only,
                max_iterations=args.max_iterations,
                sse_only=args.sse_only,
            )
        )
        # reports 적재 후 samples 테이블 (FK 제약 만족)
        _seed_samples_table(session, samples)
        if args.no_mock and not args.sse_only:
            n = _export_prebaked_seed(session)
            print(f"OK exported {n} prebaked reports -> {PREBAKED_REPORTS_PATH}")
    table = format_diff_table(results)
    print(table)
    failed = [r for r in results if not r.is_aligned()]
    if failed:
        print(
            "FAIL narrative diff mismatch — staging T-S2 (HTML 미세조정) 필요",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

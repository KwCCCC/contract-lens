from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from app.models import (
    AggregatedStat,
    CacheEntry,
    CostEvent,
    Job,
    JobStage,
    JobStatus,
    Precedent,
    Report,
    Sample,
    StandardClause,
    Stat,
)


@pytest.fixture
def engine_for(tmp_path: Path):  # type: ignore[no-untyped-def]
    eng = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(eng)
    return eng


def test_create_all_tables(engine_for) -> None:  # type: ignore[no-untyped-def]
    with engine_for.connect() as c:
        names = {r[0] for r in c.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table'")}
    expected = {
        "jobs", "reports", "cache_entries", "cost_events", "aggregated_stats",
        "samples", "standard_clauses", "precedents", "stats",
    }
    assert expected.issubset(names)


def test_jobs_has_required_columns(engine_for) -> None:  # type: ignore[no-untyped-def]
    with engine_for.connect() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(jobs)")}
    for col in (
        "id", "sha256", "status", "current_stage", "current_stage_started_at",
        "opt_in", "consent_acknowledged_at", "last_error_type", "last_error_detail",
        "started_at", "completed_at", "last_event_seq", "report_id", "cache_key",
        "created_at", "source_kind",
    ):
        assert col in cols, f"jobs missing {col}"


def test_jobs_new_columns_defaults() -> None:
    j = Job(sha256="abc")
    assert j.report_id is None
    assert j.cache_key is None
    assert j.last_event_seq == 0
    assert j.started_at is None


def test_jobs_new_columns_accept_values() -> None:
    now = datetime.now(UTC)
    j = Job(
        sha256="abc",
        report_id="rep-1",
        cache_key="ck-1",
        last_event_seq=7,
        started_at=now,
    )
    assert j.report_id == "rep-1"
    assert j.cache_key == "ck-1"
    assert j.last_event_seq == 7
    assert j.started_at == now


def test_jobs_existing_error_columns_preserved_not_renamed() -> None:
    j = Job(
        sha256="abc",
        last_error_type="upstage_unavailable",
        last_error_detail="503 from Solar",
    )
    assert j.last_error_type == "upstage_unavailable"
    assert j.last_error_detail == "503 from Solar"
    assert not hasattr(j, "error_code")
    assert not hasattr(j, "error_message")


def test_samples_has_risk_summary(engine_for) -> None:  # type: ignore[no-untyped-def]
    with engine_for.connect() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(samples)")}
    assert "risk_summary" in cols
    assert "description" in cols
    assert "prebaked_report_id" in cols


def test_round_trip_job(engine_for) -> None:  # type: ignore[no-untyped-def]
    with Session(engine_for) as s:
        job = Job(source_kind="pdf")
        s.add(job)
        s.commit()
        s.refresh(job)
        assert job.status == JobStatus.QUEUED
        assert job.current_stage == JobStage.QUEUED
        assert job.id
        rows = s.exec(select(Job)).all()
        assert len(rows) == 1


def test_round_trip_report_and_cache(engine_for) -> None:  # type: ignore[no-untyped-def]
    with Session(engine_for) as s:
        r = Report(clean_report="{}", sha256="abc")
        s.add(r)
        s.commit()
        s.refresh(r)
        ce = CacheEntry(sha256="abc", report_id=r.id)
        s.add(ce)
        s.commit()
        loaded = s.get(CacheEntry, "abc")
        assert loaded is not None
        assert loaded.report_id == r.id


def test_round_trip_sample(engine_for) -> None:  # type: ignore[no-untyped-def]
    with Session(engine_for) as s:
        sample = Sample(
            id="s-1",
            title="정규직 정상",
            industry="IT",
            description="정상 시나리오",
            risk_summary="green",
        )
        s.add(sample)
        s.commit()
        loaded = s.get(Sample, "s-1")
        assert loaded is not None
        assert loaded.risk_summary == "green"


def test_round_trip_reference_tables(engine_for) -> None:  # type: ignore[no-untyped-def]
    with Session(engine_for) as s:
        s.add(StandardClause(
            id="std-1", base_id="b-1", contract_type="정규직",
            dimension_keys='["wage"]', title="임금", text="...", source="https://www.law.go.kr/x",
        ))
        s.add(Precedent(
            id="p-1", dimension_key="wage", court="대법원",
            decided_at=datetime(2024, 1, 1, tzinfo=UTC),
            case_no="2024다1", summary="요약", source="https://www.law.go.kr/x",
        ))
        s.add(Stat(
            id="st-1", dimension_key="wage", industry="IT", year=2024,
            value='{"avg": 100, "unit": "만원"}', source="https://kosis.kr/x",
        ))
        s.commit()
        assert s.get(StandardClause, "std-1") is not None
        assert s.get(Precedent, "p-1") is not None
        assert s.get(Stat, "st-1") is not None


def test_round_trip_aggregated_stat_and_cost_event(engine_for) -> None:  # type: ignore[no-untyped-def]
    with Session(engine_for) as s:
        s.add(AggregatedStat(
            dimension_key="wage", industry="IT", year=2025, sample_count=10, distribution="{}",
        ))
        s.add(CostEvent(stage="parsing", mode="B", api="parse", model="document-parse",
                        input_tokens=100, output_tokens=0, cost_usd=0.001, latency_ms=200))
        s.commit()
        agg = s.exec(select(AggregatedStat)).all()
        cost = s.exec(select(CostEvent)).all()
        assert len(agg) == 1
        assert len(cost) == 1


def test_db_module_pragmas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/db.sqlite")
    monkeypatch.setenv("UPSTAGE_API_KEY", "x")
    monkeypatch.setenv("ADMIN_TOKEN", "x" * 32)
    monkeypatch.setenv("LAWSEARCH_API_KEY", "x")
    monkeypatch.setenv("LIBREOFFICE_PATH", "/tmp/x")
    from app.config import get_settings
    get_settings.cache_clear()
    import importlib

    import app.db
    importlib.reload(app.db)
    app.db.init_db()
    with app.db.engine.connect() as c:
        fk = c.exec_driver_sql("PRAGMA foreign_keys").scalar()
        wal = c.exec_driver_sql("PRAGMA journal_mode").scalar()
    assert fk == 1
    assert str(wal).lower() == "wal"


from app.domain.seed_schemas import StandardSeed, ContractTypeLiteral, SeedValidationError


def test_standard_seed_accepts_foreign_worker_type():
    row = StandardSeed(
        id="std-labor_foreign_worker-wage-001",
        base_id="std-labor_foreign_worker-wage",
        contract_type="labor_foreign_worker",
        dimension_keys=["wage_weekly_rest"],
        title="외국인근로자 임금",
        text="사용자는 외국인근로자에게...",
        source="https://www.moel.go.kr/some/path",
    )
    assert row.contract_type == "labor_foreign_worker"


def test_standard_seed_accepts_construction_daily_type():
    row = StandardSeed(
        id="std-labor_construction_daily-wage-001",
        base_id="std-labor_construction_daily-wage",
        contract_type="labor_construction_daily",
        dimension_keys=["wage_weekly_rest"],
        title="건설일용근로자 임금",
        text="...",
        source="https://www.moel.go.kr/x",
    )
    assert row.contract_type == "labor_construction_daily"


def test_standard_seed_accepts_minor_and_simple_labor():
    for ct in ("labor_minor", "labor_simple_labor"):
        row = StandardSeed(
            id=f"std-{ct}-wage-001",
            base_id=f"std-{ct}-wage",
            contract_type=ct,
            dimension_keys=["wage_weekly_rest"],
            title="t",
            text="x",
            source="https://www.moel.go.kr/x",
        )
        assert row.contract_type == ct

import json

import pytest
import structlog

from app.logging import configure_logging, get_logger


@pytest.fixture(autouse=True)
def reset_structlog() -> None:
    structlog.reset_defaults()
    configure_logging(level="INFO")


def test_required_fields(capsys: pytest.CaptureFixture[str]) -> None:
    log = get_logger("test").bind(job_id="j-1", stage="parsing", mode="B")
    log.info("parse_started", file="/tmp/a.pdf")
    out = capsys.readouterr().out.strip()
    record = json.loads(out)
    for k in ("timestamp", "level", "logger", "event", "job_id", "stage", "mode"):
        assert k in record, f"missing {k}"
    assert record["event"] == "parse_started"
    assert record["mode"] == "B"
    assert record["job_id"] == "j-1"
    assert record["stage"] == "parsing"
    assert record["file"] == "/tmp/a.pdf"


def test_level_filtering(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(level="WARNING")
    log = get_logger("test").bind(job_id="j-2", stage="extract", mode="A")
    log.info("debug_event")
    log.warning("warn_event")
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1
    record = json.loads(out[0])
    assert record["event"] == "warn_event"
    assert record["level"] == "warning"


def test_bind_chain(capsys: pytest.CaptureFixture[str]) -> None:
    base = get_logger("test").bind(job_id="j-3", stage="compare", mode="B")
    child = base.bind(extra="x")
    child.info("evt")
    record = json.loads(capsys.readouterr().out.strip())
    assert record["job_id"] == "j-3"
    assert record["extra"] == "x"


def test_exception_includes_traceback(capsys: pytest.CaptureFixture[str]) -> None:
    log = get_logger("test").bind(job_id="j-4", stage="upload", mode="B")
    try:
        raise ValueError("boom")
    except ValueError:
        log.exception("caught")
    record = json.loads(capsys.readouterr().out.strip())
    assert record["event"] == "caught"
    assert "exception" in record
    assert "ValueError" in record["exception"]

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_required_fields_loaded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UPSTAGE_API_KEY", "up_test")
    monkeypatch.setenv("ADMIN_TOKEN", "admin-test-token-32-chars-long-x")
    monkeypatch.setenv("LAWSEARCH_API_KEY", "lawsearch-test")
    monkeypatch.setenv("LIBREOFFICE_PATH", "/usr/bin/soffice")
    s = Settings(_env_file=None)
    assert s.upstage_api_key == "up_test"
    assert s.admin_token == "admin-test-token-32-chars-long-x"
    assert s.lawsearch_api_key == "lawsearch-test"
    assert s.libreoffice_path == "/usr/bin/soffice"


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UPSTAGE_API_KEY", "up_test")
    monkeypatch.setenv("ADMIN_TOKEN", "x" * 32)
    monkeypatch.setenv("LAWSEARCH_API_KEY", "lk")
    monkeypatch.setenv("LIBREOFFICE_PATH", "/usr/bin/soffice")
    s = Settings(_env_file=None)
    assert s.upstage_parse_cap == 1
    assert s.upstage_extract_cap == 2
    assert s.upstage_classify_cap == 2
    assert s.upstage_chat_cap == 5
    assert s.upstage_embed_cap == 1
    assert s.rrf_k == 60
    assert s.rrf_min_score == pytest.approx(0.01)
    assert s.compare_seed == 42
    assert s.api_base_prefix == "/api/v1"
    assert s.log_level == "INFO"
    assert s.max_upload_mb == 30
    assert s.max_pages == 100
    assert s.allowed_extensions == [".pdf", ".png", ".jpg", ".jpeg", ".tiff"]
    assert s.libreoffice_warmup is True
    assert s.solar_seed_supported is False


def test_missing_required_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("UPSTAGE_API_KEY", "ADMIN_TOKEN", "LAWSEARCH_API_KEY", "LIBREOFFICE_PATH"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_log_level_literal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UPSTAGE_API_KEY", "up_test")
    monkeypatch.setenv("ADMIN_TOKEN", "x" * 32)
    monkeypatch.setenv("LAWSEARCH_API_KEY", "lk")
    monkeypatch.setenv("LIBREOFFICE_PATH", "/usr/bin/soffice")
    monkeypatch.setenv("LOG_LEVEL", "INVALID")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

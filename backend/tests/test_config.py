from fastapi.testclient import TestClient

from app.main import app


def test_config_returns_four_fields() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/config")
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {
        "max_upload_mb",
        "max_pages",
        "allowed_extensions",
        "api_base_prefix",
    }


def test_config_default_values() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/config")
    body = response.json()
    assert body["max_upload_mb"] == 30
    assert body["max_pages"] == 100
    assert body["api_base_prefix"] == "/api/v1"
    assert len(body["allowed_extensions"]) == 5
    assert body["allowed_extensions"] == [".pdf", ".png", ".jpg", ".jpeg", ".tiff"]

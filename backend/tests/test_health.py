from fastapi.testclient import TestClient

from app.main import app


def test_healthz_returns_status_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_healthz_not_under_api_v1_prefix() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/healthz")
    assert response.status_code == 404

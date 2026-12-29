"""Health, CORS, and basic API availability tests."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.db.session import init_db, reset_engines
from app.main import app


def test_health_returns_ok() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "apk-risk-analyser"
    assert body["stage"] == "B"
    assert body["wifi_mode"] is False
    assert body["llm_enabled"] is False


def test_api_scans_route_returns_200(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    db_path = tmp_path / "health_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    reset_engines()
    init_db(f"sqlite:///{db_path}")
    with TestClient(app) as client:
        response = client.get("/api/scans")
        assert response.status_code == 200
        assert "items" in response.json()


def test_cors_allows_localhost_only() -> None:
    client = TestClient(app)
    allowed = client.options(
        "/health",
        headers={
            "Origin": "http://localhost",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost"

    denied = client.options(
        "/health",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in denied.headers

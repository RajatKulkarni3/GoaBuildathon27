"""Stage A smoke tests for the FastAPI shell."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "apk-risk-analyser",
        "stage": "A",
    }


def test_api_route_returns_404_in_stage_a() -> None:
    client = TestClient(app)
    response = client.get("/api/scans")
    assert response.status_code == 404
    assert "not implemented" in response.json()["detail"].lower()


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

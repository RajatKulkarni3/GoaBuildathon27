"""End-to-end API, XSS escaping, upload cleanup, Wi-Fi pairing, and CLI tests."""

from __future__ import annotations

import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.analysis.exports import render_html_report
from app.analysis.samples import build_sample_report
from app.cli.main import main as cli_main
from app.core.config import get_settings
from app.db.session import init_db, reset_engines
from app.main import app


def _configure_temp_env(monkeypatch, tmp_path: Path, wifi_mode: bool = False) -> Path:  # type: ignore[no-untyped-def]
    db_path = tmp_path / "apkrisk.db"
    upload_dir = tmp_path / "uploads"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("WIFI_MODE", "true" if wifi_mode else "false")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "")
    reset_engines()
    init_db(f"sqlite:///{db_path}")
    return upload_dir


def _build_minimal_apk_bytes() -> bytes:
    import io

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", b"minimal-placeholder")
    return buf.getvalue()


def test_samples_and_meta_endpoints(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    _configure_temp_env(monkeypatch, tmp_path)
    with TestClient(app) as client:
        samples = client.get("/api/samples").json()
        assert len(samples) == 3
        assert all(s["label"] == "Sample" for s in samples)

        detail = client.get("/api/scans/sample-wedding-scam").json()
        assert detail["status"] == "done"
        assert detail["report"]["is_sample"] is True
        assert detail["report"]["score"]["band"] == "High risk"

        helpline = client.get("/api/helplines?country=IN").json()
        assert helpline["emergency_number"] == "1930"
        assert "cybercrime.gov.in" in helpline["portal_url"]

        assert len(client.get("/api/claims").json()) >= 5
        assert len(client.get("/api/lessons").json()) >= 3
        sandbox = client.get("/api/sandbox/status").json()
        assert sandbox["enabled"] is False
        assert sandbox["isolation_passed"] is False


def test_upload_scan_deletes_apk_and_exports_work(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    upload_dir = _configure_temp_env(monkeypatch, tmp_path)
    apk_bytes = _build_minimal_apk_bytes()
    with TestClient(app) as client:
        resp = client.post(
            "/api/scans?sync=true",
            files={
                "file": ("test_sample.apk", apk_bytes, "application/vnd.android.package-archive")
            },
            data={"claimed_type": "wedding_invite"},
        )
        assert resp.status_code == 202
        body = resp.json()
        scan_id = body["id"]
        assert body["status"] == "done"

        # Non-negotiable: uploaded temp APK must be deleted after scan
        remaining = list(upload_dir.glob("*"))
        assert remaining == []

        # JSON & HTML exports work
        exp_json = client.get(f"/api/scans/{scan_id}/export?format=json")
        assert exp_json.status_code == 200
        assert exp_json.json()["id"] == scan_id

        exp_html = client.get(f"/api/scans/{scan_id}/export?format=html")
        assert exp_html.status_code == 200
        assert "text/html" in exp_html.headers["content-type"]

        # Search + analytics
        listing = client.get("/api/scans?q=test_sample").json()
        assert listing["total"] == 1
        analytics = client.get("/api/analytics").json()
        assert analytics["total_scans"] == 1

        # Delete report
        assert client.delete(f"/api/scans/{scan_id}").status_code == 204
        assert client.get(f"/api/scans/{scan_id}").status_code == 404


def test_bad_upload_fails_cleanly_and_deletes_temp(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    upload_dir = _configure_temp_env(monkeypatch, tmp_path)
    with TestClient(app) as client:
        resp = client.post(
            "/api/scans?sync=true",
            files={"file": ("broken.apk", b"not-an-apk", "application/octet-stream")},
        )
        assert resp.status_code == 202
        assert resp.json()["status"] == "failed"
        assert list(upload_dir.glob("*")) == []


def test_html_export_escapes_untrusted_apk_strings() -> None:
    report = build_sample_report("sample-calculator-low", get_settings())
    report.filename = '<script>alert("xss")</script>.apk'
    report.package_name = "<img src=x onerror=alert(1)>"
    rendered = render_html_report(report)
    assert "<script>" not in rendered
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in rendered
    assert "<img src=x" not in rendered
    assert "&lt;img src=x onerror=alert(1)&gt;" in rendered


def test_wifi_mode_requires_single_use_pairing_and_supports_revoke(
    monkeypatch, tmp_path: Path
) -> None:  # type: ignore[no-untyped-def]
    _configure_temp_env(monkeypatch, tmp_path, wifi_mode=True)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/scans").status_code == 401

        pairing = client.post("/api/pairing/create")
        assert pairing.status_code == 200
        code = pairing.json()["code"]

        ex = client.post("/api/pairing/exchange", json={"code": code, "device_label": "Pixel Test"})
        assert ex.status_code == 200
        token = ex.json()["token"]
        token_id = ex.json()["token_id"]

        # Single-use: second exchange fails
        ex2 = client.post("/api/pairing/exchange", json={"code": code})
        assert ex2.status_code == 401

        # Authorized access works
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get("/api/scans", headers=headers).status_code == 200

        # Revoke immediately blocks token
        assert (
            client.post(
                "/api/pairing/revoke", json={"token_id": token_id}, headers=headers
            ).status_code
            == 200
        )
        assert client.get("/api/scans", headers=headers).status_code == 401


def test_cli_scan_minimal_apk(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    apk = tmp_path / "cli_test.apk"
    apk.write_bytes(_build_minimal_apk_bytes())
    rc = cli_main(["scan", str(apk), "--format", "json"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "cli_test.apk" in out

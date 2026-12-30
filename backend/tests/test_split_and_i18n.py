"""Tests for split-package server refusal (.apks, .xapk, .aab, renamed bundles) & i18n safety sweep."""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.analysis.explainer import contains_forbidden_safety_claim
from app.analysis.validator import ValidationError, validate_apk_file
from app.core.config import Settings
from app.db.session import init_db, reset_engines
from app.main import app

REPO_ROOT = Path(__file__).resolve().parents[2]


def _zip_bytes(entries: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    return buf.getvalue()


@pytest.mark.parametrize("bad_name", ["app.apks", "game.xapk", "release.aab", "APP.APKS"])
def test_server_rejects_split_packages_direct_and_batch(
    monkeypatch,
    tmp_path: Path,
    bad_name: str,  # type: ignore[no-untyped-def]
) -> None:
    db_path = tmp_path / "split.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("WIFI_MODE", "false")
    reset_engines()
    init_db(f"sqlite:///{db_path}")

    payload = _zip_bytes([("AndroidManifest.xml", b"x")])
    with TestClient(app) as client:
        r = client.post(
            "/api/scans?sync=true",
            files={"file": (bad_name, payload, "application/octet-stream")},
        )
        assert r.status_code == 202
        assert r.json()["status"] == "failed"
        assert "not supported, not checked" in (r.json()["error_message"] or "").lower()

        rb = client.post(
            "/api/scans/batch",
            files=[("files", (bad_name, payload, "application/octet-stream"))],
        )
        assert rb.status_code == 202


def test_renamed_split_bundle_never_gets_verdict(tmp_path: Path) -> None:
    s = Settings(upload_dir=tmp_path / "uploads", database_url=f"sqlite:///{tmp_path}/r.db")
    for entries in (
        [("AndroidManifest.xml", b"x"), ("base.apk", b"a"), ("split_config.arm64.apk", b"b")],
        [("base/manifest/AndroidManifest.xml", b"x"), ("BundleConfig.pb", b"p")],
    ):
        p = tmp_path / "renamed.apk"
        p.write_bytes(_zip_bytes(entries))
        with pytest.raises(ValidationError) as exc:
            validate_apk_file(p, "renamed.apk", s)
        assert exc.value.code == "unsupported_bundle"
        assert "not supported, not checked" in str(exc.value).lower()


def test_all_i18n_ui_strings_pass_safety_claim_filter() -> None:
    string_re = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"')
    for fname in ("en.ts", "hi.ts", "mr.ts"):
        path = REPO_ROOT / "frontend/src/i18n" / fname
        content = path.read_text(encoding="utf-8")
        for line in content.splitlines():
            for match in string_re.finditer(line):
                text = match.group(1)
                if len(text) < 4:
                    continue
                assert not contains_forbidden_safety_claim(text), (
                    f"Forbidden safety wording in {fname}: {text!r}"
                )

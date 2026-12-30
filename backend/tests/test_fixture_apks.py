"""Real upload-flow verification using inert manifest-only fixture APKs built via aapt2.

Contains ZERO executable code and ZERO malware. Fixtures live strictly inside tmp_path.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.session import init_db, reset_engines
from app.main import app


def _find_aapt2() -> Path | None:
    candidates = [
        Path(os.environ.get("ANDROID_HOME", "")) / "build-tools" / "37.0.0" / "aapt2",
        Path(os.environ.get("ANDROID_HOME", "")) / "build-tools" / "36.0.0" / "aapt2",
        Path.home() / "Android/Sdk/build-tools/37.0.0/aapt2",
        Path.home() / "Android/Sdk/build-tools/36.0.0/aapt2",
    ]
    for c in candidates:
        if c.is_file():
            return c
    which = shutil.which("aapt2")
    return Path(which) if which else None


def _find_android_jar() -> Path | None:
    candidates = [
        Path(os.environ.get("ANDROID_HOME", "")) / "platforms" / "android-37.0" / "android.jar",
        Path.home() / "Android/Sdk/platforms/android-37.0/android.jar",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def _build_inert_fixture_apk(
    tmp_path: Path,
    name: str,
    permissions: list[str],
    services: list[str] | None = None,
    extra_entries: dict[str, bytes] | None = None,
) -> Path:
    aapt2 = _find_aapt2()
    android_jar = _find_android_jar()
    if aapt2 is None or android_jar is None:
        pytest.skip("aapt2 or android.jar not available locally")

    perm_xml = "\n    ".join(f'<uses-permission android:name="{p}" />' for p in permissions)
    svc_xml = "\n        ".join(services or [])
    manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.example.inert.{name}"
    android:versionCode="1"
    android:versionName="1.0">
    {perm_xml}
    <application android:label="Inert {name}">
        {svc_xml}
    </application>
</manifest>
"""
    manifest_path = tmp_path / f"{name}_AndroidManifest.xml"
    manifest_path.write_text(manifest, encoding="utf-8")
    out_apk = tmp_path / f"{name}.apk"
    proc = subprocess.run(
        [
            str(aapt2),
            "link",
            "-o",
            str(out_apk),
            "-I",
            str(android_jar),
            "--manifest",
            str(manifest_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"aapt2 failed: {proc.stderr}"

    if extra_entries:
        with zipfile.ZipFile(out_apk, "a", compression=zipfile.ZIP_DEFLATED) as zf:
            for entry_name, data in extra_entries.items():
                zf.writestr(entry_name, data)
    return out_apk


@pytest.mark.parametrize(
    ("fixture_name", "perms", "services", "extra_entries", "expected_combo"),
    [
        (
            "smsnet",
            ["android.permission.READ_SMS", "android.permission.INTERNET"],
            None,
            None,
            "COMBO_SMS_NETWORK",
        ),
        (
            "accoverlay",
            ["android.permission.SYSTEM_ALERT_WINDOW"],
            [
                '<service android:name=".FakeAcc" android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE" android:exported="true">'
                '<intent-filter><action android:name="android.accessibilityservice.AccessibilityService" /></intent-filter></service>'
            ],
            None,
            "COMBO_ACCESSIBILITY_OVERLAY",
        ),
        (
            "accsms",
            ["android.permission.READ_SMS"],
            [
                '<service android:name=".FakeAcc" android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE" android:exported="true">'
                '<intent-filter><action android:name="android.accessibilityservice.AccessibilityService" /></intent-filter></service>'
            ],
            None,
            "COMBO_ACCESSIBILITY_SMS",
        ),
        (
            "notifsms",
            ["android.permission.INTERNET"],
            [
                '<service android:name=".FakeNotif" android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE" android:exported="true">'
                '<intent-filter><action android:name="android.service.notification.NotificationListenerService" /></intent-filter></service>'
            ],
            None,
            "COMBO_NOTIF_SMS_NET",
        ),
        (
            "installrisky",
            ["android.permission.REQUEST_INSTALL_PACKAGES", "android.permission.READ_SMS"],
            None,
            None,
            "COMBO_INSTALL_RISKY",
        ),
        (
            "hiddennet",
            ["android.permission.INTERNET"],
            None,
            {"assets/hidden.dat": b"dex\n035\x00" + b"\x00" * 64},
            "COMBO_HIDDEN_PAYLOAD_NET",
        ),
    ],
)
def test_inert_fixture_apk_critical_combo_via_upload_flow(
    monkeypatch,  # type: ignore[no-untyped-def]
    tmp_path: Path,
    fixture_name: str,
    perms: list[str],
    services: list[str] | None,
    extra_entries: dict[str, bytes] | None,
    expected_combo: str,
) -> None:
    db_path = tmp_path / "fixture.db"
    upload_dir = tmp_path / "uploads"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("WIFI_MODE", "false")
    reset_engines()
    init_db(f"sqlite:///{db_path}")

    apk_path = _build_inert_fixture_apk(tmp_path, fixture_name, perms, services, extra_entries)
    with TestClient(app) as client:
        resp = client.post(
            "/api/scans?sync=true",
            files={
                "file": (
                    f"{fixture_name}.apk",
                    apk_path.read_bytes(),
                    "application/vnd.android.package-archive",
                )
            },
        )
        assert resp.status_code == 202
        body = resp.json()
        assert body["status"] == "done"
        assert body["band"] == "High risk", f"{fixture_name} got {body['band']}"
        assert list(upload_dir.glob("*")) == []  # temp upload deleted

        detail = client.get(f"/api/scans/{body['id']}").json()
        finding_ids = {f["id"] for f in detail["report"]["findings"]}
        assert expected_combo in finding_ids, f"Expected {expected_combo} in {finding_ids}"

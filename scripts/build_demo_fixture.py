"""Build ONE inert manifest-only High risk test fixture APK into gitignored data/demo_fixture/.

Contains ZERO executable code and ZERO malware. Clearly labelled a test app for live demos.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "data" / "demo_fixture"
OUT_APK = OUT_DIR / "TEST_APP_INERT_WEDDING_FIXTURE.apk"


def find_tool(rel_name: str, env_key: str) -> Path | None:
    env_root = Path(os.environ.get(env_key, "")) if os.environ.get(env_key) else None
    candidates = [
        (env_root / rel_name) if env_root else None,
        Path.home() / "Android/Sdk" / rel_name,
    ]
    for c in candidates:
        if c and c.is_file():
            return c
    if rel_name.endswith("aapt2"):
        w = shutil.which("aapt2")
        return Path(w) if w else None
    return None


def main() -> int:
    aapt2 = find_tool("build-tools/37.0.0/aapt2", "ANDROID_HOME") or find_tool(
        "build-tools/36.0.0/aapt2", "ANDROID_HOME"
    )
    android_jar = find_tool("platforms/android-37.0/android.jar", "ANDROID_HOME")
    if aapt2 is None or android_jar is None:
        raise SystemExit("ERROR: aapt2 or android-37.0/android.jar not found under ANDROID_HOME.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT_DIR / "AndroidManifest.xml"
    manifest_path.write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.example.vigil.inert.demotest"
    android:versionCode="1"
    android:versionName="1.0-inert-test">
    <uses-permission android:name="android.permission.READ_SMS" />
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <application android:label="TEST APP (Inert Demo Fixture)">
        <service
            android:name=".InertAccPlaceholder"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"
            android:exported="false">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
        </service>
    </application>
</manifest>
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            str(aapt2),
            "link",
            "-o",
            str(OUT_APK),
            "-I",
            str(android_jar),
            "--manifest",
            str(manifest_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(f"aapt2 failed: {proc.stderr}")
    print(f"Built inert test fixture: {OUT_APK} ({OUT_APK.stat().st_size} bytes)")
    print("Note: manifest-only, ZERO executable code, gitignored under data/demo_fixture/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

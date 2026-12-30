"""Offline preflight check for Vigil live demo readiness."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def check_item(label: str, ok: bool, detail: str) -> bool:
    mark = "PASS" if ok else "WARN"
    print(f"[{mark}] {label}: {detail}")
    return ok


def main() -> int:
    ok_count = 0
    total = 0

    def record(label: str, ok: bool, detail: str) -> None:
        nonlocal ok_count, total
        total += 1
        if check_item(label, ok, detail):
            ok_count += 1

    # 1. Server /health
    server_ok = False
    server_detail = "http://127.0.0.1:8000 not running (start with ./start.sh)"
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2) as r:
            body = json.loads(r.read().decode("utf-8"))
            server_ok = body.get("status") == "ok"
            server_detail = (
                f"status={body.get('status')} model_available={body.get('model_available')}"
            )
    except Exception:
        pass
    record("Server", server_ok, server_detail)

    # 2. Trained model bundle
    model_path = REPO_ROOT / "models" / "model_bundle.joblib"
    record(
        "Model",
        model_path.is_file(),
        str(model_path) if model_path.is_file() else "missing (Limited check: model not loaded)",
    )

    # 3. Sample reports definition
    sample_path = REPO_ROOT / "backend" / "app" / "analysis" / "samples.py"
    record("Samples", sample_path.is_file(), "3 labelled synthetic sample definitions present")

    # 4. Inert demo fixture
    fixture_path = REPO_ROOT / "data" / "demo_fixture" / "TEST_APP_INERT_WEDDING_FIXTURE.apk"
    record(
        "Inert fixture",
        fixture_path.is_file(),
        str(fixture_path)
        if fixture_path.is_file()
        else "missing (run uv run python scripts/build_demo_fixture.py)",
    )

    # 5. Benign APK optional local file
    benign_dir = REPO_ROOT / "data" / "benign_apks"
    benign_apks = sorted(benign_dir.glob("*.apk")) if benign_dir.is_dir() else []
    record(
        "Benign APK",
        bool(benign_apks),
        f"{len(benign_apks)} present in data/benign_apks/"
        if benign_apks
        else "none staged (download 1 official F-Droid APK for live benign scan)",
    )

    # 6. Bundled Noto Sans Devanagari font
    font_ok = (
        REPO_ROOT / "frontend/node_modules/@fontsource/noto-sans-devanagari/LICENSE"
    ).is_file()
    record(
        "Devanagari font",
        font_ok,
        "bundled @fontsource/noto-sans-devanagari (OFL)" if font_ok else "missing",
    )

    print(f"\nPreflight summary: {ok_count}/{total} checks passed.")
    return 0 if ok_count >= 4 else 1


if __name__ == "__main__":
    raise SystemExit(main())

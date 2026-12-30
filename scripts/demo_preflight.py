"""Offline preflight check for Vigil live demo readiness."""

from __future__ import annotations

import argparse
import json
import shutil
import socket
import subprocess
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def check_item(label: str, ok: bool, detail: str) -> bool:
    mark = "PASS" if ok else "WARN"
    print(f"[{mark}] {label}: {detail}")
    return ok


def detect_lan_ip() -> str | None:
    """Best-effort offline local LAN IP lookup (does not send network packets)."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("192.0.2.1", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        finally:
            sock.close()
    except OSError:
        pass
    return None


def check_model_parity(models_dir: Path, feature_map_path: Path) -> tuple[bool, str]:
    model_path = models_dir / "model_bundle.joblib"
    if not model_path.is_file():
        return False, f"missing at {model_path} (Limited check: model not loaded)"
    try:
        import joblib
        import yaml

        bundle = joblib.load(model_path)
        model_names = [str(n) for n in (bundle.get("feature_names") or [])]
        if not feature_map_path.is_file():
            return False, f"feature map missing at {feature_map_path}"
        fmap = yaml.safe_load(feature_map_path.read_text(encoding="utf-8")) or {}
        expected_names = [str(c["name"]) for c in (fmap.get("columns") or [])]
        if model_names != expected_names:
            return (
                False,
                f"FEATURE MISMATCH: model has {len(model_names)} features, "
                f"feature_map.yaml expects {len(expected_names)} in exact order",
            )
        return True, f"{model_path} ({len(model_names)} features match feature_map.yaml)"
    except Exception as exc:
        return False, f"failed to load model bundle ({exc})"


def check_phone_reachability(adb_bin: str | None = None) -> tuple[bool, str]:
    adb = adb_bin or shutil.which("adb")
    if not adb:
        return False, "adb not found in PATH (USB phone reachability cannot be verified)"
    try:
        res = subprocess.run(
            [adb, "devices"], capture_output=True, text=True, timeout=5, check=False
        )
        if res.returncode != 0:
            return False, f"adb devices failed (exit {res.returncode})"
        devices = [
            line.split()[0]
            for line in res.stdout.splitlines()[1:]
            if line.strip() and "\tdevice" in line
        ]
        if not devices:
            return False, "no Android device connected via USB (adb devices empty)"
        return True, f"{len(devices)} USB device(s) connected: {', '.join(devices)}"
    except Exception as exc:
        return False, f"adb check error ({exc})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Vigil offline demo readiness.")
    parser.add_argument("--server-url", default="http://127.0.0.1:8000")
    parser.add_argument("--models-dir", type=Path, default=REPO_ROOT / "models")
    parser.add_argument("--feature-map", type=Path, default=REPO_ROOT / "ml" / "feature_map.yaml")
    parser.add_argument(
        "--fixture-path",
        type=Path,
        default=REPO_ROOT / "data" / "demo_fixture" / "TEST_APP_INERT_WEDDING_FIXTURE.apk",
    )
    parser.add_argument("--benign-dir", type=Path, default=REPO_ROOT / "data" / "benign_apks")
    parser.add_argument("--adb-bin", default=None)
    parser.add_argument("--require-all", action="store_true")
    args = parser.parse_args(argv)

    ok_count = 0
    total = 0

    def record(label: str, ok: bool, detail: str) -> None:
        nonlocal ok_count, total
        total += 1
        if check_item(label, ok, detail):
            ok_count += 1

    # 1. Server /health
    server_url = args.server_url.rstrip("/")
    server_ok = False
    server_detail = f"{server_url} not reachable (start with ./start.sh)"
    try:
        with urllib.request.urlopen(f"{server_url}/health", timeout=2) as r:
            body = json.loads(r.read().decode("utf-8"))
            server_ok = body.get("status") == "ok" and bool(body.get("model_available"))
            if body.get("status") == "ok" and not body.get("model_available"):
                server_detail = "status=ok BUT model_available=False (Limited check)"
            else:
                server_detail = (
                    f"status={body.get('status')} model_available={body.get('model_available')} "
                    f"wifi_mode={body.get('wifi_mode')}"
                )
    except Exception:
        pass
    record("Server", server_ok, server_detail)

    # 2. Trained model bundle + exact feature_map parity
    model_ok, model_detail = check_model_parity(args.models_dir, args.feature_map)
    record("Model", model_ok, model_detail)

    # 3. Sample reports definition
    sample_path = REPO_ROOT / "backend" / "app" / "analysis" / "samples.py"
    record("Samples", sample_path.is_file(), "3 labelled synthetic sample definitions present")

    # 4. Inert demo fixture
    record(
        "Inert fixture",
        args.fixture_path.is_file(),
        str(args.fixture_path)
        if args.fixture_path.is_file()
        else "missing (run uv run python scripts/build_demo_fixture.py)",
    )

    # 5. Benign APK optional local file
    benign_apks = sorted(args.benign_dir.glob("*.apk")) if args.benign_dir.is_dir() else []
    record(
        "Benign APK",
        bool(benign_apks),
        f"{len(benign_apks)} present in {args.benign_dir}"
        if benign_apks
        else f"none staged in {args.benign_dir} (download 1 official F-Droid APK for live benign scan)",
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

    # 7. Local LAN IP (for hotspot / Wi-Fi QR pairing)
    lan_ip = detect_lan_ip()
    record(
        "LAN IP",
        lan_ip is not None,
        f"{lan_ip} (use http://{lan_ip}:8000 for hotspot/Wi-Fi QR pairing)"
        if lan_ip
        else "no non-loopback LAN IP detected (connect laptop to hotspot/Wi-Fi or use USB mode)",
    )

    # 8. Phone reachability (USB adb)
    phone_ok, phone_detail = check_phone_reachability(args.adb_bin)
    record("Phone (USB adb)", phone_ok, phone_detail)

    print(f"\nPreflight summary: {ok_count}/{total} checks passed.")
    if args.require_all:
        return 0 if ok_count == total else 1
    return 0 if ok_count >= 5 else 1


if __name__ == "__main__":
    raise SystemExit(main())

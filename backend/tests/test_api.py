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
        assert all(s["label"] == "Sample result, not a live analysis" for s in samples)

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


def _build_minimal_axml(package_name: str, permission_name: str) -> bytes:
    """Build a minimal valid Android binary XML (AXML) manifest with package & uses-permission."""
    import struct

    strings = [
        "name",
        "android",
        "http://schemas.android.com/apk/res/android",
        "manifest",
        "package",
        package_name,
        "uses-permission",
        permission_name,
        "application",
    ]
    # Encode UTF-16LE string pool with UTF-16 flag (0)
    offsets: list[int] = []
    blob = bytearray()
    for s in strings:
        offsets.append(len(blob))
        enc = s.encode("utf-16le")
        blob += struct.pack("<H", len(s)) + enc + b"\x00\x00"
    while len(blob) % 4 != 0:
        blob += b"\x00"

    sp_header_size = 28
    strings_start = sp_header_size + 4 * len(strings)
    sp_size = strings_start + len(blob)
    string_pool = struct.pack(
        "<HHIIIIII",
        0x0001,  # RES_STRING_POOL_TYPE
        sp_header_size,
        sp_size,
        len(strings),
        0,  # styleCount
        0,  # flags (UTF-16)
        strings_start,
        0,  # stylesStart
    )
    string_pool += b"".join(struct.pack("<I", o) for o in offsets) + bytes(blob)

    # Resource ID map: index 0 ("name") -> android.R.attr.name (0x01010003)
    res_map = struct.pack("<HHII", 0x0180, 8, 12, 0x01010003)

    NO_INDEX = 0xFFFFFFFF

    def start_ns() -> bytes:
        return struct.pack("<HHIIIII", 0x0100, 16, 24, 1, NO_INDEX, 1, 2)

    def end_ns() -> bytes:
        return struct.pack("<HHIIIII", 0x0101, 16, 24, 9, NO_INDEX, 1, 2)

    def start_elem(name_idx: int, attrs: list[tuple[int, int, int, int, int]], line: int) -> bytes:
        # attr: (ns_idx, name_idx, raw_str_idx, value_type, value_data)
        attr_bytes = b"".join(
            struct.pack("<IIIHBBI", ns, nm, raw, 8, 0, vtype, vdata)
            for (ns, nm, raw, vtype, vdata) in attrs
        )
        size = 36 + len(attr_bytes)
        header = struct.pack(
            "<HHIIIIIHHHHHH",
            0x0102,  # RES_XML_START_ELEMENT_TYPE
            16,
            size,
            line,
            NO_INDEX,
            NO_INDEX,
            name_idx,
            0x0014,  # attributeStart (20 bytes from attributeStart field)
            0x0014,  # attributeSize (20 bytes per ResXMLTree_attribute)
            len(attrs),
            0,  # idIndex
            0,  # classIndex
            0,  # styleIndex
        )
        return header + attr_bytes

    def end_elem(name_idx: int, line: int) -> bytes:
        return struct.pack("<HHIIIII", 0x0103, 16, 24, line, NO_INDEX, NO_INDEX, name_idx)

    # TYPE_STRING = 0x03
    body = bytearray()
    body += string_pool
    body += res_map
    body += start_ns()
    body += start_elem(3, [(NO_INDEX, 4, 5, 0x03, 5)], line=2)
    body += start_elem(6, [(2, 0, 7, 0x03, 7)], line=3)
    body += end_elem(6, line=3)
    body += start_elem(8, [], line=4)
    body += end_elem(8, line=4)
    body += end_elem(3, line=5)
    body += end_ns()

    return struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + bytes(body)


def _build_minimal_dex() -> bytes:
    """Build a minimal valid Dalvik DEX 035 header with valid SHA-1 signature and Adler-32 checksum."""
    import hashlib
    import struct
    import zlib

    header_size = 0x70
    file_size = header_size
    buf = bytearray(file_size)
    buf[0:8] = b"dex\n035\x00"
    struct.pack_into("<I", buf, 32, file_size)
    struct.pack_into("<I", buf, 36, header_size)
    struct.pack_into("<I", buf, 40, 0x12345678)  # ENDIAN_CONSTANT
    # map_off = 0, string/type/proto/field/method/class/data all 0
    sha1 = hashlib.sha1(bytes(buf[32:])).digest()
    buf[12:32] = sha1
    checksum = zlib.adler32(bytes(buf[12:])) & 0xFFFFFFFF
    struct.pack_into("<I", buf, 8, checksum)
    return bytes(buf)


def _build_valid_binary_apk_bytes(
    package_name: str = "com.example.vigiltest",
    permission_name: str = "android.permission.INTERNET",
) -> bytes:
    import io

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", _build_minimal_axml(package_name, permission_name))
        zf.writestr("classes.dex", _build_minimal_dex())
    return buf.getvalue()


def test_real_binary_apk_exercises_androguard_extraction(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    import importlib.util

    upload_dir = _configure_temp_env(monkeypatch, tmp_path)
    apk_bytes = _build_valid_binary_apk_bytes()
    with TestClient(app) as client:
        resp = client.post(
            "/api/scans?sync=true",
            files={
                "file": (
                    "minimal_binary.apk",
                    apk_bytes,
                    "application/vnd.android.package-archive",
                )
            },
            data={"claimed_type": "other"},
        )
        assert resp.status_code == 202
        body = resp.json()
        assert body["status"] == "done"
        assert list(upload_dir.glob("*")) == []

        detail = client.get(f"/api/scans/{body['id']}").json()
        report = detail["report"]
        assert report["validation"]["dex_count"] == 1
        assert report["validation"]["has_manifest"] is True
        if importlib.util.find_spec("androguard") is not None:
            assert report["extractor_used"] == "androguard"
            assert report["package_name"] == "com.example.vigiltest"
            assert "android.permission.INTERNET" in report["permissions"]


def test_cli_scan_minimal_apk(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    apk = tmp_path / "cli_test.apk"
    apk.write_bytes(_build_minimal_apk_bytes())
    rc = cli_main(["scan", str(apk), "--format", "json"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "cli_test.apk" in out

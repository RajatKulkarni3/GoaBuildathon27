"""Targeted tests achieving 100% branch coverage on validator.py, security.py, and claims.py."""

from __future__ import annotations

import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from sqlmodel import Session

from app.analysis.claims import check_promise_vs_capabilities, detect_claim_from_message
from app.analysis.validator import ValidationError, _is_unsafe_zip_path, validate_apk_file
from app.core.config import Settings
from app.core.security import (
    _PAIRING_ATTEMPTS,
    PAIRING_RATE_LIMIT_MAX,
    check_pairing_rate_limit,
    create_pairing_code,
    exchange_pairing_code,
    require_wifi_auth,
    reset_pairing_rate_limit,
)
from app.db.session import get_engine, init_db, reset_engines


def _make_apk(path: Path, entries: list[tuple[str, bytes]]) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    return path


def _settings(tmp_path: Path, **kw: object) -> Settings:
    return Settings(
        max_upload_mb=kw.get("max_upload_mb", 5),  # type: ignore[arg-type]
        max_uncompressed_mb=kw.get("max_uncompressed_mb", 20),  # type: ignore[arg-type]
        max_zip_entries=kw.get("max_zip_entries", 50),  # type: ignore[arg-type]
        max_compression_ratio=kw.get("max_compression_ratio", 10.0),  # type: ignore[arg-type]
        upload_dir=tmp_path / "uploads",
        database_url=f"sqlite:///{tmp_path}/t.db",
    )


def test_claims_100_percent_branches() -> None:
    assert detect_claim_from_message(None) is None
    assert detect_claim_from_message("   ") is None
    assert detect_claim_from_message("ordinary chat hello") is None
    # Auto-detect hint switches claimed_type from not_sure -> electricity_bill
    res = check_promise_vs_capabilities(
        [], claimed_type="not_sure", pasted_message="electricity bill due"
    )
    assert res.claimed_type == "electricity_bill"
    assert res.message_hint_detected == "Electricity or utility bill"
    # Duplicate finding IDs are deduplicated inside contradictions loop
    from app.analysis.schemas import Finding

    f = Finding(
        id="PERM_READ_SMS",
        title="SMS",
        plain_reason="OTP",
        what_it_means="OTP",
        severity="high",
        points=20,
        category="sms",
    )
    res_dup = check_promise_vs_capabilities([f, f], claimed_type="wedding_invite")
    assert len(res_dup.contradictions) == 1


def test_security_100_percent_branches(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    reset_pairing_rate_limit()
    # Prune stale timestamp branch in sliding window
    _PAIRING_ATTEMPTS["ip-test"].append(0.0)
    check_pairing_rate_limit("ip-test")
    assert len(_PAIRING_ATTEMPTS["ip-test"]) == 1
    for _ in range(PAIRING_RATE_LIMIT_MAX - 1):
        check_pairing_rate_limit("ip-test")
    with pytest.raises(HTTPException) as exc_rl:
        check_pairing_rate_limit("ip-test")
    assert exc_rl.value.status_code == 429

    # Naive expires_at branch (SQLite strips tzinfo on reload)
    db_url = f"sqlite:///{tmp_path}/sec_branch.db"
    reset_engines()
    init_db(db_url)
    with Session(get_engine(db_url)) as session:
        code, _ = create_pairing_code(session, ttl_seconds=60)
        token, _ = exchange_pairing_code(session, code, device_label="   ")
        assert len(token) > 10

        # Defensive naive expires_at branch tested with mocked record
        fake_naive = SimpleNamespace(
            used=False,
            used_at=None,
            expires_at=(datetime.now(UTC) + timedelta(minutes=5)).replace(tzinfo=None),
        )
        fake_session = SimpleNamespace(
            exec=lambda _stmt: SimpleNamespace(first=lambda: fake_naive),
            add=lambda _obj: None,
            commit=lambda: None,
            refresh=lambda obj: setattr(obj, "id", "tok-mock"),
        )
        tok2, tid2 = exchange_pairing_code(fake_session, "any-code", device_label="   ")  # type: ignore[arg-type]
        assert len(tok2) > 10 and tid2 == "tok-mock"

        # Empty Bearer token rejected (401)
        monkeypatch.setenv("WIFI_MODE", "true")
        fake_req = SimpleNamespace(headers={"Authorization": "Bearer    "})
        with pytest.raises(HTTPException) as exc_empty:
            require_wifi_auth(fake_req, session)  # type: ignore[arg-type]
        assert exc_empty.value.status_code == 401

        # Wi-Fi mode off is a no-op
        monkeypatch.setenv("WIFI_MODE", "false")
        require_wifi_auth(SimpleNamespace(headers={}), session)  # type: ignore[arg-type]


def test_validator_100_percent_branches(tmp_path: Path) -> None:
    assert _is_unsafe_zip_path("bad\x00name") is True
    assert _is_unsafe_zip_path("assets/ok.txt") is False

    # Valid APK containing directory entry and native lib (.so)
    apk = _make_apk(
        tmp_path / "full.apk",
        [
            ("AndroidManifest.xml", b"manifest"),
            ("classes.dex", b"dex\n035\x00"),
            ("lib/", b""),
            ("lib/arm64-v8a/libfoo.so", b"ELF"),
        ],
    )
    info = validate_apk_file(apk, "full.apk", _settings(tmp_path))
    assert info.native_lib_count == 1
    assert info.dex_count == 1

    # Negative file_size / compress_size -> corrupt_metadata
    s = _settings(tmp_path)
    fake_info_neg = SimpleNamespace(
        filename="AndroidManifest.xml",
        flag_bits=0,
        file_size=-1,
        compress_size=0,
        is_dir=lambda: False,
    )
    with patch("zipfile.ZipFile") as mock_zf:
        mock_zf.return_value.__enter__.return_value.infolist.return_value = [fake_info_neg]
        with pytest.raises(ValidationError) as exc_neg:
            validate_apk_file(apk, "full.apk", s)
        assert exc_neg.value.code == "corrupt_metadata"

    # compress_size == 0 with file_size > 1 MB -> zip_bomb
    fake_info_zero = SimpleNamespace(
        filename="assets/big.bin",
        flag_bits=0,
        file_size=2_000_000,
        compress_size=0,
        is_dir=lambda: False,
    )
    with patch("zipfile.ZipFile") as mock_zf:
        mock_zf.return_value.__enter__.return_value.infolist.return_value = [fake_info_zero]
        with pytest.raises(ValidationError) as exc_zero:
            validate_apk_file(apk, "full.apk", s)
        assert exc_zero.value.code == "zip_bomb"

    # Per-entry declared ratio > max_compression_ratio -> zip_bomb
    fake_info_ratio = SimpleNamespace(
        filename="assets/big.bin",
        flag_bits=0,
        file_size=2_000_000,
        compress_size=100,
        is_dir=lambda: False,
    )
    with patch("zipfile.ZipFile") as mock_zf:
        mock_zf.return_value.__enter__.return_value.infolist.return_value = [fake_info_ratio]
        with pytest.raises(ValidationError) as exc_r:
            validate_apk_file(apk, "full.apk", s)
        assert exc_r.value.code == "zip_bomb"

    # Streamed actual decompressed bytes exceeding max_uncompressed_bytes (spoofed header size)
    spoof_apk = _make_apk(
        tmp_path / "spoof.apk",
        [("AndroidManifest.xml", b"x"), ("assets/real.bin", b"A" * (2 * 1024 * 1024))],
    )
    with pytest.raises(ValidationError) as exc_sp:
        validate_apk_file(spoof_apk, "spoof.apk", _settings(tmp_path, max_uncompressed_mb=1))
    assert exc_sp.value.code == "zip_bomb"

    # Streamed actual ratio exceeding max_compression_ratio while under max_uncompressed_bytes
    class FakeStream:
        def __init__(self, data: bytes) -> None:
            self._data = data
            self._sent = False

        def __enter__(self) -> FakeStream:
            return self

        def __exit__(self, *args: object) -> None:
            pass

        def read(self, _n: int) -> bytes:
            if self._sent:
                return b""
            self._sent = True
            return self._data

    fake_manifest = SimpleNamespace(
        filename="AndroidManifest.xml",
        flag_bits=0,
        file_size=8,
        compress_size=8,
        is_dir=lambda: False,
    )
    fake_spoof_ratio = SimpleNamespace(
        filename="assets/spoof.bin",
        flag_bits=0,
        file_size=100,  # spoofed small header!
        compress_size=100,
        is_dir=lambda: False,
    )
    with patch("zipfile.ZipFile") as mock_zf:
        zf_inst = mock_zf.return_value.__enter__.return_value
        zf_inst.infolist.return_value = [fake_manifest, fake_spoof_ratio]
        zf_inst.open.side_effect = [FakeStream(b"manifest"), FakeStream(b"Z" * 1_200_000)]
        with pytest.raises(ValidationError) as exc_sr:
            validate_apk_file(
                apk,
                "full.apk",
                _settings(tmp_path, max_uncompressed_mb=10, max_compression_ratio=5.0),
            )
        assert exc_sr.value.code in {"zip_bomb", "zip_header_mismatch"}

    # Overall file ratio check (> max_compression_ratio & uncompressed > 10 MB)
    fake_big = SimpleNamespace(
        filename="assets/big.bin",
        flag_bits=0,
        file_size=11_000_000,
        compress_size=1_500_000,  # per-entry ratio 7.3 < 10, but overall ratio against tiny apk > 10!
        is_dir=lambda: False,
    )
    with patch("zipfile.ZipFile") as mock_zf:
        zf_inst = mock_zf.return_value.__enter__.return_value
        zf_inst.infolist.return_value = [fake_manifest, fake_big]
        zf_inst.open.side_effect = [FakeStream(b"manifest"), FakeStream(b"x")]
        with pytest.raises(ValidationError) as exc_ov:
            validate_apk_file(
                apk,
                "full.apk",
                _settings(tmp_path, max_uncompressed_mb=50, max_compression_ratio=10.0),
            )
        assert exc_ov.value.code in {"zip_bomb", "zip_header_mismatch"}

    # Streamed actual bytes exceeding max_uncompressed_bytes (spoofed small header)
    with patch("zipfile.ZipFile") as mock_zf:
        zf_inst = mock_zf.return_value.__enter__.return_value
        zf_inst.infolist.return_value = [fake_manifest, fake_spoof_ratio]
        zf_inst.open.side_effect = [FakeStream(b"manifest"), FakeStream(b"Z" * 2_000_000)]
        with pytest.raises(ValidationError) as exc_act:
            validate_apk_file(
                apk,
                "full.apk",
                _settings(tmp_path, max_uncompressed_mb=1, max_compression_ratio=100.0),
            )
        assert exc_act.value.code in {"zip_bomb", "zip_header_mismatch"}

    # Branch 164->170: compress_size == 0 and file_size <= 1 MB (passes cleanly)
    # Branch 205->191: entry_actual > 1 MB with safe actual_ratio <= max_compression_ratio
    fake_zero_small = SimpleNamespace(
        filename="assets/empty.txt",
        flag_bits=0,
        file_size=0,
        compress_size=0,
        is_dir=lambda: False,
    )
    fake_safe_large = SimpleNamespace(
        filename="assets/large_ok.bin",
        flag_bits=0,
        file_size=1_200_000,
        compress_size=1_200_000,
        is_dir=lambda: False,
    )
    with patch("zipfile.ZipFile") as mock_zf:
        zf_inst = mock_zf.return_value.__enter__.return_value
        zf_inst.infolist.return_value = [fake_manifest, fake_zero_small, fake_safe_large]
        zf_inst.open.side_effect = [
            FakeStream(b"manifest"),
            FakeStream(b""),
            FakeStream(b"A" * 1_200_000),
        ]
        res_ok = validate_apk_file(
            apk,
            "full.apk",
            _settings(tmp_path, max_uncompressed_mb=10, max_compression_ratio=10.0),
        )
        assert res_ok.entry_count == 3

"""Security and validation tests for APK uploads."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from app.analysis.validator import ValidationError, validate_apk_file
from app.core.config import Settings


def _settings(tmp_path: Path, **overrides: object) -> Settings:
    defaults = {
        "max_upload_mb": 1,
        "max_uncompressed_mb": 2,
        "max_zip_entries": 20,
        "max_compression_ratio": 10.0,
        "upload_dir": tmp_path / "uploads",
        "database_url": f"sqlite:///{tmp_path}/test.db",
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


def _make_apk(
    path: Path, entries: dict[str, bytes], compression: int = zipfile.ZIP_DEFLATED
) -> Path:
    with zipfile.ZipFile(path, "w", compression=compression) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return path


def test_valid_minimal_apk(tmp_path: Path) -> None:
    apk = _make_apk(
        tmp_path / "ok.apk",
        {"AndroidManifest.xml": b"fake-xml", "classes.dex": b"dex\n035\x00data"},
    )
    info = validate_apk_file(apk, "ok.apk", _settings(tmp_path))
    assert info.has_manifest is True
    assert info.dex_count == 1
    assert len(info.sha256) == 64


def test_rejects_empty_file(tmp_path: Path) -> None:
    p = tmp_path / "empty.apk"
    p.write_bytes(b"")
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "empty.apk", _settings(tmp_path))
    assert exc.value.code == "empty_file"


def test_rejects_oversized_file(tmp_path: Path) -> None:
    p = tmp_path / "big.apk"
    p.write_bytes(b"PK\x03\x04" + b"\x00" * (1024 * 1024 + 10))
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "big.apk", _settings(tmp_path))
    assert exc.value.code == "file_too_large"


def test_rejects_non_apk_extension(tmp_path: Path) -> None:
    p = _make_apk(tmp_path / "doc.pdf", {"AndroidManifest.xml": b"x"})
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "doc.pdf", _settings(tmp_path))
    assert exc.value.code == "invalid_extension"


def test_rejects_bad_magic_bytes(tmp_path: Path) -> None:
    p = tmp_path / "fake.apk"
    p.write_bytes(b"not a zip archive at all")
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "fake.apk", _settings(tmp_path))
    assert exc.value.code == "invalid_magic"


def test_rejects_corrupt_zip(tmp_path: Path) -> None:
    p = tmp_path / "corrupt.apk"
    p.write_bytes(b"PK\x03\x04corrupted-garbage-bytes")
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "corrupt.apk", _settings(tmp_path))
    assert exc.value.code == "corrupt_zip"


def test_rejects_zip_without_manifest(tmp_path: Path) -> None:
    p = _make_apk(tmp_path / "plain.apk", {"hello.txt": b"hi"})
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "plain.apk", _settings(tmp_path))
    assert exc.value.code == "missing_manifest"


def test_rejects_path_traversal_entry(tmp_path: Path) -> None:
    p = _make_apk(
        tmp_path / "trav.apk",
        {"AndroidManifest.xml": b"x", "../../etc/evil": b"bad"},
    )
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "trav.apk", _settings(tmp_path))
    assert exc.value.code == "path_traversal"


def test_rejects_zip_bomb_ratio(tmp_path: Path) -> None:
    # 2.5 MB of zeros compresses to a few KB -> triggers uncompressed & ratio guard
    p = _make_apk(
        tmp_path / "bomb.apk",
        {"AndroidManifest.xml": b"x", "assets/zeros.bin": b"\x00" * (3 * 1024 * 1024)},
    )
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "bomb.apk", _settings(tmp_path))
    assert exc.value.code == "zip_bomb"


def test_rejects_too_many_entries(tmp_path: Path) -> None:
    entries = {"AndroidManifest.xml": b"x"}
    for i in range(25):
        entries[f"res/f{i}.txt"] = b"a"
    p = _make_apk(tmp_path / "many.apk", entries)
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(p, "many.apk", _settings(tmp_path))
    assert exc.value.code == "too_many_entries"


def test_rejects_forged_zip_header_size(tmp_path: Path) -> None:
    """Tampering with central-directory/local uncompressed size must be caught by streaming check."""
    import struct

    apk = _make_apk(
        tmp_path / "forged.apk",
        {"AndroidManifest.xml": b"x", "assets/payload.bin": b"A" * 4096},
        compression=zipfile.ZIP_DEFLATED,
    )
    raw = bytearray(apk.read_bytes())
    # Patch uncompressed file_size (offset +22 in local header, +24 in central dir) for payload.bin
    local_idx = raw.find(b"PK\x03\x04", 1)
    assert local_idx > 0
    struct.pack_into("<I", raw, local_idx + 22, 8)
    cd_idx = raw.find(b"PK\x01\x02", raw.find(b"assets/payload.bin") - 46)
    if cd_idx == -1:
        # Second central directory record belongs to assets/payload.bin
        first_cd = raw.find(b"PK\x01\x02")
        cd_idx = raw.find(b"PK\x01\x02", first_cd + 4)
    assert cd_idx > 0
    struct.pack_into("<I", raw, cd_idx + 24, 8)

    tampered = tmp_path / "tampered.apk"
    tampered.write_bytes(bytes(raw))
    with pytest.raises(ValidationError) as exc:
        validate_apk_file(tampered, "tampered.apk", _settings(tmp_path))
    assert exc.value.code in {"zip_header_mismatch", "corrupt_zip", "zip_bomb"}

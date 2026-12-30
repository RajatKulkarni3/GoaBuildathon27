"""Strict APK upload validator defending against corrupt files, ZIP bombs, and path traversal."""

from __future__ import annotations

import hashlib
import os
import posixpath
import zipfile
from pathlib import Path

from app.analysis.schemas import ValidationInfo
from app.core.config import Settings

ZIP_MAGIC_PREFIXES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


class ValidationError(ValueError):
    """Raised when an uploaded file fails safety or APK structure validation."""

    def __init__(self, message: str, code: str = "invalid_apk") -> None:
        super().__init__(message)
        self.code = code


def compute_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_unsafe_zip_path(name: str) -> bool:
    if "\x00" in name:
        return True
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or normalized.startswith("~"):
        return True
    if len(normalized) >= 2 and normalized[1] == ":":
        return True
    parts = posixpath.normpath(normalized).split("/")
    return ".." in parts or normalized.startswith("../")


def validate_apk_file(path: Path, filename: str, settings: Settings) -> ValidationInfo:
    """Validate file size, magic bytes, ZIP safety limits, and minimal APK entries.

    Never extracts archive contents to disk.
    """
    if not path.is_file():
        raise ValidationError(
            "The uploaded file could not be read. Please try again.", "missing_file"
        )

    file_size = path.stat().st_size
    if file_size <= 0:
        raise ValidationError(
            "This file is empty. Please choose an Android app (.apk) file.", "empty_file"
        )

    if file_size > settings.max_upload_bytes:
        raise ValidationError(
            f"This file is larger than the {settings.max_upload_mb} MB limit. "
            "No file was installed or opened.",
            "file_too_large",
        )

    safe_ext = os.path.splitext(filename.lower())[1]
    if safe_ext in {".apks", ".xapk", ".aab"}:
        raise ValidationError(
            "Not supported, not checked: split app bundles (.apks, .xapk, .aab) are not supported yet. "
            "Please upload a single standard .apk file.",
            "unsupported_bundle",
        )
    if safe_ext and safe_ext != ".apk":
        raise ValidationError(
            "This does not look like an Android app (.apk) file. Please choose a .apk file.",
            "invalid_extension",
        )

    with path.open("rb") as handle:
        magic = handle.read(4)
    if not any(magic.startswith(prefix) for prefix in ZIP_MAGIC_PREFIXES):
        raise ValidationError(
            "This file is not a valid Android app package (missing ZIP header). "
            "Nothing was opened or installed.",
            "invalid_magic",
        )

    try:
        # Guard against NUL bytes in raw ZIP central directory filenames
        # (Python's zipfile truncates at \x00 on read; bounded tail read avoids buffering 100 MB in RAM).
        with path.open("rb") as fh:
            tail_len = min(file_size, 8 * 1024 * 1024)
            fh.seek(file_size - tail_len)
            raw_tail = fh.read(tail_len)
        pos = 0
        while True:
            idx = raw_tail.find(b"PK\x01\x02", pos)
            if idx == -1 or idx + 46 > len(raw_tail):
                break
            fname_len = int.from_bytes(raw_tail[idx + 28 : idx + 30], "little")
            raw_fname = raw_tail[idx + 46 : idx + 46 + fname_len]
            if b"\x00" in raw_fname:
                raise ValidationError(
                    "This file contains unsafe folder paths and was stopped for safety.",
                    "path_traversal",
                )
            pos = idx + 46 + fname_len

        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            entry_count = len(infos)
            if entry_count == 0:
                raise ValidationError(
                    "This archive is empty and cannot be an Android app.", "empty_zip"
                )
            if entry_count > settings.max_zip_entries:
                raise ValidationError(
                    f"This file contains too many inner files ({entry_count} > {settings.max_zip_entries}) "
                    "and was stopped for safety.",
                    "too_many_entries",
                )

            uncompressed_total = 0
            actual_uncompressed_total = 0
            has_manifest = False
            dex_count = 0
            native_lib_count = 0
            seen_names: set[str] = set()
            chunk_size = 64 * 1024

            for info in infos:
                # Inspect raw entry filename bytes (defeats parsers that truncate at NUL)
                if _is_unsafe_zip_path(info.filename):
                    raise ValidationError(
                        "This file contains unsafe folder paths and was stopped for safety.",
                        "path_traversal",
                    )
                if info.filename in seen_names:
                    raise ValidationError(
                        "This file contains duplicate inner entries and was stopped for safety.",
                        "duplicate_entry",
                    )
                seen_names.add(info.filename)
                if info.flag_bits & 0x1:
                    raise ValidationError(
                        "This file contains password-protected inner entries that cannot be inspected safely.",
                        "encrypted_entry",
                    )
                if info.file_size < 0 or info.compress_size < 0:
                    raise ValidationError(
                        "This file has corrupt size metadata and could not be checked.",
                        "corrupt_metadata",
                    )
                uncompressed_total += info.file_size
                if uncompressed_total > settings.max_uncompressed_bytes:
                    raise ValidationError(
                        f"This file expands beyond the {settings.max_uncompressed_mb} MB safety limit "
                        "(possible ZIP bomb) and was stopped.",
                        "zip_bomb",
                    )
                if info.compress_size > 0:
                    entry_ratio = info.file_size / info.compress_size
                    if entry_ratio > settings.max_compression_ratio and info.file_size > 1_048_576:
                        raise ValidationError(
                            "This file has an unusually extreme compression ratio (possible ZIP bomb) "
                            "and was stopped for safety.",
                            "zip_bomb",
                        )
                elif info.file_size > 1_048_576:
                    raise ValidationError(
                        "This file has suspicious compression metadata and was stopped for safety.",
                        "zip_bomb",
                    )

                lower_name = info.filename.lower()
                if lower_name == "androidmanifest.xml":
                    has_manifest = True
                elif lower_name.endswith(".dex") and "/" not in lower_name:
                    dex_count += 1
                elif lower_name.startswith("lib/") and lower_name.endswith(".so"):
                    native_lib_count += 1

            # Detect renamed split-APK bundles (.apks / .xapk / .aab renamed to .apk) before returning any verdict
            lower_entries = {info.filename.lower() for info in infos}
            has_split_bundle_marker = (
                "base/manifest/androidmanifest.xml" in lower_entries
                or "bundleconfig.pb" in lower_entries
                or (
                    "base.apk" in lower_entries
                    and any(n.endswith(".apk") and n != "base.apk" for n in lower_entries)
                )
            )
            if has_split_bundle_marker:
                raise ValidationError(
                    "Not supported, not checked: this file is a split app bundle (.apks/.xapk/.aab), "
                    "not a single standalone .apk.",
                    "unsupported_bundle",
                )

            # Verify archive central directory/CRC integrity lightly and guard against false declared sizes

            if not has_manifest:
                raise ValidationError(
                    "This file is a ZIP archive, not an Android app (AndroidManifest.xml is missing).",
                    "missing_manifest",
                )

            # Bounded streaming decompression check (never trusts central-directory headers alone,
            # never extracts to disk, and triggers Python ZipExtFile CRC-32 verification at EOF).
            for info in infos:
                if info.is_dir():
                    continue
                entry_actual = 0
                with zf.open(info, "r") as stream:
                    while True:
                        chunk = stream.read(chunk_size)
                        if not chunk:
                            break
                        entry_actual += len(chunk)
                        actual_uncompressed_total += len(chunk)
                        if actual_uncompressed_total > settings.max_uncompressed_bytes:
                            raise ValidationError(
                                f"Actual decompressed content exceeds the {settings.max_uncompressed_mb} MB "
                                "safety limit (possible ZIP bomb with forged headers) and was stopped.",
                                "zip_bomb",
                            )
                        if info.compress_size > 0 and entry_actual > 1_048_576:
                            if (entry_actual / info.compress_size) > settings.max_compression_ratio:
                                raise ValidationError(
                                    "Actual compression ratio exceeds the safety limit "
                                    "(possible ZIP bomb) and was stopped.",
                                    "zip_bomb",
                                )
                        elif info.compress_size == 0 and entry_actual > 1_048_576:
                            raise ValidationError(
                                "Actual decompressed entry exceeds allowed size for declared "
                                "compressed metadata (possible ZIP bomb) and was stopped.",
                                "zip_bomb",
                            )
                if entry_actual != info.file_size:
                    raise ValidationError(
                        "Archive size metadata does not match actual decompressed content "
                        "(corrupt or tampered file) and was stopped for safety.",
                        "zip_header_mismatch",
                    )

            uncompressed_total = actual_uncompressed_total

    except ValidationError:
        raise
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, RuntimeError) as exc:
        raise ValidationError(
            "This file is corrupt or damaged and could not be opened safely.",
            "corrupt_zip",
        ) from exc

    ratio = round(uncompressed_total / max(file_size, 1), 2)
    if ratio > settings.max_compression_ratio and uncompressed_total > 10 * 1024 * 1024:
        raise ValidationError(
            "This file's overall compression ratio exceeds the safety limit (possible ZIP bomb).",
            "zip_bomb",
        )

    sha256 = compute_sha256(path)
    return ValidationInfo(
        sha256=sha256,
        file_size_bytes=file_size,
        uncompressed_size_bytes=uncompressed_total,
        entry_count=entry_count,
        compression_ratio=ratio,
        has_manifest=has_manifest,
        dex_count=dex_count,
        native_lib_count=native_lib_count,
    )

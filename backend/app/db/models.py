"""SQLModel database tables for scan jobs, reports, and Wi-Fi pairing."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _new_id() -> str:
    return uuid.uuid4().hex


class ScanRecord(SQLModel, table=True):
    """Stores scan status and finished report JSON. APKs are never stored here."""

    __tablename__ = "scans"

    id: str = Field(default_factory=_new_id, primary_key=True, index=True)
    created_at: datetime = Field(default_factory=_utc_now, index=True)
    updated_at: datetime = Field(default_factory=_utc_now)

    # Job lifecycle: queued | validating | extracting | analysing | scoring | done | failed
    status: str = Field(default="queued", index=True)
    stage_label: str = Field(default="Waiting to start...")
    error_message: str | None = Field(default=None)

    # Metadata (never raw APK bytes)
    filename: str = Field(default="unknown.apk")
    sha256: str | None = Field(default=None, index=True)
    file_size_bytes: int = Field(default=0)
    app_name: str | None = Field(default=None)
    package_name: str | None = Field(default=None, index=True)

    # Promise vs Proof claim metadata
    claimed_type: str | None = Field(default=None)
    is_sample: bool = Field(default=False, index=True)

    # Summary fields for fast History & Analytics queries
    score: float | None = Field(default=None)
    rule_score: float | None = Field(default=None)
    model_probability: float | None = Field(default=None)
    band: str | None = Field(default=None, index=True)
    partial_analysis: bool = Field(default=False)
    duration_ms: int | None = Field(default=None)

    # Serialized AnalysisReport JSON (strictly structured metadata, no APK files)
    report_json: str | None = Field(default=None)


class PairingCode(SQLModel, table=True):
    """Short-lived, single-use pairing code for opt-in Wi-Fi mode."""

    __tablename__ = "pairing_codes"

    id: str = Field(default_factory=_new_id, primary_key=True)
    code_hash: str = Field(index=True, unique=True)
    created_at: datetime = Field(default_factory=_utc_now)
    expires_at: datetime
    used: bool = Field(default=False)
    used_at: datetime | None = Field(default=None)


class AuthToken(SQLModel, table=True):
    """Revocable bearer token issued after successful Wi-Fi pairing."""

    __tablename__ = "auth_tokens"

    id: str = Field(default_factory=_new_id, primary_key=True)
    token_hash: str = Field(index=True, unique=True)
    device_label: str = Field(default="Android phone")
    created_at: datetime = Field(default_factory=_utc_now)
    revoked: bool = Field(default=False)

"""Wi-Fi mode pairing codes and revocable bearer token management."""

from __future__ import annotations

import hashlib
import secrets
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, Request, status
from sqlmodel import Session, select

from app.core.config import get_settings
from app.db.models import AuthToken, PairingCode
from app.db.session import get_session

# Sliding-window rate limit for pairing code exchange attempts per client IP
_PAIRING_ATTEMPTS: dict[str, deque[float]] = defaultdict(deque)
PAIRING_RATE_LIMIT_MAX = 5
PAIRING_RATE_LIMIT_WINDOW_SECONDS = 60.0


def reset_pairing_rate_limit() -> None:
    """Clear in-memory pairing rate-limit state (used by tests)."""
    _PAIRING_ATTEMPTS.clear()


def check_pairing_rate_limit(client_key: str) -> None:
    now = time.monotonic()
    bucket = _PAIRING_ATTEMPTS[client_key]
    cutoff = now - PAIRING_RATE_LIMIT_WINDOW_SECONDS
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= PAIRING_RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many pairing attempts. Wait one minute before trying again.",
        )
    bucket.append(now)


def _hash_secret(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def create_pairing_code(session: Session, ttl_seconds: int = 180) -> tuple[str, datetime]:
    """Create a short-lived single-use pairing code and persist only its SHA-256 hash."""
    raw_code = f"{secrets.randbelow(1_000_000):06d}-{secrets.token_urlsafe(9)}"
    expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
    record = PairingCode(
        code_hash=_hash_secret(raw_code),
        expires_at=expires_at,
        used=False,
    )
    session.add(record)
    session.commit()
    return raw_code, expires_at


def exchange_pairing_code(
    session: Session, raw_code: str, device_label: str = "Android phone"
) -> tuple[str, str]:
    """Consume a single-use pairing code and issue a revocable bearer token."""
    code_hash = _hash_secret(raw_code.strip())
    record = session.exec(select(PairingCode).where(PairingCode.code_hash == code_hash)).first()
    now = datetime.now(UTC)
    if record is None or record.used:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or already-used pairing code. Generate a new code on your computer.",
        )
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Pairing code expired. Generate a new code on your computer.",
        )

    record.used = True
    record.used_at = now
    raw_token = secrets.token_urlsafe(32)
    token_record = AuthToken(
        token_hash=_hash_secret(raw_token),
        device_label=device_label[:80] or "Android phone",
        revoked=False,
    )
    session.add(record)
    session.add(token_record)
    session.commit()
    session.refresh(token_record)
    return raw_token, token_record.id


def revoke_token(session: Session, token_id: str) -> bool:
    token_record = session.get(AuthToken, token_id)
    if token_record is None:
        return False
    token_record.revoked = True
    session.add(token_record)
    session.commit()
    return True


def require_wifi_auth(request: Request, session: Session = Depends(get_session)) -> None:
    """Enforce bearer token authentication when WIFI_MODE is enabled."""
    settings = get_settings()
    if not settings.wifi_mode:
        return

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wi-Fi mode requires pairing. Scan the QR code shown on your computer.",
        )
    raw_token = auth_header.removeprefix("Bearer ").strip()
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing access token.",
        )
    token_hash = _hash_secret(raw_token)
    record = session.exec(
        select(AuthToken).where(AuthToken.token_hash == token_hash, AuthToken.revoked == False)  # noqa: E712
    ).first()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is invalid or was revoked. Pair your phone again.",
        )

"""P3 optional dynamic analysis sandbox lab harness (disabled by default).

Non-negotiable rules:
- NEVER execute an uploaded APK on the host or a real phone.
- Dynamic analysis is OFF by default and requires explicit user opt-in + passing isolation checks.
- Results can ONLY raise risk, never lower it.
- 'did_not_run' and 'nothing_observed' are strictly separate states.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field


@dataclass(frozen=True)
class IsolationCheckResult:
    passed: bool
    checks: dict[str, bool] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class BaitOtpResult:
    token: str
    status: str  # "did_not_run" | "nothing_observed" | "observed_match"
    evidence: list[str] = field(default_factory=list)
    caveat: str = (
        "Encryption, certificate pinning, or delayed execution can hide forwarding; "
        "no observed match proves nothing."
    )


def generate_bait_otp() -> str:
    """Generate a unique fake 6-digit bait OTP token for sandbox monitoring."""
    return f"{secrets.randbelow(900_000) + 100_000}"


def check_sandbox_isolation(
    sandbox_enabled: bool,
    emulator_available: bool = False,
    snapshot_clean: bool = False,
    internet_blocked: bool = False,
    lan_blocked: bool = False,
    fake_server_ready: bool = False,
) -> IsolationCheckResult:
    """Verify all mandatory isolation prerequisites before allowing any dynamic run.

    Refuses to run if ANY single isolation check fails.
    """
    checks = {
        "sandbox_explicitly_enabled": sandbox_enabled,
        "dedicated_emulator_available": emulator_available,
        "clean_snapshot_verified": snapshot_clean,
        "real_internet_blocked": internet_blocked,
        "local_lan_blocked": lan_blocked,
        "fake_capture_server_ready": fake_server_ready,
    }
    reasons = [f"Failed isolation check: {name}" for name, ok in checks.items() if not ok]
    return IsolationCheckResult(passed=all(checks.values()), checks=checks, reasons=reasons)


def detect_bait_otp_leak(
    bait_otp: str,
    captured_sms_bodies: list[str],
    captured_network_payloads: list[str],
    sandbox_ran: bool,
) -> BaitOtpResult:
    """Inspect captured sandbox SMS/network payloads for exact bait OTP matches."""
    if not sandbox_ran:
        return BaitOtpResult(
            token=bait_otp,
            status="did_not_run",
            evidence=[],
        )

    evidence: list[str] = []
    for idx, body in enumerate(captured_sms_bodies):
        if bait_otp in body:
            evidence.append(f"Outgoing SMS #{idx + 1} contained bait OTP token.")
    for idx, payload in enumerate(captured_network_payloads):
        if bait_otp in payload:
            evidence.append(f"Captured fake-server request #{idx + 1} contained bait OTP token.")

    if evidence:
        return BaitOtpResult(
            token=bait_otp,
            status="observed_match",
            evidence=evidence,
        )
    return BaitOtpResult(
        token=bait_otp,
        status="nothing_observed",
        evidence=[],
    )

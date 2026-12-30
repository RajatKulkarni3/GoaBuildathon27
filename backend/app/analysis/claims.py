"""Signature feature: Promise vs. Proof deterministic claim-vs-capability matcher.

Processes any pasted scam message strictly locally — NEVER sends it to an LLM.
A contradiction raises concern; a matching claim NEVER lowers the risk score.
"""

from __future__ import annotations

import re

from app.analysis.schemas import ClaimCheckResult, ClaimContradiction, Finding

CLAIM_CATALOGUE: dict[str, dict[str, object]] = {
    "wedding_invite": {
        "label": "Wedding or event invitation",
        "allowed_categories": {"display", "storage"},
        "unexpected_finding_ids": {
            "PERM_READ_SMS": "read your text messages and bank OTPs",
            "PERM_RECEIVE_SMS": "watch incoming text messages",
            "PERM_SEND_SMS": "send text messages from your phone",
            "PERM_CALL_LOG": "read your call history",
            "PERM_READ_CONTACTS": "read your contacts list",
            "PERM_ACCESSIBILITY": "watch and tap your screen for you",
            "PERM_NOTIFICATION_LISTENER": "read all your notifications, including OTPs",
            "PERM_OVERLAY": "draw fake screens over other apps",
            "PERM_INSTALL_PACKAGES": "install other hidden apps",
            "PERM_DEVICE_ADMIN": "make itself harder to remove",
            "PERM_RECORD_AUDIO": "record from your microphone",
            "PERM_CAMERA": "use your camera",
            "PERM_LOCATION": "track your location",
        },
        "keywords": ("wedding", "shaadi", "invite", "invitation", "marriage", "lagna", "reception"),
    },
    "electricity_bill": {
        "label": "Electricity or utility bill",
        "allowed_categories": {"network", "notifications"},
        "unexpected_finding_ids": {
            "PERM_READ_SMS": "read your text messages and bank OTPs",
            "PERM_RECEIVE_SMS": "watch incoming text messages",
            "PERM_SEND_SMS": "send text messages from your phone",
            "PERM_ACCESSIBILITY": "watch and tap your screen for you",
            "PERM_NOTIFICATION_LISTENER": "read all your notifications, including OTPs",
            "PERM_OVERLAY": "draw fake screens over banking apps",
            "PERM_INSTALL_PACKAGES": "install other hidden apps",
            "PERM_DEVICE_ADMIN": "make itself harder to remove",
            "PERM_CALL_LOG": "read your call history",
        },
        "keywords": (
            "electricity",
            "power",
            "bill",
            "disconnect",
            "meter",
            "bescom",
            "msedcl",
            "bijli",
        ),
    },
    "bank_kyc": {
        "label": "Bank KYC or account update",
        "allowed_categories": {"network", "camera", "notifications"},
        "unexpected_finding_ids": {
            "PERM_ACCESSIBILITY": "watch and tap your screen for you",
            "PERM_NOTIFICATION_LISTENER": "read all your notifications, including OTPs",
            "PERM_OVERLAY": "draw fake screens over your real bank app",
            "PERM_INSTALL_PACKAGES": "install other hidden apps",
            "PERM_DEVICE_ADMIN": "make itself harder to remove",
            "PERM_SEND_SMS": "send text messages secretly from your phone",
            "PERM_READ_SMS": "read your SMS inbox directly",
            "PERM_CALL_LOG": "read your call history",
        },
        "keywords": (
            "kyc",
            "pan card",
            "aadhaar",
            "account blocked",
            "bank update",
            "netbanking",
            "yono",
            "upi",
        ),
    },
    "traffic_challan": {
        "label": "Traffic fine / e-challan",
        "allowed_categories": {"network"},
        "unexpected_finding_ids": {
            "PERM_READ_SMS": "read your text messages and bank OTPs",
            "PERM_RECEIVE_SMS": "watch incoming text messages",
            "PERM_SEND_SMS": "send text messages from your phone",
            "PERM_ACCESSIBILITY": "watch and tap your screen for you",
            "PERM_NOTIFICATION_LISTENER": "read all your notifications, including OTPs",
            "PERM_OVERLAY": "draw fake screens over other apps",
            "PERM_INSTALL_PACKAGES": "install other hidden apps",
            "PERM_DEVICE_ADMIN": "make itself harder to remove",
            "PERM_READ_CONTACTS": "read your contacts list",
            "PERM_CALL_LOG": "read your call history",
        },
        "keywords": (
            "challan",
            "traffic",
            "fine",
            "parivahan",
            "rto",
            "e-challan",
            "vehicle penalty",
        ),
    },
    "courier": {
        "label": "Courier or parcel delivery",
        "allowed_categories": {"network", "location"},
        "unexpected_finding_ids": {
            "PERM_READ_SMS": "read your text messages and bank OTPs",
            "PERM_RECEIVE_SMS": "watch incoming text messages",
            "PERM_SEND_SMS": "send text messages from your phone",
            "PERM_ACCESSIBILITY": "watch and tap your screen for you",
            "PERM_NOTIFICATION_LISTENER": "read all your notifications, including OTPs",
            "PERM_OVERLAY": "draw fake screens over other apps",
            "PERM_INSTALL_PACKAGES": "install other hidden apps",
            "PERM_DEVICE_ADMIN": "make itself harder to remove",
            "PERM_CALL_LOG": "read your call history",
        },
        "keywords": (
            "courier",
            "parcel",
            "delivery",
            "post",
            "fedex",
            "dhl",
            "dtdc",
            "package held",
            "customs",
        ),
    },
    "other": {
        "label": "Something else",
        "allowed_categories": set(),
        "unexpected_finding_ids": {},
        "keywords": (),
    },
    "not_sure": {
        "label": "Not sure",
        "allowed_categories": set(),
        "unexpected_finding_ids": {},
        "keywords": (),
    },
}


def detect_claim_from_message(message: str | None) -> str | None:
    """Detect probable scam claim category locally using keyword matching."""
    if not message or not message.strip():
        return None
    low = re.sub(r"\s+", " ", message.lower())
    for claim_key, info in CLAIM_CATALOGUE.items():
        keywords = info.get("keywords", ())
        for kw in keywords:  # type: ignore[union-attr]
            if re.search(rf"\b{re.escape(kw)}\b", low):
                return claim_key
    return None


def check_promise_vs_capabilities(
    findings: list[Finding],
    claimed_type: str | None = None,
    pasted_message: str | None = None,
) -> ClaimCheckResult:
    """Compare what the message promised against what the app can actually do.

    A contradiction raises concern (small deterministic score bonus capped at +15);
    matching claims NEVER lower the score.
    """
    detected_hint = detect_claim_from_message(pasted_message)
    effective_key = (claimed_type or "").strip().lower()
    if effective_key not in CLAIM_CATALOGUE:
        effective_key = "not_sure"
    if effective_key == "not_sure" and detected_hint:
        effective_key = detected_hint

    meta = CLAIM_CATALOGUE[effective_key]
    claimed_label = str(meta["label"])
    unexpected_map: dict[str, str] = meta["unexpected_finding_ids"]  # type: ignore[assignment]

    contradictions: list[ClaimContradiction] = []
    seen_ids: set[str] = set()
    for finding in findings:
        if finding.id in unexpected_map and finding.id not in seen_ids:
            seen_ids.add(finding.id)
            cap = unexpected_map[finding.id]
            contradictions.append(
                ClaimContradiction(
                    finding_id=finding.id,
                    capability_label=cap,
                    sentence=f"It claims to be a {claimed_label.lower()}, but it can {cap}.",
                )
            )

    # Contradictions add concern (+5 each, capped at +15). Matches never subtract.
    adjustment = float(min(len(contradictions) * 5, 15))
    note = (
        "These contradictions raise concern because the app asks for far more power than its promised purpose needs. "
        "A matching claim never lowers the risk score."
        if contradictions
        else "No specific claim contradictions flagged. A matching or skipped claim never lowers the risk score."
    )
    return ClaimCheckResult(
        claimed_type=effective_key,
        claimed_label=claimed_label,
        message_hint_detected=CLAIM_CATALOGUE[detected_hint]["label"] if detected_hint else None,  # type: ignore[index]
        contradictions=contradictions,
        score_adjustment=adjustment,
        note=note,
        proof_status="not_run",
    )


def list_claim_options() -> list[dict[str, str]]:
    return [{"id": k, "label": str(v["label"])} for k, v in CLAIM_CATALOGUE.items()]

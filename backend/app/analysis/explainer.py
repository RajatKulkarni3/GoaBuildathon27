"""Plain-language explanation generator (template-first, optional Gemini adapter off by default).

CRITICAL SAFETY RULES:
- Never call an app "safe".
- Every result advises not installing apps received in messages and using the official app store.
- Never send raw APK strings, package names, URLs, or code to any LLM.
  Send ONLY fixed catalogue finding IDs, categories, severities, and catalogue titles.
- The LLM cannot change the deterministic score or band.
"""

from __future__ import annotations

import json
import re
from typing import Any

from app.analysis.schemas import ClaimCheckResult, ExplanationOutput, Finding, ScoreBreakdown
from app.core.config import Settings

# Strict safety-claim blocklist rejecting English, Hindi, and Marathi phrases
# that imply an app is safe, harmless, or verified genuine.
_UNSAFE_SAFETY_CLAIM_RE = re.compile(
    r"(?:"
    r"\b("
    r"safe\s+to\s+install|"
    r"looks\s+safe|"
    r"seems\s+safe|"
    r"appears\s+safe|"
    r"completely\s+safe|"
    r"totally\s+safe|"
    r"100%\s*safe|"
    r"is\s+safe|"
    r"are\s+safe|"
    r"app\s+is\s+harmless|"
    r"harmless|"
    r"verified\s+genuine|"
    r"not\s+malicious|"
    r"no\s+risk|"
    r"zero\s+risk|"
    r"completely\s+fine|"
    r"is\s+trusted|"
    r"trusted\s+app"
    r")\b|"
    r"सुरक्षित\s+है|"
    r"पूरी\s+तरह\s+सुरक्षित|"
    r"इंस्टॉल\s+करना\s+सुरक्षित|"
    r"हानिरहित|"
    r"खतरा\s+नहीं|"
    r"सुरक्षित\s+आहे|"
    r"पूर्णपणे\s+सुरक्षित|"
    r"धोका\s+नाही|"
    r"निरुपद्रवी"
    r")",
    re.IGNORECASE,
)


def contains_forbidden_safety_claim(text: str) -> bool:
    """Return True if text implies an app is safe, harmless, or verified genuine."""
    return bool(_UNSAFE_SAFETY_CLAIM_RE.search(text))


OFFICIAL_STORE_REMINDER = (
    "Never install apps received through WhatsApp, SMS, email, or chat links. "
    "Always install banking, government, and utility apps only from the official app store."
)


def _build_template_explanation(
    score: ScoreBreakdown,
    findings: list[Finding],
    claim_check: ClaimCheckResult,
    filename: str,
) -> ExplanationOutput:
    top_reasons: list[str] = []
    # Prefer claim contradictions first so users see the mismatch immediately
    for c in claim_check.contradictions:
        if len(top_reasons) < 3:
            top_reasons.append(c.sentence)
    for f in findings:
        if f.severity == "info":
            continue
        if f.plain_reason not in top_reasons and len(top_reasons) < 3:
            top_reasons.append(f.plain_reason)

    if score.band == "High risk":
        headline = "Do not install this app"
        if score.forced_by_combination is not None:
            summary = (
                "If this arrived in a message, do not install it. "
                "The combination of powers in this file could let it read private codes, watch your screen, "
                "or act on your phone without asking. A small number of genuine remote-control or utility tools "
                "also ask for the same access — only ever install such tools yourself from the official app store."
            )
        else:
            summary = (
                "If this arrived in a message, do not install it. "
                "We found strong warning signs in this file. Installing it could put your money, "
                "messages, or accounts at risk. Nothing was installed or run on your phone."
            )
        if not top_reasons:
            top_reasons.append("Several high-risk capabilities were combined in this file.")
        next_steps = [
            "Do not install or open the file.",
            "Delete it from your Downloads folder and chat app.",
            "Do not reply to the message or click any link inside it.",
            "Warn the sender by calling them directly — their account may have been compromised.",
        ]
    elif score.band == "Needs review":
        headline = "Pause before installing — ask someone you trust"
        if score.incomplete_parse_guard:
            summary = (
                "We could not inspect every part of this file, so we cannot rule out risks. "
                "Do not install apps sent in messages."
            )
            top_reasons.insert(0, "Parts of the file could not be read completely during checking.")
            top_reasons = top_reasons[:3]
        elif score.hidden_code_guard:
            summary = (
                "This file appears to hide extra code or heavily packed data, which makes it "
                "harder to check thoroughly."
            )
        else:
            summary = (
                "We noticed a few things that deserve a second look before you trust this app. "
                "Nothing was installed or run on your phone."
            )
        if not top_reasons:
            top_reasons.append("It asked for capabilities that deserve extra checking.")
        next_steps = [
            "Do not install it unless you are sure who made it and why you need it.",
            "Look for the official app in the Google Play Store instead.",
            "Delete the file if it arrived unexpectedly in a chat or SMS.",
            "Share this summary with a trusted family member if you are unsure.",
        ]
    else:
        headline = "No major warning signs found — still stay cautious"
        summary = (
            "Our automated checks did not spot major warning signs in this file. "
            "Even so, no automatic check can guarantee an app is free from harm."
        )
        if not top_reasons:
            top_reasons.append(
                "No high-risk permission combinations were detected by static checks."
            )
        next_steps = [
            "Prefer downloading apps from the official app store rather than chat attachments.",
            "Verify with the sender by phone if the file arrived unexpectedly.",
            "Only keep files you actually recognize and need.",
        ]

    share_lines = [
        f"Vigil (APK Risk Analyser) check for {filename}",
        f"Verdict: {score.band} — {headline}",
        "Top reasons:",
        *[f"- {r}" for r in top_reasons],
        "",
        OFFICIAL_STORE_REMINDER,
    ]
    return ExplanationOutput(
        provider="template",
        headline=headline,
        summary=summary,
        top_reasons=top_reasons,
        next_steps=next_steps,
        official_store_reminder=OFFICIAL_STORE_REMINDER,
        share_summary="\n".join(share_lines),
    )


def build_safe_llm_payload(
    score: ScoreBreakdown,
    findings: list[Finding],
    catalogue_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Construct the strict allowlisted LLM payload containing ONLY fixed catalogue fields.

    Raw APK strings, package names, app names, URLs, domains, and pasted messages are NEVER included.
    """
    safe_findings = []
    for f in findings[:8]:
        entry = catalogue_map.get(f.id)
        if entry is None:
            continue
        safe_findings.append(
            {
                "id": entry["id"],
                "category": entry["category"],
                "severity": entry["severity"],
                "title": entry["title"],
                "plain_reason": entry["plain_reason"],
            }
        )
    return {
        "band": score.band,
        "findings": safe_findings,
    }


_UNSAFE_LLM_RE = re.compile(
    r"\b("
    r"is safe|looks safe|seems safe|appears safe|feels safe|probably safe|"
    r"completely safe|100%\s*safe|safe to install|safe to use|safe to open|"
    r"harmless|risk[-\s]?free|no risk|not dangerous"
    r")\b",
    re.IGNORECASE,
)


def _llm_violates_safety(text: str, band: str) -> bool:
    if _UNSAFE_LLM_RE.search(text):
        return True
    low = text.lower()
    if "low risk" in low:
        return True
    if band == "High risk" and "no major indicators" in low:
        return True
    return band == "Needs review" and "no major indicators" in low


def explain_result(
    score: ScoreBreakdown,
    findings: list[Finding],
    claim_check: ClaimCheckResult,
    filename: str,
    settings: Settings,
    catalogue_map: dict[str, dict[str, Any]] | None = None,
    llm_client: Any | None = None,
) -> ExplanationOutput:
    """Generate template explanation, optionally refined by Gemini using safe catalogue fields only."""
    template = _build_template_explanation(score, findings, claim_check, filename)
    if not settings.llm_enabled and llm_client is None:
        return template

    safe_payload = build_safe_llm_payload(score, findings, catalogue_map or {})
    if not safe_payload["findings"]:
        return template

    prompt = (
        "You are helping a calm, non-technical adult understand a static Android app check. "
        "Explain the findings below in 2 short plain-language sentences. "
        "Never call the app safe. Never suggest a different risk band. "
        "Do not use jargon like APK, manifest, hash, or probability.\n"
        f"Findings JSON: {json.dumps(safe_payload)}"
    )

    try:
        if llm_client is not None:
            text = str(llm_client.generate(prompt)).strip()
        else:
            from google import genai  # type: ignore[import-not-found]

            client = genai.Client(api_key=settings.gemini_api_key)
            resp = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
            )
            text = (getattr(resp, "text", None) or "").strip()

        if not text:
            return template
        # Safety guardrail: reject LLM output that implies safety (EN/HI/MR) or downplays band
        if _llm_violates_safety(text, score.band) or contains_forbidden_safety_claim(text):
            return template.model_copy(update={"provider": "gemini_fallback_template"})

        return template.model_copy(
            update={
                "provider": "gemini",
                "summary": text[:600],
            }
        )
    except Exception:
        return template.model_copy(update={"provider": "gemini_fallback_template"})

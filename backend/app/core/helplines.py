"""Country-indexed emergency helpline and fraud reporting config.

Keep official numbers and URLs verified against official government sources.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HelplineInfo:
    country_code: str
    country_name: str
    emergency_number: str
    emergency_label: str
    portal_url: str
    portal_label: str
    source_note: str
    steps: tuple[str, ...]


HELPLINES: dict[str, HelplineInfo] = {
    "IN": HelplineInfo(
        country_code="IN",
        country_name="India",
        emergency_number="1930",
        emergency_label="National Cyber Crime Helpline (1930)",
        portal_url="https://cybercrime.gov.in",
        portal_label="cybercrime.gov.in (National Cyber Crime Reporting Portal)",
        source_note=(
            "Verified official Ministry of Home Affairs / I4C cybercrime helpline (1930) "
            "and reporting portal (cybercrime.gov.in)."
        ),
        steps=(
            "Turn off mobile data and Wi-Fi right away (turn on Airplane mode).",
            "Do not open the app or enter any PIN, password, or OTP.",
            "Using a different phone, call your bank using the number printed on the back of your card and ask to freeze net-banking/UPI if suspicious activity occurred.",
            "Change your email, banking, and UPI passwords from a different, trusted device.",
            "Report financial fraud right away by calling 1930 or filing a complaint at cybercrime.gov.in.",
            "Ask a trusted family member or technician to help remove the app (if it resists removal, check Settings -> Accessibility / Device Admin first).",
        ),
    ),
    "US": HelplineInfo(
        country_code="US",
        country_name="United States",
        emergency_number="Call your bank first",
        emergency_label="FBI IC3 & FTC reporting",
        portal_url="https://www.ic3.gov",
        portal_label="ic3.gov (FBI Internet Crime Complaint Center)",
        source_note="Official FBI IC3 portal (ic3.gov); FTC fraud reports at reportfraud.ftc.gov.",
        steps=(
            "Turn off mobile data and Wi-Fi right away (turn on Airplane mode).",
            "Do not open the app or enter any PIN, password, or code.",
            "From another device, call your bank on the number printed on your card.",
            "Change important passwords from a different, trusted device.",
            "File a report at ic3.gov (and reportfraud.ftc.gov if money or identity was targeted).",
            "Ask a trusted family member or technician to help remove the app safely.",
        ),
    ),
    "GB": HelplineInfo(
        country_code="GB",
        country_name="United Kingdom",
        emergency_number="0300 123 2040",
        emergency_label="Action Fraud (0300 123 2040)",
        portal_url="https://www.actionfraud.police.uk",
        portal_label="actionfraud.police.uk",
        source_note="Official UK Action Fraud helpline and reporting portal (for banks, dial 159).",
        steps=(
            "Turn off mobile data and Wi-Fi right away (turn on Airplane mode).",
            "Do not open the app or enter any PIN, password, or one-time code.",
            "From another phone, call your bank on the number on your card (or 159 in the UK).",
            "Change important passwords from a different, trusted device.",
            "Report fraud to Action Fraud at 0300 123 2040 or actionfraud.police.uk.",
            "Ask a trusted family member or technician to help uninstall the app.",
        ),
    ),
}


def get_helpline(country_code: str = "IN") -> HelplineInfo:
    """Return helpline configuration for country_code, defaulting to India (IN)."""
    return HELPLINES.get(country_code.upper(), HELPLINES["IN"])


def list_helplines() -> list[HelplineInfo]:
    return list(HELPLINES.values())

"""Lightweight targeted mutation tester for scorer.py and claims.py (zero extra deps)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

MUTANTS: list[tuple[str, Path, str, str]] = [
    (
        "scorer_disable_critical_combo_override",
        REPO_ROOT / "backend/app/analysis/scorer.py",
        "if f.forces_high_risk:",
        "if False and f.forces_high_risk:",
    ),
    (
        "scorer_disable_incomplete_guard",
        REPO_ROOT / "backend/app/analysis/scorer.py",
        'if band == "No major indicators found" and (incomplete_guard or hidden_guard):',
        'if band == "No major indicators found" and False:',
    ),
    (
        "scorer_wrong_high_risk_operator",
        REPO_ROOT / "backend/app/analysis/scorer.py",
        "if total >= settings.high_risk_threshold or forced_combo is not None:",
        "if total > settings.high_risk_threshold or forced_combo is not None:",
    ),
    (
        "scorer_wrong_needs_review_operator",
        REPO_ROOT / "backend/app/analysis/scorer.py",
        "elif total >= settings.needs_review_threshold:",
        "elif total > settings.needs_review_threshold:",
    ),
    (
        "claims_remove_cap_15",
        REPO_ROOT / "backend/app/analysis/claims.py",
        "adjustment = float(min(len(contradictions) * 5, 15))",
        "adjustment = float(len(contradictions) * 5)",
    ),
    (
        "claims_wrong_bonus_multiplier",
        REPO_ROOT / "backend/app/analysis/claims.py",
        "adjustment = float(min(len(contradictions) * 5, 15))",
        "adjustment = float(min(len(contradictions) * 3, 15))",
    ),
]


def main() -> int:
    killed = 0
    survived: list[str] = []
    for name, path, old, new in MUTANTS:
        original = path.read_text(encoding="utf-8")
        if old not in original:
            print(f"SKIP {name}: pattern not found")
            continue
        try:
            path.write_text(original.replace(old, new, 1), encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "backend/tests/test_analysis.py",
                    "backend/tests/test_hardening.py",
                    "-q",
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if proc.returncode != 0:
                killed += 1
                print(f"KILLED   {name}")
            else:
                survived.append(name)
                print(f"SURVIVED {name}")
        finally:
            path.write_text(original, encoding="utf-8")

    print(f"\nMutation summary: {killed}/{killed + len(survived)} killed")
    if survived:
        print("Survivors:", survived)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

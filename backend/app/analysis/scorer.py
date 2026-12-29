"""Deterministic risk scorer enforcing all non-negotiable banding guards."""

from __future__ import annotations

import math

from app.analysis.schemas import (
    ClaimCheckResult,
    ExtractionResult,
    Finding,
    ModelOutput,
    RiskBand,
    ScoreBreakdown,
)
from app.core.config import Settings


def compute_score(
    findings: list[Finding],
    rule_score: float,
    model_output: ModelOutput,
    claim_check: ClaimCheckResult,
    extraction: ExtractionResult,
    settings: Settings,
) -> ScoreBreakdown:
    """Compute deterministic score and risk band.

    Formula:
      - If model available: score = rule_weight * rule_score + model_weight * (model_prob * 100) + claim_bonus
      - If model unavailable: score = rule_score + claim_bonus (honest rule-only fallback)
    Guards:
      - Critical rule combination forces `High risk` (score >= high_risk_threshold).
      - Incomplete parse OR hidden code signals NEVER return `No major indicators found`.
      - Bands are strictly: `High risk`, `Needs review`, `No major indicators found`.
    """
    claim_bonus = max(float(claim_check.score_adjustment), 0.0)
    if not math.isfinite(claim_bonus):
        claim_bonus = 0.0
    safe_rule_score = min(max(float(rule_score), 0.0), 100.0) if math.isfinite(rule_score) else 0.0
    model_component: float | None = None

    if (
        model_output.available
        and model_output.probability is not None
        and math.isfinite(model_output.probability)
        and 0.0 <= model_output.probability <= 1.0
    ):
        model_component = round(model_output.probability * 100.0, 1)
        weight_sum = settings.rule_weight + settings.model_weight
        rw = settings.rule_weight / weight_sum if weight_sum > 0 else 0.6
        mw = settings.model_weight / weight_sum if weight_sum > 0 else 0.4
        base_score = rw * safe_rule_score + mw * model_component
    else:
        rw = 1.0
        mw = 0.0
        base_score = safe_rule_score

    total = min(max(base_score + claim_bonus, 0.0), 100.0)

    forced_combo: str | None = None
    for f in findings:
        if f.forces_high_risk:
            forced_combo = f.id
            total = max(total, settings.high_risk_threshold)
            break

    incomplete_guard = bool(extraction.partial)
    hidden_guard = bool(extraction.deep.has_hidden_code_signals)

    if total >= settings.high_risk_threshold or forced_combo is not None:
        band: RiskBand = "High risk"
    elif total >= settings.needs_review_threshold:
        band = "Needs review"
    else:
        band = "No major indicators found"

    # Never assign the lowest band if parsing was incomplete or code looks hidden
    if band == "No major indicators found" and (incomplete_guard or hidden_guard):
        band = "Needs review"
        total = max(total, settings.needs_review_threshold)

    return ScoreBreakdown(
        total_score=round(total, 1),
        rule_score=round(safe_rule_score, 1),
        model_score_component=model_component,
        rule_weight=round(rw, 2),
        model_weight=round(mw, 2),
        claim_bonus=round(claim_bonus, 1),
        band=band,
        forced_by_combination=forced_combo,
        incomplete_parse_guard=incomplete_guard,
        hidden_code_guard=hidden_guard,
        weights_note=(
            f"Weights ({rw:.2f} rules / {mw:.2f} model) and thresholds "
            f"({settings.high_risk_threshold:.0f} / {settings.needs_review_threshold:.0f}) "
            "are configurable starting values (documented as untested heuristics until evaluated)."
        ),
    )

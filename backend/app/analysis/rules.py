"""Deterministic YAML rule catalogue loader and evaluator."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.analysis.schemas import ExtractionResult, Finding

_cache: dict[Path, dict[str, Any]] = {}


def load_catalogue(rules_path: Path, use_cache: bool = True) -> dict[str, Any]:
    resolved = rules_path.resolve()
    if use_cache and resolved in _cache:
        return _cache[resolved]
    data = yaml.safe_load(resolved.read_text(encoding="utf-8")) or {}
    if use_cache:
        _cache[resolved] = data
    return data


def _collect_rule_evidence(rule: dict[str, Any], extraction: ExtractionResult) -> list[str]:
    match = rule.get("match") or {}
    evidence: list[str] = []

    perm_set = set(extraction.permissions)
    for perm in match.get("permission_any") or []:
        if perm in perm_set:
            evidence.append(f"Permission: {perm}")

    intent_set = set(extraction.intent_actions)
    for intent in match.get("intent_any") or []:
        if intent in intent_set:
            evidence.append(f"Intent action: {intent}")

    flag_name = match.get("flag_true")
    if flag_name and getattr(extraction, flag_name, False):
        evidence.append(f"Manifest flag: {flag_name}=true")

    for api_sub in match.get("api_any") or []:
        hits = [a for a in extraction.api_calls if api_sub in a]
        if hits:
            evidence.append(f"API call: {hits[0]}")
            break

    cmd_set = {c.lower() for c in extraction.commands}
    for cmd in match.get("command_any") or []:
        if cmd.lower() in cmd_set:
            evidence.append(f"Command string: {cmd}")

    deep_flag = match.get("deep_flag")
    if deep_flag == "has_hidden_code_signals" and extraction.deep.has_hidden_code_signals:
        for item in extraction.deep.hidden_payloads[:3]:
            evidence.append(f"{item.kind}: {item.location} — {item.detail}")
    elif deep_flag == "impersonation_mismatch" and extraction.deep.impersonation.cert_mismatch:
        evidence.append(extraction.deep.impersonation.note)
    elif deep_flag == "has_source_sink" and extraction.deep.source_sink_indicators:
        ind = extraction.deep.source_sink_indicators[0]
        evidence.append(
            f"{ind.source_category} -> {ind.sink_category} via {ind.via_method} ({ind.confidence} confidence heuristic)"
        )

    return evidence


def evaluate_rules(extraction: ExtractionResult, rules_path: Path) -> tuple[list[Finding], float]:
    """Evaluate individual rules and critical scam combinations.

    Returns (findings sorted by severity/points, capped rule_score in [0, 100]).
    """
    catalogue = load_catalogue(rules_path, use_cache=False)
    findings: list[Finding] = []
    triggered_ids: set[str] = set()

    for rule in catalogue.get("rules") or []:
        evidence = _collect_rule_evidence(rule, extraction)
        if not evidence:
            continue
        rid = str(rule["id"])
        triggered_ids.add(rid)
        findings.append(
            Finding(
                id=rid,
                title=str(rule["title"]),
                plain_reason=str(rule["plain_reason"]),
                what_it_means=str(rule["what_it_means"]),
                severity=rule.get("severity", "medium"),
                points=float(rule.get("points", 0)),
                category=str(rule.get("category", "general")),
                confidence="high" if not rid.startswith("DEEP_SOURCE_SINK") else "medium",
                is_combination=False,
                forces_high_risk=bool(rule.get("forces_high_risk", False)),
                evidence=evidence,
                source_citation=rule.get("source_citation"),
                lesson_id=rule.get("lesson_id"),
                lesson_title=rule.get("lesson_title"),
                lesson_body=rule.get("lesson_body"),
            )
        )

    for combo in catalogue.get("combinations") or []:
        clauses = combo.get("all_of") or []
        if not clauses:
            continue
        matched_ids: list[str] = []
        all_ok = True
        for clause in clauses:
            rule_any = clause.get("rule_any") or []
            hits = [r for r in rule_any if r in triggered_ids]
            if not hits:
                all_ok = False
                break
            matched_ids.extend(hits)
        if not all_ok:
            continue

        findings.append(
            Finding(
                id=str(combo["id"]),
                title=str(combo["title"]),
                plain_reason=str(combo["plain_reason"]),
                what_it_means=str(combo["what_it_means"]),
                severity=combo.get("severity", "critical"),
                points=float(combo.get("points", 40)),
                category="combination",
                confidence="high",
                is_combination=True,
                forces_high_risk=bool(combo.get("forces_high_risk", True)),
                evidence=[f"Combined indicators: {', '.join(sorted(set(matched_ids)))}"],
                source_citation=combo.get("source_citation"),
                lesson_id=combo.get("lesson_id"),
            )
        )

    severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    findings.sort(
        key=lambda f: (0 if f.is_combination else 1, severity_rank.get(f.severity, 5), -f.points)
    )

    # Rule score: sum of individual + combination points capped at 100
    raw_points = sum(f.points for f in findings)
    rule_score = round(min(max(raw_points, 0.0), 100.0), 1)
    return findings, rule_score


def list_lessons(rules_path: Path) -> list[dict[str, str]]:
    """Return deduplicated short educational lessons defined in the rule catalogue."""
    catalogue = load_catalogue(rules_path, use_cache=False)
    seen: set[str] = set()
    lessons: list[dict[str, str]] = []
    for rule in catalogue.get("rules") or []:
        lid = rule.get("lesson_id")
        if lid and lid not in seen and rule.get("lesson_title") and rule.get("lesson_body"):
            seen.add(lid)
            lessons.append(
                {
                    "id": str(lid),
                    "title": str(rule["lesson_title"]),
                    "body": str(rule["lesson_body"]),
                    "related_rule_id": str(rule["id"]),
                }
            )
    return lessons


def get_catalogue_entry_map(rules_path: Path) -> dict[str, dict[str, Any]]:
    """Return fixed catalogue entries keyed by ID (safe allowlist for LLM explainer)."""
    catalogue = load_catalogue(rules_path, use_cache=False)
    entries: dict[str, dict[str, Any]] = {}
    for section in ("rules", "combinations"):
        for item in catalogue.get(section) or []:
            entries[str(item["id"])] = {
                "id": str(item["id"]),
                "category": str(item.get("category", "combination")),
                "severity": str(item.get("severity", "medium")),
                "title": str(item["title"]),
                "plain_reason": str(item["plain_reason"]),
            }
    return entries

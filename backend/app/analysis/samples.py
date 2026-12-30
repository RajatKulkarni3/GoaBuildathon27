"""Visibly labelled synthetic Sample reports for first-time exploration."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from app.analysis.claims import check_promise_vs_capabilities
from app.analysis.explainer import explain_result
from app.analysis.rules import evaluate_rules
from app.analysis.schemas import (
    AnalysisReport,
    CallPathEvidence,
    DeepAnalysisResult,
    ExtractionResult,
    FeatureContribution,
    HiddenPayloadEvidence,
    ImpersonationCheckResult,
    LibrarySummary,
    ModelOutput,
    NetworkEdge,
    NetworkNode,
    PermissionComparisonItem,
    SourceSinkIndicator,
    ValidationInfo,
)
from app.analysis.scorer import compute_score
from app.core.config import Settings

SAMPLE_DEFS: dict[str, dict[str, object]] = {
    "sample-wedding-scam": {
        "filename": "Wedding_Invitation_2026.apk (Sample)",
        "claimed_type": "wedding_invite",
        "app_name": "Wedding Invite (Synthetic Sample)",
        "package_name": "com.example.sample.invite",
        "permissions": [
            "android.permission.READ_SMS",
            "android.permission.RECEIVE_SMS",
            "android.permission.SEND_SMS",
            "android.permission.BIND_ACCESSIBILITY_SERVICE",
            "android.permission.SYSTEM_ALERT_WINDOW",
            "android.permission.INTERNET",
            "android.permission.RECEIVE_BOOT_COMPLETED",
            "android.permission.READ_CONTACTS",
        ],
        "api_calls": [
            "Landroid/telephony/SmsMessage;->getMessageBody",
            "Landroid/telephony/SmsManager;->sendTextMessage",
            "Ljava/net/HttpURLConnection;->openConnection",
            "Ldalvik/system/DexClassLoader;-><init>",
        ],
        "domains": ["example-sample-invalid.test"],
        "has_accessibility_service": True,
        "has_overlay_permission": True,
        "has_hidden": True,
        "sample_model_prob": 0.91,
    },
    "sample-utility-review": {
        "filename": "Quick_Electricity_Bill.apk (Sample)",
        "claimed_type": "electricity_bill",
        "app_name": "Electricity Bill Helper (Synthetic Sample)",
        "package_name": "com.example.sample.billcheck",
        "permissions": [
            "android.permission.INTERNET",
            "android.permission.READ_CONTACTS",
            "android.permission.ACCESS_FINE_LOCATION",
            "android.permission.RECEIVE_BOOT_COMPLETED",
            "android.permission.READ_CALL_LOG",
        ],
        "api_calls": [
            "Ljava/net/HttpURLConnection;->openConnection",
            "Ljava/lang/Class;->forName",
        ],
        "domains": ["billing-sample.example.test"],
        "has_accessibility_service": False,
        "has_overlay_permission": False,
        "has_hidden": False,
        "sample_model_prob": 0.42,
    },
    "sample-calculator-low": {
        "filename": "Simple_Tip_Calculator.apk (Sample)",
        "claimed_type": "other",
        "app_name": "Simple Tip Calculator (Synthetic Sample)",
        "package_name": "com.example.sample.tipcalc",
        "permissions": [],
        "api_calls": [],
        "domains": [],
        "has_accessibility_service": False,
        "has_overlay_permission": False,
        "has_hidden": False,
        "sample_model_prob": 0.04,
    },
}


def list_sample_summaries() -> list[dict[str, str]]:
    return [
        {
            "id": "sample-wedding-scam",
            "label": "Sample result, not a live analysis",
            "title": "Wedding invitation (High risk example)",
            "description": "Sample result, not a live analysis — hard-coded example of an app claiming to be a wedding invite that can read OTPs and control your screen.",
            "band": "High risk",
        },
        {
            "id": "sample-utility-review",
            "label": "Sample result, not a live analysis",
            "title": "Electricity bill checker (Needs review example)",
            "description": "Sample result, not a live analysis — hard-coded example asking for contacts, location, and call history beyond what a bill viewer needs.",
            "band": "Needs review",
        },
        {
            "id": "sample-calculator-low",
            "label": "Sample result, not a live analysis",
            "title": "Simple calculator (No major indicators found)",
            "description": "Sample result, not a live analysis — hard-coded example with no risky permissions; still includes the official app store reminder.",
            "band": "No major indicators found",
        },
    ]


def build_sample_report(sample_id: str, settings: Settings) -> AnalysisReport:
    """Build a deterministic labelled Sample report from synthetic features."""
    defn = SAMPLE_DEFS.get(sample_id)
    if defn is None:
        raise KeyError(f"Unknown sample_id: {sample_id}")

    has_hidden = bool(defn["has_hidden"])
    extraction = ExtractionResult(
        package_name=str(defn["package_name"]),
        app_name=str(defn["app_name"]),
        version_name="1.0.0-sample",
        min_sdk=24,
        target_sdk=34,
        cert_sha256="sample-synthetic-not-a-real-certificate",
        permissions=list(defn["permissions"]),  # type: ignore[arg-type]
        api_calls=list(defn["api_calls"]),  # type: ignore[arg-type]
        domains=list(defn["domains"]),  # type: ignore[arg-type]
        has_accessibility_service=bool(defn["has_accessibility_service"]),
        has_overlay_permission=bool(defn["has_overlay_permission"]),
        partial=False,
        extractor_used="synthetic_sample",
        deep=DeepAnalysisResult(
            hidden_payloads_status="ok",
            has_hidden_code_signals=has_hidden,
            hidden_payloads=(
                [
                    HiddenPayloadEvidence(
                        kind="embedded_dex",
                        location="assets/update.dat",
                        detail="Synthetic example: hidden DEX signature detected inside assets.",
                    )
                ]
                if has_hidden
                else []
            ),
            impersonation_status="ok",
            impersonation=ImpersonationCheckResult(
                status="ok",
                note="Synthetic sample report — not checked against a real certificate.",
            ),
            reachability_status="ok",
            reachable_paths=(
                [
                    CallPathEvidence(
                        entry_point="Lcom/example/sample/SmsReceiver;->onReceive",
                        sensitive_api="Send SMS (Landroid/telephony/SmsManager;->sendTextMessage)",
                        path=[
                            "Lcom/example/sample/SmsReceiver;->onReceive",
                            "Landroid/telephony/SmsManager;->sendTextMessage",
                        ],
                    )
                ]
                if sample_id == "sample-wedding-scam"
                else []
            ),
            source_sink_status="ok",
            source_sink_indicators=(
                [
                    SourceSinkIndicator(
                        source_category="SMS",
                        source_api="Landroid/telephony/SmsMessage;->getMessageBody",
                        sink_category="Network",
                        sink_api="Ljava/net/HttpURLConnection;->openConnection",
                        via_method="Lcom/example/sample/SmsReceiver;->onReceive",
                        confidence="medium",
                    )
                ]
                if sample_id == "sample-wedding-scam"
                else []
            ),
            library_status="ok",
            libraries=LibrarySummary(
                total_classes=120,
                app_classes=28,
                library_classes=92,
                detected_libraries=["AndroidX", "Kotlin stdlib"],
            ),
        ),
    )

    rules_path = Path(settings.rules_path)
    findings, rule_score = evaluate_rules(extraction, rules_path)
    claim_check = check_promise_vs_capabilities(
        findings,
        claimed_type=str(defn["claimed_type"]),
    )
    prob = float(defn["sample_model_prob"])  # type: ignore[arg-type]
    model_out = ModelOutput(
        available=True,
        model_version="synthetic-sample-preview",
        probability=prob,
        calibrated=False,
        note="Sample only — synthetic feature contributions shown for demonstration.",
        top_contributions=(
            [
                FeatureContribution(
                    feature="READ_SMS",
                    label="Read SMS messages",
                    value=1,
                    contribution=0.42,
                    direction="increases_risk",
                ),
                FeatureContribution(
                    feature="SEND_SMS",
                    label="Send SMS messages",
                    value=1,
                    contribution=0.36,
                    direction="increases_risk",
                ),
                FeatureContribution(
                    feature="RECEIVE_SMS",
                    label="Receive incoming SMS",
                    value=1,
                    contribution=0.25,
                    direction="increases_risk",
                ),
                FeatureContribution(
                    feature="DexClassLoader",
                    label="Dynamic code loading",
                    value=1,
                    contribution=0.19,
                    direction="increases_risk",
                ),
                FeatureContribution(
                    feature="INTERNET",
                    label="Internet access",
                    value=1,
                    contribution=0.05,
                    direction="increases_risk",
                ),
            ]
            if sample_id == "sample-wedding-scam"
            else [
                FeatureContribution(
                    feature="READ_CONTACTS",
                    label="Read contacts",
                    value=1,
                    contribution=0.11,
                    direction="increases_risk",
                ),
                FeatureContribution(
                    feature="READ_CALL_LOG",
                    label="Read call log",
                    value=1,
                    contribution=0.16,
                    direction="increases_risk",
                ),
            ]
            if sample_id == "sample-utility-review"
            else []
        ),
        novelty_warning=False,
        novelty_note="Synthetic sample report.",
    )
    score = compute_score(findings, rule_score, model_out, claim_check, extraction, settings)
    explanation = explain_result(score, findings, claim_check, str(defn["filename"]), settings)

    nodes: list[NetworkNode] = [NetworkNode(id="app", label=str(defn["app_name"]), group="app")]
    edges: list[NetworkEdge] = []
    for p in extraction.permissions[:10]:
        short = p.rsplit(".", 1)[-1]
        nid = f"perm:{short}"
        nodes.append(NetworkNode(id=nid, label=short, group="permission"))
        edges.append(NetworkEdge(source="app", target=nid, label="requests"))
    for a in extraction.api_calls[:6]:
        short = a.split(";->")[-1]
        nid = f"api:{short}"
        nodes.append(NetworkNode(id=nid, label=short, group="api"))
        edges.append(NetworkEdge(source="app", target=nid, label="calls"))
    for d in extraction.domains[:4]:
        nid = f"dom:{d}"
        nodes.append(NetworkNode(id=nid, label=d, group="domain"))
        edges.append(NetworkEdge(source="app", target=nid, label="references"))

    perm_cmp = [
        PermissionComparisonItem(
            permission=p,
            short_name=p.rsplit(".", 1)[-1],
            benign_rate=0.05 if "SMS" in p or "ACCESSIBILITY" in p else 0.25,
            malware_rate=0.72 if "SMS" in p else 0.45,
            in_this_app=True,
        )
        for p in extraction.permissions[:8]
    ]

    return AnalysisReport(
        id=sample_id,
        created_at=datetime.now(UTC).isoformat(),
        filename=str(defn["filename"]),
        is_sample=True,
        sample_label="Sample",
        app_name=str(defn["app_name"]),
        package_name=str(defn["package_name"]),
        version_name="1.0.0-sample",
        min_sdk=24,
        target_sdk=34,
        cert_sha256="sample-synthetic-not-a-real-certificate",
        duration_ms=42,
        validation=ValidationInfo(
            sha256="0" * 64,
            file_size_bytes=0,
            uncompressed_size_bytes=0,
            entry_count=0,
            compression_ratio=1.0,
            has_manifest=True,
            dex_count=1,
            native_lib_count=0,
        ),
        score=score,
        explanation=explanation,
        findings=findings,
        claim_check=claim_check,
        model=model_out,
        deep_analysis=extraction.deep,
        permissions=extraction.permissions,
        api_calls=extraction.api_calls,
        domains=extraction.domains,
        permission_comparison=perm_cmp,
        network_nodes=nodes,
        network_edges=edges,
        extractor_used="synthetic_sample",
    )

"""Canonical Pydantic schemas for extraction, findings, scoring, and reports."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

RiskBand = Literal["High risk", "Needs review", "No major indicators found"]
Severity = Literal["critical", "high", "medium", "low", "info"]
Confidence = Literal["high", "medium", "low"]
AnalyserStatus = Literal["ok", "partial", "could_not_analyse", "not_run"]


class ValidationInfo(BaseModel):
    sha256: str
    file_size_bytes: int
    uncompressed_size_bytes: int
    entry_count: int
    compression_ratio: float
    has_manifest: bool
    dex_count: int
    native_lib_count: int


class PermissionInfo(BaseModel):
    name: str
    short_name: str
    is_dangerous: bool = False
    library_owned: bool = False


class CallPathEvidence(BaseModel):
    entry_point: str
    sensitive_api: str
    path: list[str] = Field(default_factory=list)
    note: str = "Static heuristic: the code can reach this API; this does not prove it runs."


class SourceSinkIndicator(BaseModel):
    source_category: str
    source_api: str
    sink_category: str
    sink_api: str
    via_method: str
    confidence: Confidence = "medium"
    disclaimer: str = "Heuristic co-occurrence indicator, not full taint analysis."


class HiddenPayloadEvidence(BaseModel):
    kind: Literal[
        "embedded_apk",
        "embedded_dex",
        "high_entropy_asset",
        "packer_marker",
        "reflection",
        "dynamic_load",
    ]
    location: str
    detail: str
    entropy: float | None = None


class ImpersonationCheckResult(BaseModel):
    status: AnalyserStatus = "ok"
    matched_brand: str | None = None
    matched_package: str | None = None
    match_reason: str | None = None
    cert_mismatch: bool = False
    cert_verified_in_registry: bool = False
    note: str = "No impersonation match found against the local verified-sources registry."


class LibrarySummary(BaseModel):
    total_classes: int = 0
    app_classes: int = 0
    library_classes: int = 0
    detected_libraries: list[str] = Field(default_factory=list)


class DeepAnalysisResult(BaseModel):
    hidden_payloads_status: AnalyserStatus = "ok"
    hidden_payloads: list[HiddenPayloadEvidence] = Field(default_factory=list)
    has_hidden_code_signals: bool = False

    impersonation_status: AnalyserStatus = "ok"
    impersonation: ImpersonationCheckResult = Field(default_factory=ImpersonationCheckResult)

    reachability_status: AnalyserStatus = "ok"
    reachable_paths: list[CallPathEvidence] = Field(default_factory=list)

    source_sink_status: AnalyserStatus = "ok"
    source_sink_indicators: list[SourceSinkIndicator] = Field(default_factory=list)

    library_status: AnalyserStatus = "ok"
    libraries: LibrarySummary = Field(default_factory=LibrarySummary)


class ExtractionResult(BaseModel):
    """Normalized static extraction output produced by extractor subprocess or fixtures."""

    package_name: str | None = None
    app_name: str | None = None
    version_name: str | None = None
    version_code: str | None = None
    min_sdk: int | None = None
    target_sdk: int | None = None

    cert_sha256: str | None = None
    cert_subject: str | None = None
    icon_sha256: str | None = None

    permissions: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    receivers: list[str] = Field(default_factory=list)
    providers: list[str] = Field(default_factory=list)
    intent_actions: list[str] = Field(default_factory=list)
    api_calls: list[str] = Field(default_factory=list)
    commands: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    urls: list[str] = Field(default_factory=list)
    classes: list[str] = Field(default_factory=list)

    has_accessibility_service: bool = False
    has_notification_listener: bool = False
    has_device_admin: bool = False
    has_overlay_permission: bool = False
    has_install_packages_permission: bool = False

    # Extraction quality flags
    partial: bool = False
    extractor_used: str = "unknown"
    errors: list[str] = Field(default_factory=list)

    # Deep static analysis (populated by deep_analysers)
    deep: DeepAnalysisResult = Field(default_factory=DeepAnalysisResult)


class Finding(BaseModel):
    id: str
    title: str
    plain_reason: str
    what_it_means: str
    severity: Severity
    points: float
    category: str
    confidence: Confidence = "high"
    is_combination: bool = False
    forces_high_risk: bool = False
    evidence: list[str] = Field(default_factory=list)
    source_citation: str | None = None
    lesson_id: str | None = None
    lesson_title: str | None = None
    lesson_body: str | None = None


class ClaimContradiction(BaseModel):
    finding_id: str
    capability_label: str
    sentence: str


class ClaimCheckResult(BaseModel):
    claimed_type: str = "not_sure"
    claimed_label: str = "Not sure"
    message_hint_detected: str | None = None
    contradictions: list[ClaimContradiction] = Field(default_factory=list)
    score_adjustment: float = 0.0
    note: str = "A matching claim never lowers the risk score; contradictions raise concern."
    proof_status: Literal["not_run", "observed_match", "nothing_observed"] = "not_run"
    proof_note: str = (
        "Bait OTP dynamic check did not run (static analysis only). "
        "Encryption, pinning, or delays can hide forwarding even in a sandbox."
    )


class FeatureContribution(BaseModel):
    feature: str
    label: str
    value: int
    contribution: float
    direction: Literal["increases_risk", "decreases_risk", "neutral"]


class NearestExample(BaseModel):
    id: str
    label: str
    similarity: float
    top_shared_features: list[str] = Field(default_factory=list)


class ModelOutput(BaseModel):
    available: bool = False
    model_version: str | None = None
    probability: float | None = None
    calibrated: bool = False
    note: str = ""
    top_contributions: list[FeatureContribution] = Field(default_factory=list)
    novelty_warning: bool = False
    novelty_score: float | None = None
    novelty_note: str = ""
    nearest_examples: list[NearestExample] = Field(default_factory=list)


class ScoreBreakdown(BaseModel):
    total_score: float
    rule_score: float
    model_score_component: float | None = None
    rule_weight: float
    model_weight: float
    claim_bonus: float = 0.0
    band: RiskBand
    forced_by_combination: str | None = None
    incomplete_parse_guard: bool = False
    hidden_code_guard: bool = False
    weights_note: str = "Starting weights (0.6 rule / 0.4 model) and thresholds (70 / 35) are configurable and documented as heuristic starting values."


class ExplanationOutput(BaseModel):
    provider: Literal["template", "gemini", "gemini_fallback_template"] = "template"
    headline: str
    summary: str
    top_reasons: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    official_store_reminder: str = "Never install apps sent over WhatsApp, SMS, or email. Always install banking and utility apps only from the official app store."
    share_summary: str = ""


class SandboxSummary(BaseModel):
    enabled: bool = False
    status: Literal["did_not_run", "nothing_observed", "suspicious_observed"] = "did_not_run"
    reason: str = "Optional sandbox lab is disabled by default. Static analysis only was performed."
    observed_events: list[str] = Field(default_factory=list)


class PermissionComparisonItem(BaseModel):
    permission: str
    short_name: str
    benign_rate: float | None = None
    malware_rate: float | None = None
    in_this_app: bool = True


class NetworkNode(BaseModel):
    id: str
    label: str
    group: Literal["app", "permission", "api", "domain"]


class NetworkEdge(BaseModel):
    source: str
    target: str
    label: str


class AnalysisReport(BaseModel):
    """Complete self-contained report returned by GET /api/scans/{id} and exports."""

    id: str
    created_at: str
    filename: str
    is_sample: bool = False
    sample_label: str | None = None

    app_name: str | None = None
    package_name: str | None = None
    version_name: str | None = None
    min_sdk: int | None = None
    target_sdk: int | None = None
    cert_sha256: str | None = None
    duration_ms: int = 0

    validation: ValidationInfo | None = None
    score: ScoreBreakdown
    explanation: ExplanationOutput
    findings: list[Finding] = Field(default_factory=list)
    claim_check: ClaimCheckResult = Field(default_factory=ClaimCheckResult)
    model: ModelOutput = Field(default_factory=ModelOutput)
    deep_analysis: DeepAnalysisResult = Field(default_factory=DeepAnalysisResult)
    sandbox: SandboxSummary = Field(default_factory=SandboxSummary)

    # Raw structured evidence for Expert view
    permissions: list[str] = Field(default_factory=list)
    intent_actions: list[str] = Field(default_factory=list)
    api_calls: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    permission_comparison: list[PermissionComparisonItem] = Field(default_factory=list)
    network_nodes: list[NetworkNode] = Field(default_factory=list)
    network_edges: list[NetworkEdge] = Field(default_factory=list)
    extraction_errors: list[str] = Field(default_factory=list)
    extractor_used: str = "unknown"

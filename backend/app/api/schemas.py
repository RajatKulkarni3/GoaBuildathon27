"""Pydantic API request/response schemas (exported to OpenAPI TypeScript types)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.analysis.schemas import AnalysisReport


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    stage: str
    wifi_mode: bool = False
    llm_enabled: bool = False
    model_available: bool = False
    sandbox_enabled: bool = False


class ScanSummary(BaseModel):
    id: str
    created_at: str
    status: str
    stage_label: str
    error_message: str | None = None
    filename: str
    app_name: str | None = None
    package_name: str | None = None
    claimed_type: str | None = None
    is_sample: bool = False
    score: float | None = None
    band: str | None = None
    partial_analysis: bool = False
    duration_ms: int | None = None


class ScanListResponse(BaseModel):
    items: list[ScanSummary] = Field(default_factory=list)
    total: int = 0


class ScanDetailResponse(BaseModel):
    id: str
    status: str
    stage_label: str
    error_message: str | None = None
    report: AnalysisReport | None = None


class SampleSummary(BaseModel):
    id: str
    label: str
    title: str
    description: str
    band: str


class ClaimOption(BaseModel):
    id: str
    label: str


class LessonItem(BaseModel):
    id: str
    title: str
    body: str
    related_rule_id: str


class HelplineResponse(BaseModel):
    country_code: str
    country_name: str
    emergency_number: str
    emergency_label: str
    portal_url: str
    portal_label: str
    source_note: str
    steps: list[str]


class AnalyticsBucket(BaseModel):
    label: str
    count: int


class TimePoint(BaseModel):
    date: str
    count: int


class HeatmapCell(BaseModel):
    permission: str
    band: str
    count: int


class AnalyticsResponse(BaseModel):
    total_scans: int = 0
    band_distribution: list[AnalyticsBucket] = Field(default_factory=list)
    scans_over_time: list[TimePoint] = Field(default_factory=list)
    top_findings: list[AnalyticsBucket] = Field(default_factory=list)
    permission_heatmap: list[HeatmapCell] = Field(default_factory=list)
    note: str = "Computed only from real completed scans stored on this computer."


class ModelInfoResponse(BaseModel):
    available: bool
    message: str
    metrics: dict[str, object] | None = None


class SandboxStatusResponse(BaseModel):
    enabled: bool
    isolation_passed: bool
    checks: dict[str, bool]
    reasons: list[str]


class PairingCreateResponse(BaseModel):
    code: str
    expires_at: str
    wifi_mode: bool
    warning: str


class PairingExchangeRequest(BaseModel):
    code: str
    device_label: str = "Android phone"


class PairingExchangeResponse(BaseModel):
    token: str
    token_id: str
    warning: str


class PairingRevokeRequest(BaseModel):
    token_id: str

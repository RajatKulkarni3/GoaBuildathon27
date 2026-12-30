"""FastAPI REST API routes for Vigil (APK Risk Analyser)."""

from __future__ import annotations

import json
import os
import secrets
from collections import Counter, defaultdict
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.analysis.claims import list_claim_options
from app.analysis.exports import render_html_report
from app.analysis.model_runner import load_model_metadata
from app.analysis.pipeline import process_scan_job
from app.analysis.rules import list_lessons
from app.analysis.samples import build_sample_report, list_sample_summaries
from app.analysis.sandbox import check_sandbox_isolation
from app.analysis.schemas import AnalysisReport
from app.api.schemas import (
    AnalyticsBucket,
    AnalyticsResponse,
    ClaimOption,
    HeatmapCell,
    HelplineResponse,
    LessonItem,
    ModelInfoResponse,
    PairingCreateResponse,
    PairingExchangeRequest,
    PairingExchangeResponse,
    PairingRevokeRequest,
    SampleSummary,
    SandboxStatusResponse,
    ScanDetailResponse,
    ScanListResponse,
    ScanSummary,
    TimePoint,
)
from app.core.config import get_settings
from app.core.helplines import get_helpline, list_helplines
from app.core.security import (
    check_pairing_rate_limit,
    create_pairing_code,
    exchange_pairing_code,
    require_wifi_auth,
    revoke_token,
)
from app.db.models import ScanRecord
from app.db.session import get_session

router = APIRouter(prefix="/api")


def _safe_display_filename(raw: str | None) -> str:
    if not raw:
        return "uploaded.apk"
    base = os.path.basename(raw.replace("\\", "/")).strip()
    return base[:160] or "uploaded.apk"


async def _stream_upload_to_temp(
    upload: UploadFile, upload_dir: Path, max_bytes: int
) -> tuple[Path, int]:
    """Stream an upload to a random temp file, enforcing max_bytes without buffering whole file in RAM."""
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_path = upload_dir / f"tmp-{secrets.token_hex(16)}.upload"
    total = 0
    chunk_size = 1024 * 1024
    try:
        with temp_path.open("wb") as handle:
            while True:
                chunk = await upload.read(chunk_size)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=(
                            f"This file is larger than the {max_bytes // (1024 * 1024)} MB limit. "
                            "Nothing was installed or opened."
                        ),
                    )
                handle.write(chunk)
    except Exception:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
        raise
    return temp_path, total


def _record_to_summary(record: ScanRecord) -> ScanSummary:
    return ScanSummary(
        id=record.id,
        created_at=record.created_at.isoformat(),
        status=record.status,
        stage_label=record.stage_label,
        error_message=record.error_message,
        filename=record.filename,
        app_name=record.app_name,
        package_name=record.package_name,
        claimed_type=record.claimed_type,
        is_sample=record.is_sample,
        score=record.score,
        band=record.band,
        partial_analysis=record.partial_analysis,
        duration_ms=record.duration_ms,
    )


@router.get("/claims", response_model=list[ClaimOption], tags=["meta"])
def get_claims() -> list[ClaimOption]:
    """Return Promise vs. Proof claim options."""
    return [ClaimOption(**item) for item in list_claim_options()]


@router.get("/lessons", response_model=list[LessonItem], tags=["meta"])
def get_lessons() -> list[LessonItem]:
    """Return short educational lessons from the rule catalogue."""
    settings = get_settings()
    return [LessonItem(**item) for item in list_lessons(settings.rules_path)]


@router.get("/helplines", response_model=HelplineResponse, tags=["meta"])
def get_helpline_info(country: str = Query(default="IN", max_length=4)) -> HelplineResponse:
    """Return official emergency fraud helpline config for the given country code."""
    info = get_helpline(country)
    return HelplineResponse(
        country_code=info.country_code,
        country_name=info.country_name,
        emergency_number=info.emergency_number,
        emergency_label=info.emergency_label,
        portal_url=info.portal_url,
        portal_label=info.portal_label,
        source_note=info.source_note,
        steps=list(info.steps),
    )


@router.get("/helplines/all", response_model=list[HelplineResponse], tags=["meta"])
def get_all_helplines() -> list[HelplineResponse]:
    return [
        HelplineResponse(
            country_code=info.country_code,
            country_name=info.country_name,
            emergency_number=info.emergency_number,
            emergency_label=info.emergency_label,
            portal_url=info.portal_url,
            portal_label=info.portal_label,
            source_note=info.source_note,
            steps=list(info.steps),
        )
        for info in list_helplines()
    ]


@router.get("/samples", response_model=list[SampleSummary], tags=["samples"])
def get_samples() -> list[SampleSummary]:
    """List visibly labelled synthetic Sample reports."""
    return [SampleSummary(**item) for item in list_sample_summaries()]


@router.get("/samples/{sample_id}", response_model=AnalysisReport, tags=["samples"])
def get_sample_detail(sample_id: str) -> AnalysisReport:
    settings = get_settings()
    try:
        return build_sample_report(sample_id, settings)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Sample report not found.") from exc


@router.post(
    "/scans",
    response_model=ScanSummary,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["scans"],
    dependencies=[Depends(require_wifi_auth)],
)
async def create_scan(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    claimed_type: str | None = Form(default=None),
    pasted_message: str | None = Form(default=None),
    sync: bool = Query(default=False),
    session: Session = Depends(get_session),
) -> ScanSummary:
    """Upload an APK for static analysis. Original APK is deleted after processing."""
    settings = get_settings()
    filename = _safe_display_filename(file.filename)
    temp_path, size_bytes = await _stream_upload_to_temp(
        file, settings.upload_dir, settings.max_upload_bytes
    )

    record = ScanRecord(
        filename=filename,
        file_size_bytes=size_bytes,
        claimed_type=(claimed_type or "not_sure").strip().lower()[:40],
        status="queued",
        stage_label="Waiting to start...",
    )
    session.add(record)
    session.commit()
    session.refresh(record)

    if sync:
        process_scan_job(
            scan_id=record.id,
            temp_path=temp_path,
            filename=filename,
            settings=settings,
            claimed_type=claimed_type,
            pasted_message=pasted_message,
            database_url=settings.database_url,
        )
        session.expire_all()
        updated = session.get(ScanRecord, record.id)
        assert updated is not None
        return _record_to_summary(updated)

    background_tasks.add_task(
        process_scan_job,
        record.id,
        temp_path,
        filename,
        settings,
        claimed_type,
        pasted_message,
        settings.database_url,
    )
    return _record_to_summary(record)


@router.post(
    "/scans/batch",
    response_model=list[ScanSummary],
    status_code=status.HTTP_202_ACCEPTED,
    tags=["scans"],
    dependencies=[Depends(require_wifi_auth)],
)
async def create_batch_scans(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    claimed_type: str | None = Form(default=None),
    session: Session = Depends(get_session),
) -> list[ScanSummary]:
    """Queue up to 10 APKs for static batch analysis."""
    if len(files) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload at most 10 app files in one batch.",
        )
    settings = get_settings()
    summaries: list[ScanSummary] = []
    for upload in files:
        filename = _safe_display_filename(upload.filename)
        temp_path, size_bytes = await _stream_upload_to_temp(
            upload, settings.upload_dir, settings.max_upload_bytes
        )
        record = ScanRecord(
            filename=filename,
            file_size_bytes=size_bytes,
            claimed_type=(claimed_type or "not_sure").strip().lower()[:40],
            status="queued",
            stage_label="Waiting in batch queue...",
        )
        session.add(record)
        session.commit()
        session.refresh(record)
        background_tasks.add_task(
            process_scan_job,
            record.id,
            temp_path,
            filename,
            settings,
            claimed_type,
            None,
            settings.database_url,
        )
        summaries.append(_record_to_summary(record))
    return summaries


@router.get(
    "/scans",
    response_model=ScanListResponse,
    tags=["scans"],
    dependencies=[Depends(require_wifi_auth)],
)
def list_scans(
    q: str | None = Query(default=None, max_length=120),
    band: str | None = Query(default=None, max_length=40),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> ScanListResponse:
    """List past scans with optional search and risk band filter without loading report JSON blobs."""
    stmt = (
        select(
            ScanRecord.id,
            ScanRecord.created_at,
            ScanRecord.status,
            ScanRecord.stage_label,
            ScanRecord.error_message,
            ScanRecord.filename,
            ScanRecord.app_name,
            ScanRecord.package_name,
            ScanRecord.claimed_type,
            ScanRecord.is_sample,
            ScanRecord.score,
            ScanRecord.band,
            ScanRecord.partial_analysis,
            ScanRecord.duration_ms,
        ).order_by(ScanRecord.created_at.desc())  # type: ignore[attr-defined]
    )
    if band and band.strip():
        stmt = stmt.where(ScanRecord.band == band.strip())
    rows = list(session.exec(stmt).all())

    if q and q.strip():
        needle = q.strip().lower()
        rows = [
            r
            for r in rows
            if needle in (r.filename or "").lower()
            or needle in (r.app_name or "").lower()
            or needle in (r.package_name or "").lower()
        ]

    total = len(rows)
    page = rows[offset : offset + limit]
    return ScanListResponse(
        items=[
            ScanSummary(
                id=r.id,
                created_at=r.created_at.isoformat(),
                status=r.status,
                stage_label=r.stage_label,
                error_message=r.error_message,
                filename=r.filename,
                app_name=r.app_name,
                package_name=r.package_name,
                claimed_type=r.claimed_type,
                is_sample=r.is_sample,
                score=r.score,
                band=r.band,
                partial_analysis=r.partial_analysis,
                duration_ms=r.duration_ms,
            )
            for r in page
        ],
        total=total,
    )


@router.get(
    "/scans/{scan_id}",
    response_model=ScanDetailResponse,
    tags=["scans"],
    dependencies=[Depends(require_wifi_auth)],
)
def get_scan(scan_id: str, session: Session = Depends(get_session)) -> ScanDetailResponse:
    """Return scan job status and full report once finished."""
    if scan_id.startswith("sample-"):
        settings = get_settings()
        try:
            report = build_sample_report(scan_id, settings)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Sample report not found.") from exc
        return ScanDetailResponse(
            id=scan_id, status="done", stage_label="Sample report", report=report
        )

    record = session.get(ScanRecord, scan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Scan report not found.")

    report = AnalysisReport.model_validate_json(record.report_json) if record.report_json else None
    return ScanDetailResponse(
        id=record.id,
        status=record.status,
        stage_label=record.stage_label,
        error_message=record.error_message,
        report=report,
    )


@router.get(
    "/scans/{scan_id}/export",
    tags=["scans"],
    dependencies=[Depends(require_wifi_auth)],
)
def export_scan(
    scan_id: str,
    format: str = Query(default="json", pattern="^(json|html)$"),
    session: Session = Depends(get_session),
) -> Response:
    """Export a completed scan report as JSON or XSS-escaped print-ready HTML."""
    detail = get_scan(scan_id, session)
    if detail.report is None:
        raise HTTPException(status_code=409, detail="Report is not ready for export yet.")

    if format == "html":
        html_body = render_html_report(detail.report)
        return HTMLResponse(
            content=html_body,
            headers={
                "Content-Disposition": f'inline; filename="vigil-report-{scan_id[:16]}.html"',
                "X-Content-Type-Options": "nosniff",
            },
        )
    return Response(
        content=detail.report.model_dump_json(indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="vigil-report-{scan_id[:16]}.json"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete(
    "/scans/{scan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["scans"],
    dependencies=[Depends(require_wifi_auth)],
)
def delete_scan(scan_id: str, session: Session = Depends(get_session)) -> Response:
    record = session.get(ScanRecord, scan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Scan report not found.")
    session.delete(record)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/analytics",
    response_model=AnalyticsResponse,
    tags=["analytics"],
    dependencies=[Depends(require_wifi_auth)],
)
def get_analytics(session: Session = Depends(get_session)) -> AnalyticsResponse:
    """Aggregate real completed scans for Expert view Analytics charts."""
    rows = list(
        session.exec(
            select(ScanRecord).where(ScanRecord.status == "done", ScanRecord.is_sample == False)  # noqa: E712
        ).all()
    )
    band_counts: Counter[str] = Counter()
    date_counts: Counter[str] = Counter()
    finding_counts: Counter[str] = Counter()
    heatmap: dict[tuple[str, str], int] = defaultdict(int)

    for row in rows:
        band = row.band or "Unknown"
        band_counts[band] += 1
        date_counts[row.created_at.strftime("%Y-%m-%d")] += 1
        if row.report_json:
            try:
                data = json.loads(row.report_json)
                for f in data.get("findings") or []:
                    if f.get("severity") != "info":
                        finding_counts[str(f.get("title") or f.get("id"))] += 1
                for perm in (data.get("permissions") or [])[:15]:
                    short = str(perm).rsplit(".", 1)[-1]
                    heatmap[(short, band)] += 1
            except json.JSONDecodeError:
                pass

    ordered_bands = ["High risk", "Needs review", "No major indicators found"]
    band_dist = [AnalyticsBucket(label=b, count=band_counts.get(b, 0)) for b in ordered_bands]
    over_time = [TimePoint(date=d, count=c) for d, c in sorted(date_counts.items())]
    top_findings = [AnalyticsBucket(label=k, count=v) for k, v in finding_counts.most_common(10)]
    top_perms = {p for (p, _), _ in sorted(heatmap.items(), key=lambda x: -x[1])[:12]}
    heatmap_cells = [
        HeatmapCell(permission=p, band=b, count=c)
        for (p, b), c in sorted(heatmap.items())
        if p in top_perms
    ]
    return AnalyticsResponse(
        total_scans=len(rows),
        band_distribution=band_dist,
        scans_over_time=over_time,
        top_findings=top_findings,
        permission_heatmap=heatmap_cells,
    )


@router.get(
    "/model",
    response_model=ModelInfoResponse,
    tags=["model"],
    dependencies=[Depends(require_wifi_auth)],
)
def get_model_info() -> ModelInfoResponse:
    """Return real trained model metrics & evaluation charts data (never fabricated)."""
    settings = get_settings()
    metrics = load_model_metadata(settings.models_dir)
    if metrics is None:
        return ModelInfoResponse(
            available=False,
            message=(
                "No trained ML model artifact found in models/ yet. "
                "Run `uv run python ml/download.py && uv run python ml/prepare.py && uv run python ml/train.py` "
                "to train on Drebin-215."
            ),
            metrics=None,
        )
    return ModelInfoResponse(
        available=True,
        message="Trained on Drebin-215 (2010–2012 collection). Results do not show current banking trojan detection.",
        metrics=metrics,
    )


@router.get("/sandbox/status", response_model=SandboxStatusResponse, tags=["sandbox"])
def get_sandbox_status() -> SandboxStatusResponse:
    """Report optional P3 dynamic sandbox lab isolation status honestly."""
    settings = get_settings()
    res = check_sandbox_isolation(sandbox_enabled=settings.sandbox_enabled)
    return SandboxStatusResponse(
        enabled=settings.sandbox_enabled,
        isolation_passed=res.passed,
        checks=res.checks,
        reasons=res.reasons,
    )


@router.post("/pairing/create", response_model=PairingCreateResponse, tags=["pairing"])
def create_pairing(
    request: Request, session: Session = Depends(get_session)
) -> PairingCreateResponse:
    """Create a short-lived single-use pairing code (allowed only from localhost)."""
    client_host = request.client.host if request.client else ""
    if client_host not in {"127.0.0.1", "::1", "localhost", "testclient"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pairing codes can only be created directly on the host computer.",
        )
    settings = get_settings()
    code, expires_at = create_pairing_code(session, ttl_seconds=settings.pairing_code_ttl_seconds)
    return PairingCreateResponse(
        code=code,
        expires_at=expires_at.isoformat(),
        wifi_mode=settings.wifi_mode,
        warning=(
            "Trusted Wi-Fi networks only: without HTTPS, traffic and tokens on your local "
            "network could be read by others. Prefer USB mode when possible."
        ),
    )


@router.post("/pairing/exchange", response_model=PairingExchangeResponse, tags=["pairing"])
def exchange_pairing(
    request: Request,
    payload: PairingExchangeRequest,
    session: Session = Depends(get_session),
) -> PairingExchangeResponse:
    """Exchange a single-use pairing code for a revocable bearer token (rate-limited)."""
    client_host = request.client.host if request.client else "unknown"
    check_pairing_rate_limit(client_host)
    raw_token, token_id = exchange_pairing_code(session, payload.code, payload.device_label)
    return PairingExchangeResponse(
        token=raw_token,
        token_id=token_id,
        warning="Trusted networks only. Store this token safely and revoke it when done.",
    )


@router.post(
    "/pairing/revoke",
    tags=["pairing"],
    dependencies=[Depends(require_wifi_auth)],
)
def revoke_pairing(
    payload: PairingRevokeRequest, session: Session = Depends(get_session)
) -> dict[str, bool]:
    ok = revoke_token(session, payload.token_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Token not found.")
    return {"revoked": True}

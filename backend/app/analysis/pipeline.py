"""End-to-end static analysis pipeline & background job runner.

Always deletes uploaded temporary APK files in a finally block, on success or failure.
"""

from __future__ import annotations

import os
import time
from datetime import UTC, datetime
from pathlib import Path

from sqlmodel import Session

from app.analysis.claims import check_promise_vs_capabilities
from app.analysis.explainer import explain_result
from app.analysis.extractor import extract_apk
from app.analysis.model_runner import run_model_inference
from app.analysis.rules import evaluate_rules, get_catalogue_entry_map
from app.analysis.schemas import (
    AnalysisReport,
    ExtractionResult,
    NetworkEdge,
    NetworkNode,
    SandboxSummary,
    ValidationInfo,
)
from app.analysis.scorer import compute_score
from app.analysis.validator import ValidationError, validate_apk_file
from app.core.config import Settings
from app.db.models import ScanRecord
from app.db.session import get_engine


def cleanup_leftover_uploads(upload_dir: Path) -> int:
    """Remove any orphaned temporary upload files left behind after a crash or restart."""
    if not upload_dir.is_dir():
        return 0
    removed = 0
    for item in upload_dir.glob("tmp-*.upload"):
        try:
            if item.is_file():
                item.unlink(missing_ok=True)
                removed += 1
        except OSError:
            pass
    return removed


def recover_stuck_jobs(database_url: str) -> int:
    """Mark jobs left in non-terminal states after a server restart as failed cleanly."""
    from sqlmodel import select

    stuck_states = ("queued", "validating", "extracting", "analysing", "scoring")
    engine = get_engine(database_url)
    recovered = 0
    with Session(engine) as session:
        rows = list(session.exec(select(ScanRecord)).all())
        for row in rows:
            if row.status in stuck_states:
                row.status = "failed"
                row.stage_label = "Interrupted by server restart"
                row.error_message = (
                    "The server restarted while checking this file. Please upload the file again."
                )
                row.updated_at = datetime.now(UTC)
                session.add(row)
                recovered += 1
        if recovered:
            session.commit()
    return recovered


def _update_status(
    session: Session,
    record: ScanRecord,
    status: str,
    stage_label: str,
    error_message: str | None = None,
) -> bool:
    if session.get(ScanRecord, record.id) is None:
        return False
    record.status = status
    record.stage_label = stage_label
    record.updated_at = datetime.now(UTC)
    if error_message is not None:
        record.error_message = error_message
    session.add(record)
    session.commit()
    return True


def _build_network_graph(
    extraction: ExtractionResult,
) -> tuple[list[NetworkNode], list[NetworkEdge]]:
    app_label = extraction.app_name or extraction.package_name or "This app"
    nodes: list[NetworkNode] = [NetworkNode(id="app", label=app_label, group="app")]
    edges: list[NetworkEdge] = []
    for perm in extraction.permissions[:15]:
        short = perm.rsplit(".", 1)[-1]
        nid = f"perm:{short}"
        nodes.append(NetworkNode(id=nid, label=short, group="permission"))
        edges.append(NetworkEdge(source="app", target=nid, label="requests"))
    for api in extraction.api_calls[:10]:
        if any(
            k in api
            for k in (
                "Sms",
                "Telephony",
                "HttpURLConnection",
                "OkHttp",
                "DexClassLoader",
                "Runtime;->exec",
                "Accessibility",
                "ContentResolver",
            )
        ):
            short = api.split(";->")[-1][:40]
            nid = f"api:{short}"
            if not any(n.id == nid for n in nodes):
                nodes.append(NetworkNode(id=nid, label=short, group="api"))
                edges.append(NetworkEdge(source="app", target=nid, label="calls"))
    for domain in extraction.domains[:8]:
        nid = f"dom:{domain}"
        nodes.append(NetworkNode(id=nid, label=domain, group="domain"))
        edges.append(NetworkEdge(source="app", target=nid, label="references"))
    return nodes, edges


def analyze_apk_file(
    apk_path: Path,
    filename: str,
    settings: Settings,
    scan_id: str = "cli-scan",
    claimed_type: str | None = None,
    pasted_message: str | None = None,
    precomputed_validation: ValidationInfo | None = None,
) -> AnalysisReport:
    """Run full static pipeline on an APK file on disk without persisting or executing it."""
    started = time.perf_counter()
    validation = precomputed_validation or validate_apk_file(apk_path, filename, settings)
    extraction = extract_apk(apk_path, settings)

    findings, rule_score = evaluate_rules(extraction, settings.rules_path)
    claim_check = check_promise_vs_capabilities(
        findings,
        claimed_type=claimed_type,
        pasted_message=pasted_message,
    )
    model_output, perm_comparison = run_model_inference(extraction, settings.models_dir)
    score = compute_score(findings, rule_score, model_output, claim_check, extraction, settings)
    catalogue_map = get_catalogue_entry_map(settings.rules_path)
    explanation = explain_result(
        score=score,
        findings=findings,
        claim_check=claim_check,
        filename=filename,
        settings=settings,
        catalogue_map=catalogue_map,
    )
    nodes, edges = _build_network_graph(extraction)
    duration_ms = int((time.perf_counter() - started) * 1000)

    sandbox_summary = SandboxSummary(
        enabled=settings.sandbox_enabled,
        status="did_not_run",
        reason=(
            "Dynamic sandbox did not run automatically (requires explicit user action and passing isolation checks)."
            if settings.sandbox_enabled
            else "Optional sandbox lab is disabled by default. Static analysis only was performed."
        ),
    )

    return AnalysisReport(
        id=scan_id,
        created_at=datetime.now(UTC).isoformat(),
        filename=filename,
        is_sample=False,
        app_name=extraction.app_name,
        package_name=extraction.package_name,
        version_name=extraction.version_name,
        min_sdk=extraction.min_sdk,
        target_sdk=extraction.target_sdk,
        cert_sha256=extraction.cert_sha256,
        duration_ms=duration_ms,
        validation=validation,
        score=score,
        explanation=explanation,
        findings=findings,
        claim_check=claim_check,
        model=model_output,
        deep_analysis=extraction.deep,
        sandbox=sandbox_summary,
        permissions=extraction.permissions,
        intent_actions=extraction.intent_actions,
        api_calls=extraction.api_calls[:200],
        domains=extraction.domains[:100],
        permission_comparison=perm_comparison,
        network_nodes=nodes,
        network_edges=edges,
        extraction_errors=extraction.errors,
        extractor_used=extraction.extractor_used,
    )


def _safe_unlink(path: Path) -> None:
    try:
        if path.exists():
            os.unlink(path)
    except OSError:
        pass


def process_scan_job(
    scan_id: str,
    temp_path: Path,
    filename: str,
    settings: Settings,
    claimed_type: str | None = None,
    pasted_message: str | None = None,
    database_url: str | None = None,
) -> None:
    """Background worker entrypoint that runs the pipeline and always deletes temp_path."""
    engine = get_engine(database_url or settings.database_url)
    try:
        with Session(engine) as session:
            record = session.get(ScanRecord, scan_id)
            if record is None:
                return

            try:
                if not _update_status(
                    session, record, "validating", "Checking that the file is safe to open..."
                ):
                    return
                validation = validate_apk_file(temp_path, filename, settings)
                record.sha256 = validation.sha256
                record.file_size_bytes = validation.file_size_bytes
                session.add(record)
                session.commit()

                if not _update_status(
                    session, record, "extracting", "Reading what the app asks to do..."
                ):
                    return
                report = analyze_apk_file(
                    apk_path=temp_path,
                    filename=filename,
                    settings=settings,
                    scan_id=scan_id,
                    claimed_type=claimed_type,
                    pasted_message=pasted_message,
                    precomputed_validation=validation,
                )

                # Guard against scan deleted while background analysis was running
                session.expire_all()
                fresh = session.get(ScanRecord, scan_id)
                if fresh is None:
                    return
                fresh.status = "done"
                fresh.stage_label = "Finished checking"
                fresh.error_message = None
                fresh.app_name = report.app_name
                fresh.package_name = report.package_name
                fresh.claimed_type = report.claim_check.claimed_type
                fresh.score = report.score.total_score
                fresh.rule_score = report.score.rule_score
                fresh.model_probability = report.model.probability
                fresh.band = report.score.band
                fresh.partial_analysis = report.score.incomplete_parse_guard
                fresh.duration_ms = report.duration_ms
                fresh.report_json = report.model_dump_json()
                fresh.updated_at = datetime.now(UTC)
                session.add(fresh)
                session.commit()

            except ValidationError as exc:
                _update_status(session, record, "failed", "Could not check this file", str(exc))
            except Exception as exc:
                _update_status(
                    session,
                    record,
                    "failed",
                    "Could not finish checking",
                    f"An unexpected error happened while checking this file ({type(exc).__name__}). Nothing was installed or run.",
                )
    finally:
        # Non-negotiable rule: always delete uploaded APK even when analysis fails.
        _safe_unlink(temp_path)

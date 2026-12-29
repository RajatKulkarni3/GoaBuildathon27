"""Report export formatters (JSON and XSS-safe print-ready HTML)."""

from __future__ import annotations

import html

from app.analysis.schemas import AnalysisReport


def _e(value: object) -> str:
    """Strictly HTML-escape every APK-derived or dynamic string."""
    return html.escape(str(value if value is not None else ""), quote=True)


def render_html_report(report: AnalysisReport) -> str:
    """Render a print-ready, self-contained HTML report with all dynamic text escaped."""
    sample_banner = (
        '<div style="background:#f3e8ff;border:1px solid #6b21a8;color:#4c1d95;'
        'padding:8px 12px;border-radius:8px;margin-bottom:16px;font-weight:600;">'
        "Sample report — built from synthetic features for demonstration."
        "</div>"
        if report.is_sample
        else ""
    )

    band_colors = {
        "High risk": ("#fef2f2", "#b42318", "#7a140d"),
        "Needs review": ("#fffbeb", "#b54708", "#7a2e0e"),
        "No major indicators found": ("#eff6ff", "#1d4ed8", "#1e3a8a"),
    }
    bg, border, ink = band_colors.get(report.score.band, ("#f6f7f5", "#6e7b71", "#16201b"))

    reasons_html = "".join(f"<li>{_e(r)}</li>" for r in report.explanation.top_reasons)
    steps_html = "".join(f"<li>{_e(s)}</li>" for s in report.explanation.next_steps)

    findings_rows = []
    for f in report.findings:
        ev = "<br>".join(_e(item) for item in f.evidence[:5])
        findings_rows.append(
            f"<tr>"
            f"<td><strong>{_e(f.title)}</strong><br><small>{_e(f.id)} · {_e(f.severity)}</small></td>"
            f"<td>{_e(f.plain_reason)}</td>"
            f"<td>{_e(f.points)}</td>"
            f"<td><code>{ev}</code></td>"
            f"</tr>"
        )
    findings_table = (
        "<table><thead><tr><th>Finding</th><th>Plain meaning</th><th>Points</th><th>Evidence</th></tr></thead>"
        f"<tbody>{''.join(findings_rows)}</tbody></table>"
        if findings_rows
        else "<p>No rule findings triggered.</p>"
    )

    contradictions_html = ""
    if report.claim_check.contradictions:
        items = "".join(f"<li>{_e(c.sentence)}</li>" for c in report.claim_check.contradictions)
        contradictions_html = f"<h2>Promise vs. Proof Contradictions</h2><ul>{items}</ul>"

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Vigil Report — {_e(report.filename)}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; color: #16201b; max-width: 820px; margin: 24px auto; padding: 0 16px; line-height: 1.5; }}
    .verdict {{ background: {bg}; border: 2px solid {border}; color: {ink}; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
    .verdict h1 {{ margin: 4px 0 8px; font-size: 1.8rem; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 0.9rem; }}
    th, td {{ border: 1px solid #cfd6ce; padding: 8px; text-align: left; vertical-align: top; }}
    th {{ background: #ecefe9; }}
    code {{ font-family: ui-monospace, monospace; font-size: 0.85em; word-break: break-word; }}
    .reminder {{ background: #ecefe9; padding: 12px 16px; border-radius: 8px; margin-top: 20px; font-size: 0.95rem; }}
    @media print {{ body {{ margin: 0; }} .no-print {{ display: none; }} }}
  </style>
</head>
<body>
  <div class="no-print" style="margin-bottom:12px;">
    <button onclick="window.print()">Print / Save PDF</button>
  </div>
  {sample_banner}
  <div class="verdict">
    <div><strong>{_e(report.score.band.upper())}</strong> · Score: {_e(report.score.total_score)} / 100</div>
    <h1>{_e(report.explanation.headline)}</h1>
    <p>{_e(report.explanation.summary)}</p>
    <p><small>File: {_e(report.filename)} · Package: {_e(report.package_name or "unknown")} · Checked: {_e(report.created_at)}</small></p>
  </div>

  <h2>Main reasons</h2>
  <ul>{reasons_html}</ul>

  {contradictions_html}

  <h2>What to do next</h2>
  <ol>{steps_html}</ol>

  <h2>Technical evidence</h2>
  <p>
    Rule score: {_e(report.score.rule_score)} (weight {_e(report.score.rule_weight)}) ·
    Model component: {_e(report.score.model_score_component if report.score.model_score_component is not None else "unavailable")}
    (weight {_e(report.score.model_weight)}) ·
    SHA-256: <code>{_e(report.validation.sha256 if report.validation else "n/a")}</code>
  </p>
  {findings_table}

  <div class="reminder">
    <strong>Important reminder:</strong> {_e(report.explanation.official_store_reminder)}
  </div>
</body>
</html>"""

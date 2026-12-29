"""Command-line interface for Vigil: `apkrisk scan <file.apk>`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.analysis.exports import render_html_report
from app.analysis.pipeline import analyze_apk_file
from app.analysis.validator import ValidationError
from app.core.config import get_settings


def _cmd_scan(args: argparse.Namespace) -> int:
    apk_path = Path(args.apk_file)
    settings = get_settings()
    try:
        report = analyze_apk_file(
            apk_path=apk_path,
            filename=apk_path.name,
            settings=settings,
            claimed_type=args.claim,
        )
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        output = report.model_dump_json(indent=2)
    elif args.format == "html":
        output = render_html_report(report)
    else:
        lines = [
            f"Vigil (APK Risk Analyser) — {report.filename}",
            f"Verdict: {report.score.band} (score {report.score.total_score}/100)",
            f"Action:  {report.explanation.headline}",
            "",
            "Top reasons:",
            *[f"  - {r}" for r in report.explanation.top_reasons],
            "",
            f"Reminder: {report.explanation.official_store_reminder}",
        ]
        output = "\n".join(lines)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Wrote report to {args.output}")
    else:
        print(output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apkrisk",
        description="Vigil (APK Risk Analyser) — static-first Android APK risk checker.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Run static analysis on a local APK file.")
    scan.add_argument("apk_file", help="Path to the .apk file to inspect statically.")
    scan.add_argument(
        "--claim",
        default="not_sure",
        help="What the message claimed the app is (wedding_invite, electricity_bill, bank_kyc, traffic_challan, courier, other, not_sure).",
    )
    scan.add_argument(
        "--format",
        choices=("text", "json", "html"),
        default="text",
        help="Output format (default: text).",
    )
    scan.add_argument("-o", "--output", default=None, help="Optional output file path.")
    scan.set_defaults(func=_cmd_scan)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

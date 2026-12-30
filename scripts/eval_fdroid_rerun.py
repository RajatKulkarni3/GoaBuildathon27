"""Rerun the exact 30-app F-Droid baseline and a fixed 15-app holdout with the 203-feature model.

Safety & honesty rules:
- Never changes rules, thresholds, or the model.
- Deletes ONLY the temporary APK file downloaded by this script, immediately after its run.
- Never swaps in another app when a download or scan fails; records every failure explicitly.
- Writes gitignored JSON files:
  - data/benign_eval_30_203feat.json (keeps original data/benign_eval_30.json untouched)
  - data/benign_holdout_15_203feat.json
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.analysis.extractor import extract_apk  # noqa: E402
from app.analysis.model_runner import vectorize_extraction  # noqa: E402
from app.analysis.pipeline import analyze_apk_file  # noqa: E402
from app.analysis.validator import validate_apk_file  # noqa: E402
from app.core.config import get_settings  # noqa: E402

DEST_DIR = REPO_ROOT / "data" / "benign_apks"
OUT_30 = REPO_ROOT / "data" / "benign_eval_30_203feat.json"
OUT_15 = REPO_ROOT / "data" / "benign_holdout_15_203feat.json"

BASELINE_30 = [
    "org.fdroid.fdroid",
    "net.gsantner.markor",
    "com.aurora.store",
    "org.schabi.newpipe",
    "com.fsck.k9",
    "org.briarproject.briar.android",
    "org.kde.kdeconnect_tp",
    "org.videolan.vlc",
    "com.beemdevelopment.aegis",
    "org.koreader.launcher.fdroid",
    "de.danoeh.antennapod",
    "org.tasks",
    "org.transdroid.lite",
    "com.kunzisoft.keepass.libre",
    "org.secuso.privacyfriendlydicer",
    "org.secuso.privacyfriendlynotes",
    "de.ccc.events.badge.card10",
    "org.breezyweather",
    "org.localsend.localsend_app",
    "com.looker.droidify",
    "com.github.libretube",
    "org.openhab.habdroid",
    "com.amaze.filemanager",
    "dev.imranr.obtainium.fdroid",
    "org.fossify.gallery",
    "org.fossify.math",
    "org.fossify.notes",
    "org.fossify.calendar",
    "org.fossify.contacts",
    "org.fossify.filemanager",
]

# Fixed 15-app holdout — strictly disjoint from BASELINE_30; NO substitutions on failure
HOLDOUT_15 = [
    "org.fossify.clock",
    "org.fossify.musicplayer",
    "org.fossify.voicerecorder",
    "org.fossify.messages",
    "org.fossify.phone",
    "org.fossify.camera",
    "org.fossify.draw",
    "org.quantumbadger.redreader",
    "com.wireguard.android",
    "com.ichi2.anki",
    "org.adaway",
    "org.secuso.privacyfriendlytodolist",
    "com.darkempire78.opencalculator",
    "net.nurik.roman.muzei",
    "org.secuso.privacyfriendlyqrcodegenerator",
]

MAX_SIZE_BYTES = 60 * 1024 * 1024


def fetch_package_url(pkg: str) -> tuple[str, str]:
    req = urllib.request.Request(
        f"https://f-droid.org/api/v1/packages/{pkg}",
        headers={"User-Agent": "VigilBenignEval/0.2"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    vc = data.get("suggestedVersionCode")
    if not vc:
        raise ValueError("no suggestedVersionCode in F-Droid API")
    filename = f"{pkg}_{vc}.apk"
    return filename, f"https://f-droid.org/repo/{filename}"


def evaluate_set(
    label: str,
    packages: list[str],
    out_path: Path,
    fnames: list[str],
    frules: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    settings = get_settings()
    results: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []

    print(f"\n=== STARTING {label} ({len(packages)} fixed packages) ===", flush=True)
    for idx, pkg in enumerate(packages, start=1):
        downloaded_path: Path | None = None
        try:
            filename, url = fetch_package_url(pkg)
            candidate_path = DEST_DIR / filename

            req = urllib.request.Request(url, headers={"User-Agent": "VigilBenignEval/0.2"})
            total = 0
            too_big = False
            with urllib.request.urlopen(req, timeout=60) as resp:
                downloaded_path = candidate_path
                with downloaded_path.open("wb") as out:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_SIZE_BYTES:
                            too_big = True
                            break
                        out.write(chunk)
            if too_big:
                failed.append(
                    {
                        "pkg": pkg,
                        "stage": "download",
                        "reason": f">{MAX_SIZE_BYTES // (1024 * 1024)} MB",
                    }
                )
                print(f"[{idx:02d}/{len(packages)}] FAIL(size) {pkg}", flush=True)
                continue

            t0 = time.perf_counter()
            val = validate_apk_file(downloaded_path, filename, settings)
            ext = extract_apk(downloaded_path, settings)
            vec = vectorize_extraction(ext, fnames, frules)
            report = analyze_apk_file(
                downloaded_path, filename, settings, precomputed_validation=val
            )
            elapsed = round(time.perf_counter() - t0, 2)

            by_type: dict[str, int] = {}
            for i, n in enumerate(fnames):
                if int(vec[i]) == 1:
                    t = str(frules[n]["type"])
                    by_type[t] = by_type.get(t, 0) + 1

            row = {
                "index": idx,
                "pkg": pkg,
                "filename": filename,
                "size_mb": round(total / (1024 * 1024), 2),
                "band": report.score.band,
                "total_score": report.score.total_score,
                "rule_score": report.score.rule_score,
                "model_available": report.model.available,
                "model_probability": report.model.probability,
                "forced_by_combination": report.score.forced_by_combination,
                "nonzero_features": int(vec.sum()),
                "feature_types": by_type,
                "elapsed_s": elapsed,
                "partial": report.score.incomplete_parse_guard,
                "hidden_guard": report.score.hidden_code_guard,
                "triggered_rules": [f.id for f in report.findings],
                "hidden_evidence": [
                    f"{h.kind}:{h.location}" for h in report.deep_analysis.hidden_payloads[:6]
                ],
                "errors": ext.errors[:3],
            }
            results.append(row)
            print(
                f"[{idx:02d}/{len(packages)}] {pkg} | {row['size_mb']} MB | {row['band']} | "
                f"total={row['total_score']} rule={row['rule_score']} "
                f"model_avail={row['model_available']} model={row['model_probability']} | "
                f"feats={row['nonzero_features']} | {elapsed}s | forced={row['forced_by_combination']} | "
                f"rules={row['triggered_rules']}",
                flush=True,
            )
        except Exception as exc:
            failed.append(
                {
                    "pkg": pkg,
                    "stage": "download_or_scan",
                    "reason": f"{type(exc).__name__}: {str(exc)[:140]}",
                }
            )
            print(
                f"[{idx:02d}/{len(packages)}] FAIL {pkg}: {type(exc).__name__}: {str(exc)[:120]}",
                flush=True,
            )
        finally:
            # Delete ONLY the temporary APK downloaded by this script in this iteration
            if downloaded_path is not None and downloaded_path.exists():
                downloaded_path.unlink(missing_ok=True)

    payload = {
        "label": label,
        "feature_count": len(fnames),
        "attempted": len(packages),
        "completed": len(results),
        "failed_count": len(failed),
        "results": results,
        "failed": failed,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"=== FINISHED {label}: {len(results)}/{len(packages)} completed, {len(failed)} failed -> {out_path} ===",
        flush=True,
    )
    return payload


def main() -> None:
    overlap = set(BASELINE_30) & set(HOLDOUT_15)
    assert not overlap, f"Overlap between baseline and holdout: {overlap}"
    assert len(BASELINE_30) == 30
    assert len(HOLDOUT_15) == 15

    fmap = yaml.safe_load((REPO_ROOT / "ml" / "feature_map.yaml").read_text(encoding="utf-8"))
    fnames = [str(c["name"]) for c in fmap["columns"]]
    frules = {str(c["name"]): c for c in fmap["columns"]}
    assert len(fnames) == 203, f"Expected 203 features, got {len(fnames)}"

    evaluate_set("baseline_30_203feat", BASELINE_30, OUT_30, fnames, frules)
    evaluate_set("holdout_15_203feat", HOLDOUT_15, OUT_15, fnames, frules)


if __name__ == "__main__":
    main()

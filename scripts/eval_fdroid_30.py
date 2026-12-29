"""Evaluate 30 official benign F-Droid APKs one at a time, deleting each after scanning.

Never tunes rules to individual apps. Records honest timings, bands, scores, non-zero features,
and triggered rules. Writes JSON summary to data/benign_eval_30.json (gitignored).
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.analysis.extractor import extract_apk  # noqa: E402
from app.analysis.model_runner import vectorize_extraction  # noqa: E402
from app.analysis.pipeline import analyze_apk_file  # noqa: E402
from app.analysis.validator import validate_apk_file  # noqa: E402
from app.core.config import get_settings  # noqa: E402

DEST_DIR = REPO_ROOT / "data" / "benign_apks"
OUT_JSON = REPO_ROOT / "data" / "benign_eval_30.json"

# 40+ well-known official F-Droid packages (we stop once 30 complete cleanly)
CANDIDATES = [
    "org.fdroid.fdroid",
    "net.gsantner.markor",
    "com.aurora.store",
    "org.schabi.newpipe",
    "org.mozilla.fennec_fdroid",
    "com.fsck.k9",
    "org.briarproject.briar.android",
    "com.termux",
    "org.kde.kdeconnect_tp",
    "org.wikipedia",
    "org.videolan.vlc",
    "com.beemdevelopment.aegis",
    "org.keepassdx.libre",
    "org.koreader.launcher.fdroid",
    "com.nononsenseapps.feeder",
    "de.danoeh.antennapod",
    "org.tasks",
    "com.simplemobiletools.gallery.pro",
    "com.simplemobiletools.calculator",
    "com.simplemobiletools.notes.pro",
    "com.simplemobiletools.calendar.pro",
    "com.simplemobiletools.contacts.pro",
    "com.simplemobiletools.filemanager.pro",
    "com.simplemobiletools.clock",
    "com.simplemobiletools.camera",
    "com.simplemobiletools.dialer",
    "com.simplemobiletools.smsmessenger",
    "com.nextcloud.client",
    "org.telegram.messenger",
    "chat.simplex.app",
    "im.vector.app",
    "org.osmand.plus",
    "app.organicmaps",
    "net.osmand.plus",
    "org.transdroid.lite",
    "com.kunzisoft.keepass.libre",
    "me.jmh.personalzen",
    "org.secuso.privacyfriendlydicer",
    "org.secuso.privacyfriendlynotes",
    "org.secuso.privacyfriendlyweather",
    "de.ccc.events.badge.card10",
    "org.breezyweather",
    "org.localsend.localsend_app",
    "com.looker.droidify",
    "org.documentfoundation.libreoffice",
    "com.github.libretube",
    "org.openhab.habdroid",
    "com.amaze.filemanager",
    "org.courville.nova",
    "dev.imranr.obtainium.fdroid",
]

MAX_SIZE_BYTES = 60 * 1024 * 1024


def fetch_package_url(pkg: str) -> tuple[str, str] | None:
    req = urllib.request.Request(
        f"https://f-droid.org/api/v1/packages/{pkg}",
        headers={"User-Agent": "VigilBenignEval/0.2"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    vc = data.get("suggestedVersionCode")
    if not vc:
        return None
    filename = f"{pkg}_{vc}.apk"
    return filename, f"https://f-droid.org/repo/{filename}"


def main() -> None:
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    # Clean any previously left APKs first
    for old in DEST_DIR.glob("*.apk"):
        old.unlink(missing_ok=True)

    settings = get_settings()
    fmap = yaml.safe_load((REPO_ROOT / "ml" / "feature_map.yaml").read_text(encoding="utf-8"))
    fnames = [c["name"] for c in fmap["columns"]]
    frules = {c["name"]: c for c in fmap["columns"]}

    results: list[dict[str, object]] = []
    skipped: list[dict[str, str]] = []

    for pkg in CANDIDATES:
        if len(results) >= 30:
            break
        apk_path: Path | None = None
        try:
            found = fetch_package_url(pkg)
            if not found:
                skipped.append({"pkg": pkg, "reason": "no suggestedVersionCode"})
                continue
            filename, url = found
            apk_path = DEST_DIR / filename

            req = urllib.request.Request(url, headers={"User-Agent": "VigilBenignEval/0.2"})
            total = 0
            too_big = False
            with urllib.request.urlopen(req, timeout=45) as resp, apk_path.open("wb") as out:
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
                skipped.append({"pkg": pkg, "reason": f">{MAX_SIZE_BYTES // (1024 * 1024)} MB"})
                continue

            t0 = time.perf_counter()
            val = validate_apk_file(apk_path, filename, settings)
            ext = extract_apk(apk_path, settings)
            vec = vectorize_extraction(ext, fnames, frules)
            report = analyze_apk_file(apk_path, filename, settings, precomputed_validation=val)
            elapsed = round(time.perf_counter() - t0, 2)

            by_type: dict[str, int] = {}
            for i, n in enumerate(fnames):
                if int(vec[i]) == 1:
                    t = str(frules[n]["type"])
                    by_type[t] = by_type.get(t, 0) + 1

            row = {
                "index": len(results) + 1,
                "pkg": pkg,
                "filename": filename,
                "size_mb": round(total / (1024 * 1024), 2),
                "band": report.score.band,
                "total_score": report.score.total_score,
                "rule_score": report.score.rule_score,
                "model_probability": report.model.probability,
                "nonzero_features": int(vec.sum()),
                "feature_types": by_type,
                "elapsed_s": elapsed,
                "partial": report.score.incomplete_parse_guard,
                "hidden_guard": report.score.hidden_code_guard,
                "triggered_rules": [f.id for f in report.findings],
                "hidden_evidence": [
                    f"{h.kind}:{h.location}" for h in report.deep_analysis.hidden_payloads[:4]
                ],
                "errors": ext.errors[:2],
            }
            results.append(row)
            print(
                f"[{len(results):02d}/30] {pkg} | {row['size_mb']} MB | {row['band']} | "
                f"rule={row['rule_score']} model={row['model_probability']} | "
                f"feats={row['nonzero_features']} | {elapsed}s | rules={row['triggered_rules']}",
                flush=True,
            )
        except Exception as exc:
            skipped.append({"pkg": pkg, "reason": f"{type(exc).__name__}: {str(exc)[:80]}"})
            print(f"[SKIP] {pkg}: {type(exc).__name__}: {str(exc)[:80]}", flush=True)
        finally:
            if apk_path is not None and apk_path.exists():
                apk_path.unlink(missing_ok=True)

    payload = {
        "completed": len(results),
        "results": results,
        "skipped": skipped,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"DONE: {len(results)} evaluated, {len(skipped)} skipped -> {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()

"""Print evaluation summary and optionally benchmark scan latency on benign local APKs."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = REPO_ROOT / "models" / "metrics.json"


def main() -> None:
    if not METRICS_PATH.is_file():
        print("No models/metrics.json found. Run ml/train.py first.", file=sys.stderr)
        raise SystemExit(1)

    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    print(f"=== Vigil Model Evaluation ({metrics['model_version']}) ===")
    print(f"Selected model: {metrics['selected_model']}")
    print(f"Dataset warning: {metrics['dataset']['warning']}")
    print("Test set metrics:", json.dumps(metrics["test_metrics"], indent=2))
    print("\nAblations:")
    for name, val in metrics["ablations"].items():
        tm = val["test_metrics"]
        print(
            f"  - {name} ({val['feature_count']} feats): F1={tm['f1']}, PR-AUC={tm['pr_auc']}, FPR={tm['false_positive_rate']}"
        )
    print("\nEvasion stress test:")
    for row in metrics["evasion_stress_test"]:
        print(
            f"  - +{row['added_benign_features']} benign feats: {row['original_mean_prob']} -> {row['perturbed_mean_prob']} (drop {row['drop']})"
        )

    # Optional latency check if benign APKs are placed in data/benign_apks/
    benign_dir = REPO_ROOT / "data" / "benign_apks"
    apks = sorted(benign_dir.glob("*.apk")) if benign_dir.is_dir() else []
    if apks:
        sys.path.insert(0, str(REPO_ROOT / "backend"))
        from app.analysis.pipeline import analyze_apk_file
        from app.core.config import get_settings

        settings = get_settings()
        print(f"\nRunning full pipeline on {len(apks)} benign APK(s) in data/benign_apks/:")
        for apk in apks:
            t0 = time.perf_counter()
            report = analyze_apk_file(apk, apk.name, settings)
            ms = int((time.perf_counter() - t0) * 1000)
            print(
                f"  - {apk.name}: {report.score.band} (score={report.score.total_score}, {ms} ms)"
            )
    else:
        print(
            "\nNote: No benign F-Droid APKs present in data/benign_apks/ — false-alarm benchmark not run yet."
        )


if __name__ == "__main__":
    main()

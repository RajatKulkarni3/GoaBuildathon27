"""Trained ML model inference, SHAP contribution explanation, and novelty check."""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Any

import yaml

from app.analysis.schemas import (
    ExtractionResult,
    FeatureContribution,
    ModelOutput,
    NearestExample,
    PermissionComparisonItem,
)

logger = logging.getLogger(__name__)
EXPECTED_MODEL_VERSION = "drebin215-v1"
DEFAULT_FEATURE_MAP_PATH = Path(__file__).resolve().parents[3] / "ml" / "feature_map.yaml"

_cached_bundle: dict[str, Any] | None = None
_cached_bundle_mtime: float | None = None


def load_model_bundle(models_dir: Path) -> dict[str, Any] | None:
    """Load trained model bundle if present in models_dir/model_bundle.joblib."""
    global _cached_bundle, _cached_bundle_mtime
    bundle_path = models_dir / "model_bundle.joblib"
    if not bundle_path.is_file():
        return None
    mtime = bundle_path.stat().st_mtime
    if _cached_bundle is not None and _cached_bundle_mtime == mtime:
        return _cached_bundle
    try:
        import joblib
    except ImportError:
        return None
    bundle = joblib.load(bundle_path)
    _cached_bundle = bundle
    _cached_bundle_mtime = mtime
    return bundle


def load_model_metadata(models_dir: Path) -> dict[str, Any] | None:
    meta_path = models_dir / "metrics.json"
    if not meta_path.is_file():
        return None
    return json.loads(meta_path.read_text(encoding="utf-8"))


def vectorize_extraction(
    extraction: ExtractionResult,
    feature_names: list[str],
    feature_rules: dict[str, dict[str, Any]],
) -> Any:
    """Convert ExtractionResult into an exact binary feature vector matching training order."""
    import numpy as np

    perms_upper = {p.upper() for p in extraction.permissions}
    perms_short = {p.rsplit(".", 1)[-1].upper() for p in extraction.permissions}
    intents_upper = {i.upper() for i in extraction.intent_actions}
    apis_joined = "\n".join(extraction.api_calls)
    cmds_lower = {c.lower() for c in extraction.commands}

    vec = np.zeros(len(feature_names), dtype=np.float32)
    for idx, fname in enumerate(feature_names):
        spec = feature_rules.get(fname) or {}
        ftype = str(spec.get("type", ""))
        pattern = str(spec.get("pattern", fname))

        if ftype == "permission":
            pat_up = pattern.upper()
            if pat_up in perms_upper or pat_up.rsplit(".", 1)[-1] in perms_short:
                vec[idx] = 1.0
        elif ftype == "intent":
            if pattern.upper() in intents_upper or any(pattern.upper() in i for i in intents_upper):
                vec[idx] = 1.0
        elif ftype == "api":
            if pattern in apis_joined:
                vec[idx] = 1.0
        elif ftype == "command" and pattern.lower() in cmds_lower:
            vec[idx] = 1.0
    return vec


def _human_feature_label(name: str, feature_rules: dict[str, dict[str, Any]]) -> str:
    spec = feature_rules.get(name) or {}
    if spec.get("label"):
        return str(spec["label"])
    return name.replace("_", " ").replace(".", " · ")


def run_model_inference(
    extraction: ExtractionResult,
    models_dir: Path,
) -> tuple[ModelOutput, list[PermissionComparisonItem]]:
    """Predict calibrated malware probability, SHAP/surrogate contributions, and novelty warning.

    Returns graceful unavailable output if no trained model artifact exists yet.
    """
    try:
        import numpy as np
    except ImportError:
        return (
            ModelOutput(
                available=False,
                note=(
                    "Optional ML dependencies are not installed in this environment. "
                    "Scoring used deterministic static rules only."
                ),
            ),
            [],
        )

    bundle = load_model_bundle(models_dir)
    if bundle is None:
        return (
            ModelOutput(
                available=False,
                note=(
                    "No trained ML model artifact found in models/. "
                    "Scoring used deterministic static rules only (run ml/download.py and ml/train.py to enable ML)."
                ),
            ),
            [],
        )

    # Fail closed on missing/mismatched model version or feature schema
    version = str(bundle.get("model_version", ""))
    feature_names_raw = bundle.get("feature_names")
    feature_rules_raw = bundle.get("feature_rules")
    if (
        version != EXPECTED_MODEL_VERSION
        or not isinstance(feature_names_raw, list)
        or not feature_names_raw
        or not isinstance(feature_rules_raw, dict)
        or not all(str(n) in feature_rules_raw for n in feature_names_raw)
    ):
        return (
            ModelOutput(
                available=False,
                note="Trained model artifact failed version/schema verification (fail-closed to rules only).",
            ),
            [],
        )

    feature_names: list[str] = [str(n) for n in feature_names_raw]
    feature_rules: dict[str, dict[str, Any]] = dict(feature_rules_raw)

    # Fail loudly on feature-count or feature-order mismatch against ml/feature_map.yaml
    if DEFAULT_FEATURE_MAP_PATH.is_file():
        fmap = yaml.safe_load(DEFAULT_FEATURE_MAP_PATH.read_text(encoding="utf-8")) or {}
        expected_names = [str(c["name"]) for c in (fmap.get("columns") or [])]
        if feature_names != expected_names:
            msg = (
                f"ML model feature mismatch: model has {len(feature_names)} feature(s) "
                f"but ml/feature_map.yaml expects {len(expected_names)} in exact order. "
                "Retrain with `uv run python ml/prepare.py && uv run python ml/train.py`."
            )
            logger.error(msg)
            return (
                ModelOutput(available=False, note=msg),
                [],
            )

    vec = vectorize_extraction(extraction, feature_names, feature_rules)
    x = vec.reshape(1, -1)

    try:
        model = bundle["calibrated_model"]
        prob = float(model.predict_proba(x)[0, 1])
    except Exception:
        return (
            ModelOutput(
                available=False,
                note="Trained model could not score this input safely (fail-closed to rules only).",
            ),
            [],
        )

    if not math.isfinite(prob) or prob < 0.0 or prob > 1.0:
        return (
            ModelOutput(
                available=False,
                note="Model returned an invalid probability (NaN/out of range); fell back to rules only.",
            ),
            [],
        )

    # SHAP / linear contribution explanation (model influence, NOT proof of malicious behaviour)
    contributions: list[FeatureContribution] = []
    base_estimator = bundle.get("base_estimator")
    explainer = bundle.get("shap_explainer")
    vals: np.ndarray | None = None

    if explainer is not None:
        try:
            shap_out = explainer.shap_values(x)
            if isinstance(shap_out, list):
                arr = np.asarray(shap_out[-1])[0]
            else:
                arr = np.asarray(shap_out)
                if arr.ndim == 3:
                    arr = arr[0, :, -1]
                elif arr.ndim == 2:
                    arr = arr[0]
            vals = arr
        except Exception:
            vals = None

    if vals is None and base_estimator is not None and hasattr(base_estimator, "coef_"):
        coefs = np.asarray(base_estimator.coef_)[0]
        vals = coefs * vec
        contrib_source = (
            "linear_surrogate"
            if bundle.get("selected_model_name") != "logistic_regression"
            else "linear_weights"
        )
    elif vals is not None:
        contrib_source = "shap"
    else:
        contrib_source = "none"

    if vals is not None:
        order = np.argsort(-np.abs(vals))[:10]
        for idx in order:
            c = float(vals[idx])
            if abs(c) < 1e-4:
                continue
            fname = feature_names[int(idx)]
            direction = "increases_risk" if c > 0 else "decreases_risk"
            contributions.append(
                FeatureContribution(
                    feature=fname,
                    label=_human_feature_label(fname, feature_rules),
                    value=int(vec[int(idx)]),
                    contribution=round(c, 4),
                    direction=direction,
                )
            )

    # Novelty check via cosine/Jaccard distance to training prototypes/centroids
    novelty_warning = False
    novelty_score: float | None = None
    novelty_note = ""
    nearest: list[NearestExample] = []

    ref_matrix = bundle.get("reference_matrix")
    ref_labels = bundle.get("reference_labels")
    novelty_threshold = float(bundle.get("novelty_distance_threshold", 0.85))
    if ref_matrix is not None and len(ref_matrix) > 0:
        x_sum = float(vec.sum())
        if x_sum == 0.0:
            novelty_warning = True
            novelty_score = 1.0
            novelty_note = (
                "No mapped ML features were found in this app, so it looks unlike the training examples. "
                "Rely on the static rules and caution guidance."
            )
        else:
            inter = ref_matrix @ vec
            ref_sums = ref_matrix.sum(axis=1)
            union = ref_sums + x_sum - inter
            jaccard_sim = np.divide(inter, union, out=np.zeros_like(inter), where=union > 0)
            best_indices = np.argsort(-jaccard_sim)[:3]
            max_sim = float(jaccard_sim[best_indices[0]])
            novelty_score = round(1.0 - max_sim, 3)
            if novelty_score >= novelty_threshold:
                novelty_warning = True
                novelty_note = (
                    "This app is unlike most apps in the 2010–2012 Drebin training dataset. "
                    "Treat the model score with extra caution."
                )
            else:
                novelty_note = (
                    "Similarity measured against a reference sample from Drebin-215 (2010–2012). "
                    "High similarity does not prove the app behaves identically."
                )
            for rank, ridx in enumerate(best_indices):
                lbl = "Malware sample" if int(ref_labels[ridx]) == 1 else "Benign sample"
                shared_idx = np.where((ref_matrix[ridx] > 0) & (vec > 0))[0][:4]
                shared_names = [feature_names[int(si)] for si in shared_idx]
                nearest.append(
                    NearestExample(
                        id=f"drebin-ref-{rank + 1}",
                        label=lbl,
                        similarity=round(float(jaccard_sim[ridx]), 3),
                        top_shared_features=shared_names,
                    )
                )

    # Permission comparison matrix (this app vs benign/malware rates in training set)
    perm_rates: dict[str, dict[str, float]] = dict(bundle.get("feature_rates") or {})
    perm_comparison: list[PermissionComparisonItem] = []
    present_perms = set(extraction.permissions) | {
        p.rsplit(".", 1)[-1] for p in extraction.permissions
    }
    for fname in feature_names:
        spec = feature_rules.get(fname) or {}
        if spec.get("type") != "permission":
            continue
        pat = str(spec.get("pattern", fname))
        if pat in present_perms or pat.rsplit(".", 1)[-1] in present_perms:
            rates = perm_rates.get(fname) or {}
            perm_comparison.append(
                PermissionComparisonItem(
                    permission=pat,
                    short_name=pat.rsplit(".", 1)[-1],
                    benign_rate=round(float(rates.get("benign", 0.0)), 3),
                    malware_rate=round(float(rates.get("malware", 0.0)), 3),
                    in_this_app=True,
                )
            )
    perm_comparison.sort(key=lambda item: -((item.malware_rate or 0.0) - (item.benign_rate or 0.0)))

    model_note = (
        "Trained on Drebin-215 (2010–2012 collection). Feature contributions show "
        "model influence only — not proof of malicious behaviour."
    )
    if contrib_source == "linear_surrogate":
        model_note += (
            " Contributions shown are approximate — from a Logistic Regression linear surrogate "
            f"(not exact SHAP values of the selected {bundle.get('selected_model_name', 'model')})."
        )

    return (
        ModelOutput(
            available=True,
            model_version=str(bundle.get("model_version", "drebin-v1")),
            probability=round(prob, 4),
            calibrated=bool(bundle.get("calibrated", True)),
            note=model_note,
            top_contributions=contributions,
            novelty_warning=novelty_warning,
            novelty_score=novelty_score,
            novelty_note=novelty_note,
            nearest_examples=nearest,
        ),
        perm_comparison[:15],
    )

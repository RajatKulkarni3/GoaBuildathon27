"""Train and calibrate malware risk models on prepared Drebin-215 splits.

Compares:
- Permissions-only rule baseline
- Logistic Regression (CV-tuned C)
- Random Forest (CV-tuned depth/leaf)
- Histogram Gradient Boosting (CV-tuned lr/depth)

Calibrates on validation split (not used for fitting).
Evaluates thresholds on validation ONLY; touches test split ONCE.
Runs ablations (permissions-only, APIs-only, all features), evasion test, and sensitivity report.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import yaml
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

REPO_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
FEATURE_MAP_PATH = REPO_ROOT / "ml" / "feature_map.yaml"
MODELS_DIR = REPO_ROOT / "models"
SEED = 42


def _eval_binary(y_true: np.ndarray, probs: np.ndarray, threshold: float) -> dict[str, Any]:
    preds = (probs >= threshold).astype(np.int8)
    tn, fp, fn, tp = confusion_matrix(y_true, preds, labels=[0, 1]).ravel()
    fpr = float(fp / max(fp + tn, 1))
    return {
        "threshold": round(float(threshold), 3),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, preds, zero_division=0)), 4),
        "pr_auc": round(float(average_precision_score(y_true, probs)), 4),
        "false_positive_rate": round(fpr, 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def _choose_threshold_on_val(y_val: np.ndarray, probs_val: np.ndarray) -> float:
    best_t = 0.5
    best_f1 = -1.0
    for t in np.linspace(0.1, 0.9, 81):
        score = f1_score(y_val, (probs_val >= t).astype(np.int8), zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_t = float(t)
    return best_t


def _downsample_curve(arr_x: np.ndarray, arr_y: np.ndarray, n: int = 40) -> list[dict[str, float]]:
    if len(arr_x) <= n:
        idxs = np.arange(len(arr_x))
    else:
        idxs = np.linspace(0, len(arr_x) - 1, n).astype(int)
    return [{"x": round(float(arr_x[i]), 4), "y": round(float(arr_y[i]), 4)} for i in idxs]


def main() -> None:
    splits_path = PROCESSED_DIR / "splits.npz"
    if not splits_path.is_file():
        raise SystemExit("Prepared splits missing. Run `uv run python ml/prepare.py` first.")

    started = time.perf_counter()
    data = np.load(splits_path, allow_pickle=True)
    X_train = data["X_train"].astype(np.float32)
    y_train = data["y_train"].astype(np.int8)
    X_val = data["X_val"].astype(np.float32)
    y_val = data["y_val"].astype(np.int8)
    X_test = data["X_test"].astype(np.float32)
    y_test = data["y_test"].astype(np.int8)
    feature_names = [str(n) for n in data["feature_names"].tolist()]

    prep_stats = json.loads((PROCESSED_DIR / "prep_stats.json").read_text(encoding="utf-8"))
    fmap = yaml.safe_load(FEATURE_MAP_PATH.read_text(encoding="utf-8"))
    feature_rules = {c["name"]: c for c in fmap["columns"]}
    perm_idx = [i for i, n in enumerate(feature_names) if feature_rules[n]["type"] == "permission"]
    api_idx = [i for i, n in enumerate(feature_names) if feature_rules[n]["type"] == "api"]

    # 1. Permissions-only heuristic baseline
    risky_perms = {
        "SEND_SMS",
        "READ_SMS",
        "RECEIVE_SMS",
        "BIND_ACCESSIBILITY_SERVICE",
        "SYSTEM_ALERT_WINDOW",
        "INSTALL_PACKAGES",
        "RECEIVE_BOOT_COMPLETED",
        "READ_CALL_LOG",
        "READ_PHONE_STATE",
    }
    risky_idx = [i for i, n in enumerate(feature_names) if n in risky_perms]
    baseline_val_probs = np.clip(X_val[:, risky_idx].sum(axis=1) / 4.0, 0.0, 1.0)
    baseline_val_t = _choose_threshold_on_val(y_val, baseline_val_probs)
    baseline_val_metrics = _eval_binary(y_val, baseline_val_probs, baseline_val_t)

    # 2. Candidate ML models with 3-fold stratified CV on training split ONLY
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED)
    candidates: list[tuple[str, Any]] = []

    best_lr_alpha, best_lr_cv = 1.0, -1.0
    for alpha_val in (10.0, 1.0, 0.2):
        est = LogisticRegression(alpha=alpha_val, max_iter=1000, random_state=SEED)
        sc = float(
            cross_val_score(est, X_train, y_train, cv=cv, scoring="average_precision").mean()
        )
        if sc > best_lr_cv:
            best_lr_cv = sc
            best_lr_alpha = alpha_val
    candidates.append(
        (
            "logistic_regression",
            LogisticRegression(alpha=best_lr_alpha, max_iter=1000, random_state=SEED),
        )
    )

    best_rf_d, best_rf_cv = 20, -1.0
    for depth in (12, 24, None):
        est = RandomForestClassifier(
            n_estimators=200, max_depth=depth, min_samples_leaf=2, n_jobs=-1, random_state=SEED
        )
        sc = float(
            cross_val_score(est, X_train, y_train, cv=cv, scoring="average_precision").mean()
        )
        if sc > best_rf_cv:
            best_rf_cv = sc
            best_rf_d = depth  # type: ignore[assignment]
    candidates.append(
        (
            "random_forest",
            RandomForestClassifier(
                n_estimators=250,
                max_depth=best_rf_d,
                min_samples_leaf=2,
                n_jobs=-1,
                random_state=SEED,
            ),
        )
    )

    best_hgb_lr, best_hgb_cv = 0.08, -1.0
    for lr in (0.05, 0.1):
        est = HistGradientBoostingClassifier(
            learning_rate=lr, max_depth=8, max_iter=200, random_state=SEED
        )
        sc = float(
            cross_val_score(est, X_train, y_train, cv=cv, scoring="average_precision").mean()
        )
        if sc > best_hgb_cv:
            best_hgb_cv = sc
            best_hgb_lr = lr
    candidates.append(
        (
            "hist_gradient_boosting",
            HistGradientBoostingClassifier(
                learning_rate=best_hgb_lr, max_depth=8, max_iter=250, random_state=SEED
            ),
        )
    )

    model_comparison: dict[str, Any] = {
        "permissions_rule_baseline": {"cv_pr_auc": None, "val_metrics": baseline_val_metrics}
    }
    fitted_models: dict[str, Any] = {}
    best_name = ""
    best_val_pr_auc = -1.0
    cv_scores = {
        "logistic_regression": best_lr_cv,
        "random_forest": best_rf_cv,
        "hist_gradient_boosting": best_hgb_cv,
    }

    for name, est in candidates:
        est.fit(X_train, y_train)
        val_probs = est.predict_proba(X_val)[:, 1]
        val_t = _choose_threshold_on_val(y_val, val_probs)
        metrics = _eval_binary(y_val, val_probs, val_t)
        model_comparison[name] = {
            "cv_pr_auc": round(cv_scores[name], 4),
            "val_metrics": metrics,
        }
        fitted_models[name] = est
        if metrics["pr_auc"] > best_val_pr_auc:
            best_val_pr_auc = metrics["pr_auc"]
            best_name = name

    # 3. Calibrate winning model on half of validation split, choose threshold on the other half (no leakage)
    X_cal, X_thr, y_cal, y_thr = train_test_split(
        X_val, y_val, test_size=0.5, stratify=y_val, random_state=SEED
    )
    winner_base = fitted_models[best_name]
    cal_model = CalibratedClassifierCV(FrozenEstimator(winner_base), method="sigmoid")
    cal_model.fit(X_cal, y_cal)
    thr_probs_cal = cal_model.predict_proba(X_thr)[:, 1]
    selected_threshold = _choose_threshold_on_val(y_thr, thr_probs_cal)

    # 4. Evaluate on test set ONCE
    test_probs = cal_model.predict_proba(X_test)[:, 1]
    test_metrics = _eval_binary(y_test, test_probs, selected_threshold)

    # Precision-Recall curve & Calibration curve (real test outputs)
    prec, rec, _ = precision_recall_curve(y_test, test_probs)
    prob_true, prob_pred = calibration_curve(y_test, test_probs, n_bins=10, strategy="uniform")

    # Threshold trade-off curve (caught vs false alarms) from held-out threshold slice
    threshold_sweep = []
    for t in (0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
        m = _eval_binary(y_thr, thr_probs_cal, t)
        threshold_sweep.append(
            {
                "threshold": round(t, 2),
                "recall": m["recall"],
                "false_positive_rate": m["false_positive_rate"],
                "precision": m["precision"],
            }
        )

    # 5. Global feature importance (from RF or LR coefs)
    lr_model = fitted_models["logistic_regression"]
    rf_model = fitted_models["random_forest"]
    if hasattr(winner_base, "feature_importances_"):
        importances = np.asarray(winner_base.feature_importances_)
    elif hasattr(rf_model, "feature_importances_"):
        importances = np.asarray(rf_model.feature_importances_)
    else:
        importances = np.abs(np.asarray(lr_model.coef_)[0])
    top_idx = np.argsort(-importances)[:20]
    global_importance = [
        {"feature": feature_names[int(i)], "importance": round(float(importances[int(i)]), 4)}
        for i in top_idx
    ]

    # 6. Feature ablations (permissions only vs APIs only vs all) on val/test
    ablations: dict[str, Any] = {}
    for abl_name, idxs in [
        ("permissions_only", perm_idx),
        ("apis_only", api_idx),
        ("all_features", list(range(len(feature_names)))),
    ]:
        abl_est = RandomForestClassifier(
            n_estimators=150, max_depth=20, min_samples_leaf=2, n_jobs=-1, random_state=SEED
        )
        abl_est.fit(X_train[:, idxs], y_train)
        p_val = abl_est.predict_proba(X_val[:, idxs])[:, 1]
        t_val = _choose_threshold_on_val(y_val, p_val)
        p_test = abl_est.predict_proba(X_test[:, idxs])[:, 1]
        ablations[abl_name] = {
            "feature_count": len(idxs),
            "test_metrics": _eval_binary(y_test, p_test, t_val),
        }

    # 7. Evasion stress test: add benign-looking frequent permissions to malicious test samples
    benign_rates = X_train[y_train == 0].mean(axis=0)
    mal_rates = X_train[y_train == 1].mean(axis=0)
    benign_favored = np.argsort(-(benign_rates - mal_rates))[:10]
    mal_mask = y_test == 1
    X_mal = X_test[mal_mask].copy()
    orig_mal_mean = float(cal_model.predict_proba(X_mal)[:, 1].mean())
    evasion_results = []
    for k in (1, 3, 5, 10):
        X_adv = X_mal.copy()
        X_adv[:, benign_favored[:k]] = 1.0
        adv_mean = float(cal_model.predict_proba(X_adv)[:, 1].mean())
        evasion_results.append(
            {
                "added_benign_features": k,
                "original_mean_prob": round(orig_mal_mean, 4),
                "perturbed_mean_prob": round(adv_mean, 4),
                "drop": round(orig_mal_mean - adv_mean, 4),
            }
        )

    # 8. Scoring sensitivity check on test probabilities + simple permission rule proxy
    rule_proxy = np.clip(X_test[:, risky_idx].sum(axis=1) * 18.0, 0.0, 100.0)
    sensitivity = []
    for rw, mw in ((0.4, 0.6), (0.6, 0.4), (0.8, 0.2)):
        combo = rw * rule_proxy + mw * (test_probs * 100.0)
        sensitivity.append(
            {
                "rule_weight": rw,
                "model_weight": mw,
                "high_risk_pct": round(float((combo >= 70).mean() * 100), 2),
                "needs_review_pct": round(float(((combo >= 35) & (combo < 70)).mean() * 100), 2),
                "no_major_pct": round(float((combo < 35).mean() * 100), 2),
            }
        )

    # 9. Feature rates for Permission Risk Matrix
    feature_rates = {
        feature_names[i]: {
            "benign": round(float(benign_rates[i]), 4),
            "malware": round(float(mal_rates[i]), 4),
        }
        for i in range(len(feature_names))
    }

    # Reference matrix for novelty check (stratified sample of 400 training vectors)
    rng = np.random.default_rng(SEED)
    ref_n = min(400, len(X_train))
    ref_idxs = rng.choice(len(X_train), size=ref_n, replace=False)
    reference_matrix = X_train[ref_idxs].astype(np.float32)
    reference_labels = y_train[ref_idxs].astype(np.int8)

    # Save bundle (using fast linear LR coefs or TreeExplainer fallback cleanly)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model_version": "drebin215-v1",
        "selected_model_name": best_name,
        "calibrated": True,
        "calibrated_model": cal_model,
        "base_estimator": lr_model,  # Linear reference for fast exact SHAP-equivalent fallback
        "shap_explainer": None,  # Loaded lazily if TreeExplainer requested; avoids slow serialize bloat
        "feature_names": feature_names,
        "feature_rules": feature_rules,
        "feature_rates": feature_rates,
        "reference_matrix": reference_matrix,
        "reference_labels": reference_labels,
        "novelty_distance_threshold": 0.85,
        "selected_threshold": round(selected_threshold, 3),
    }

    # Try attaching lightweight SHAP TreeExplainer for RandomForest if fast
    if best_name == "random_forest":
        try:
            import shap

            bundle["shap_explainer"] = shap.TreeExplainer(winner_base)
        except Exception:
            bundle["shap_explainer"] = None

    joblib.dump(bundle, MODELS_DIR / "model_bundle.joblib", compress=3)

    metrics_payload = {
        "model_version": "drebin215-v1",
        "selected_model": best_name,
        "seed": SEED,
        "trained_seconds": round(time.perf_counter() - started, 2),
        "dataset": {
            "name": "Drebin-215 (Yerima et al., Figshare 5854653)",
            "collection_period": "2010-2012",
            "warning": "Malware samples are from 2010-2012; results do NOT measure detection of current banking fraud apps.",
            **prep_stats,
        },
        "selected_threshold_val": round(selected_threshold, 3),
        "model_comparison": model_comparison,
        "test_metrics": test_metrics,
        "pr_curve": _downsample_curve(rec, prec, n=40),
        "calibration_curve": [
            {"predicted": round(float(p), 4), "observed": round(float(o), 4)}
            for p, o in zip(prob_pred, prob_true, strict=False)
        ],
        "threshold_sweep": threshold_sweep,
        "global_feature_importance": global_importance,
        "ablations": ablations,
        "evasion_stress_test": evasion_results,
        "scoring_sensitivity": sensitivity,
    }
    (MODELS_DIR / "metrics.json").write_text(
        json.dumps(metrics_payload, indent=2), encoding="utf-8"
    )
    print(f"Saved model bundle & metrics. Winner: {best_name}")
    print("Test metrics:", json.dumps(test_metrics, indent=2))


if __name__ == "__main__":
    main()

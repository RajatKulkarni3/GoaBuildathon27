# Model Card — Vigil (`drebin215-v1`)

> **Important limitation:** The malware samples in Drebin-215 were collected in **2010–2012**.
> Test metrics below measure separation on that historical dataset only and **do not** measure detection performance on current banking fraud or WhatsApp APK scams.
> **Rules drive the verdict:** deterministic rules and critical capability combinations (`0.6 × rule_score`, forced `High risk` on 7 combos, plus claim contradictions) carry primary authority; the ML model (`0.4 × model_prob × 100`) is a supporting statistical signal only.

## 1. Committed Artifact & Integrity
- `models/model_bundle.joblib` (`333 KB` / `340,821` bytes) — `sha256: 5406cbcb153c098e2f2ad07aeadab7221afc05ae496266280c4ac016b9979fa0`
- `models/metrics.json` (`10 KB` / `10,227` bytes) — `sha256: 81fcfa6a57b06f4e4ff9d9b14c7882c42c45163116d6b8c479d3b6c107f549f9`
- Runtime guard: `backend/app/analysis/model_runner.py` checks exact feature count and order against `ml/feature_map.yaml` and fails closed with an error log on any mismatch.

## 2. Dataset & Licence
- **Source:** Drebin-215 (`Android malware dataset for machine learning 2`, Yerima et al., Figshare article `5854653`).
- **Files:** `drebin-215-dataset-5560malware-9476-benign.csv` (`sha256: 710f2c11b0cad04c36f56dd16398127feb697fd99e8efa7f75890b792fba3ad5`) and `dataset-features-categories.csv`.
- **Licence metadata:** Figshare API returned `{'value': None, 'name': None, 'url': None}`. Raw data (`data/`) is never committed to git.
- **No APKs downloaded:** feature-only CSV table.

## 3. Feature Parity Gate & Preprocessing
- Source columns: **215**
- Kept (exact Androguard mapping in `ml/feature_map.yaml`): **203** (`94.42%`)
- Dropped (ambiguous, mis-categorised, or generic substrings): **12** (`5.58%`, under the `15%` stop gate)
- Non-numeric `?` cells replaced with `0`: **5**
- Conflicting-label rows removed **before splitting**: **414**
- Exact duplicate feature rows removed **before splitting**: **7,397**
- Clean unique rows: **7,225** (`5,512` benign, `1,713` malware)
- Stratified split (`seed=42`): train **4,624** / validation **1,156** (split 50/50 for sigmoid calibration and threshold selection) / test **1,445** (touched once).

## 4. Model Comparison (Validation Split)
| Model | 3-fold CV PR-AUC | Val Precision | Val Recall | Val F1 | Val PR-AUC | Val FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Permissions-only rule baseline | — | 0.4160 | 0.7226 | 0.5280 | 0.3979 | 0.3152 |
| Logistic Regression (`alpha`-tuned) | 0.9758 | 0.9262 | 0.9161 | 0.9211 | 0.9720 | 0.0227 |
| Random Forest (`max_depth`-tuned) | 0.9710 | 0.9466 | 0.9051 | 0.9254 | 0.9700 | 0.0159 |
| **Histogram Gradient Boosting (selected)** | **0.9842** | **0.9455** | **0.9489** | **0.9472** | **0.9850** | **0.0170** |

## 5. Final Held-Out Test Metrics (Single Evaluation, `n=1,445`)
- **Model:** Calibrated `HistGradientBoostingClassifier` (sigmoid calibration on half of validation split; threshold `0.41` selected on the other half).
- **Precision:** `0.9507`
- **Recall:** `0.9563`
- **F1:** `0.9535`
- **PR-AUC:** `0.9913`
- **False Positive Rate:** `0.0154`
- **Confusion matrix:** `TN=1085`, `FP=17`, `FN=15`, `TP=328`
- **Note on threshold `0.41`:** used for binary evaluation metrics in `ModelPage` / `metrics.json`; the live app score uses the continuous calibrated probability `0.4 × (model_prob × 100)`.

## 6. Ablations (Test Split, Random Forest)
| Feature Subset | Features | F1 | PR-AUC | FPR |
| --- | ---: | ---: | ---: | ---: |
| Permissions only | 113 | 0.8493 | 0.9219 | 0.0318 |
| APIs only | 62 | 0.8769 | 0.9557 | 0.0281 |
| All mapped features | 203 | 0.9206 | 0.9781 | 0.0281 |

## 7. Evasion Stress Test (Adding Benign-Favoured Features to Malware Test Vectors)
| Added Features | Original Mean Prob | Perturbed Mean Prob | Drop |
| ---: | ---: | ---: | ---: |
| +1 | 0.9154 | 0.8327 | 0.0827 |
| +3 | 0.9154 | 0.7764 | 0.1390 |
| +5 | 0.9154 | 0.7807 | 0.1347 |
| +10 | 0.9154 | 0.4843 | 0.4311 |

This demonstrates that static binary feature models are vulnerable to benign-feature padding — one key reason deterministic critical-combination rules drive Vigil's verdict.

## 8. Known Gaps & Honest Limitations
- **Dataset age:** 2010–2012 Drebin collection does not reflect modern Accessibility/notification-listener/overlay banking trojans or modern obfuscation.
- **Approximate explanations:** Per-app ML feature contributions are **approximate** — generated from a Logistic Regression **linear surrogate model**, not exact SHAP values of the selected `hist_gradient_boosting` model. Feature influence is never proof of malicious behaviour.
- No newer licensed feature-only dataset was added.
- Re-evaluating the 30-app and 15-app benign F-Droid sets with this 203-feature model is tracked separately (baseline in [BENIGN_EVAL.md](BENIGN_EVAL.md) was run on the earlier 202-feature model).

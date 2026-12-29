# Model Card — Vigil (`drebin215-v1`)

> **Important limitation:** The malware samples in Drebin-215 were collected in **2010–2012**.
> Test metrics below measure separation on that historical dataset only and **do not** measure detection performance on current banking fraud or WhatsApp APK scams.

## 1. Dataset & Licence
- **Source:** Drebin-215 (`Android malware dataset for machine learning 2`, Yerima et al., Figshare article `5854653`).
- **Files:** `drebin-215-dataset-5560malware-9476-benign.csv` (`sha256: 710f2c11b0cad04c36f56dd16398127feb697fd99e8efa7f75890b792fba3ad5`) and `dataset-features-categories.csv`.
- **Licence metadata:** Figshare API returned `{'value': None, 'name': None, 'url': None}`. Neither raw data nor trained binaries (`data/`, `models/`) are committed to git.
- **No APKs downloaded:** feature-only CSV table.

## 2. Feature Parity Gate & Preprocessing
- Source columns: **215**
- Kept (exact Androguard mapping in `ml/feature_map.yaml`): **202** (`93.95%`)
- Dropped (ambiguous, mis-categorised, or generic substrings): **13** (`6.05%`, under the `15%` stop gate)
- Non-numeric `?` cells replaced with `0`: **5**
- Conflicting-label rows removed **before splitting**: **417**
- Exact duplicate feature rows removed **before splitting**: **7,400**
- Clean unique rows: **7,219** (`5,509` benign, `1,710` malware)
- Stratified split (`seed=42`): train **4,620** / validation **1,155** (split 50/50 for sigmoid calibration and threshold selection) / test **1,444** (touched once).

## 3. Model Comparison (Validation Split)
| Model | 3-fold CV PR-AUC | Val Precision | Val Recall | Val F1 | Val PR-AUC | Val FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Permissions-only rule baseline | — | 0.4412 | 0.7664 | 0.5600 | 0.4242 | 0.3019 |
| Logistic Regression (`alpha`-tuned) | 0.9741 | 0.9197 | 0.9197 | 0.9197 | 0.9737 | 0.0250 |
| Random Forest (`max_depth`-tuned) | 0.9702 | 0.9608 | 0.8942 | 0.9263 | 0.9755 | 0.0114 |
| **Histogram Gradient Boosting (selected)** | **0.9818** | **0.9882** | **0.9161** | **0.9508** | **0.9832** | **0.0034** |

## 4. Final Held-Out Test Metrics (Single Evaluation)
- **Model:** Calibrated `HistGradientBoostingClassifier` (sigmoid calibration on half of validation split; threshold `0.45` selected on the other half).
- **Precision:** `0.9525`
- **Recall:** `0.9386`
- **F1:** `0.9455`
- **PR-AUC:** `0.9880`
- **False Positive Rate:** `0.0145`
- **Confusion matrix:** `TN=1086`, `FP=16`, `FN=21`, `TP=321`

## 5. Ablations (Test Split, Random Forest)
| Feature Subset | Features | F1 | PR-AUC | FPR |
| --- | ---: | ---: | ---: | ---: |
| Permissions only | 113 | 0.8500 | 0.9188 | 0.0236 |
| APIs only | 61 | 0.8694 | 0.9576 | 0.0236 |
| All mapped features | 202 | 0.9242 | 0.9754 | 0.0118 |

## 6. Evasion Stress Test (Adding Benign-Favoured Features to Malware Test Vectors)
| Added Features | Original Mean Prob | Perturbed Mean Prob | Drop |
| ---: | ---: | ---: | ---: |
| +1 | 0.9098 | 0.8655 | 0.0443 |
| +3 | 0.9098 | 0.8046 | 0.1053 |
| +5 | 0.9098 | 0.8020 | 0.1078 |
| +10 | 0.9098 | 0.5005 | 0.4094 |

This demonstrates that static binary feature models are vulnerable to benign-feature padding — one key reason Vigil pairs the model with deterministic critical-combination rules and deep static analysers.

## 7. Known Gaps & Honest Limitations
- Malware age: 2010–2012 Drebin collection does not reflect modern Accessibility/notification-listener/overlay banking trojans or modern obfuscation.
- No newer licensed feature-only dataset was added.
- False-alarm benchmark on 50+ benign F-Droid APKs has **not** been run yet (no F-Droid APKs downloaded into `data/benign_apks/`).
- Feature contributions represent model influence only, never proof of malicious behaviour.

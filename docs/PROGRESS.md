# Vigil (APK Risk Analyser) — Progress Log

Last updated: 2026-12-30 (branch `hardening`)

## Latest Pushed Additions (`hardening` — not merged to `main`)
- Committed unchanged 30-APK official F-Droid baseline in [BENIGN_EVAL.md](BENIGN_EVAL.md) (`8becaa8`: **26/30** `No major indicators found`, **4/30** `High risk`, median `7.84s`).
- Exact hidden-payload inspection:
  - `org.koreader.launcher.fdroid`: `assets/module/koreader.7z` (`377abcaf271c0004`, entropy `7.997`, `partial=False`) — genuine 19.8 MB 7-Zip archive, kept flagged.
  - `org.localsend.localsend_app` & `dev.imranr.obtainium.fdroid`: `assets/flutter_assets/NOTICES.Z` (`1f8b080000000000`, entropy `7.995`/`7.994`, `partial=False`) — standard gzip magic bytes; fixed generally in `deep_analysers.py` (`not magic_hex.startswith("1f8b")`), keeping disguised DEX/APK checks running first across excluded extensions.
- Added inert `aapt2` fixture APK tests (`test_fixture_apks.py`: 6/6 critical combos verified via real upload pipeline; rules decided all 6), server/client/Android split-package rejection (`.apks`/`.xapk`/`.aab` + renamed bundles), and 100% statement & branch coverage across `claims.py`, `scorer.py`, `validator.py`, and `security.py` (**282/282 stmts, 120/120 branches**).
- Added Hindi & Marathi primary-path offline translations (`hi.ts`, `mr.ts`, native-speaker review banner, extended safety-claim filter), local PNG warning card (`warningCard.ts` with bundled `Noto Sans Devanagari` OFL + `@capacitor/filesystem`/`@capacitor/share`, offered only on `High risk`/`Needs review`), model-missing `"Limited check: model not loaded."` copy, Android Wi-Fi mode marked unsupported, `JUDGE_QA.md`, offline `DEMO.md`, `scripts/build_demo_fixture.py`, and `scripts/demo_preflight.py`.
- Verification: `70/70` pytest, `282/282` stmts / `120/120` branches (`100%`), `6/6` mutants killed, `16/16` Vitest, `4/4` Playwright + axe WCAG AA, `make android-debug` `BUILD SUCCESSFUL`.
- **Untested / canceled:** 3-app rerun + 15 new F-Droid holdout evaluation (`task-462`) was canceled by server restart before completing (no `benign_holdout_15.json` written). Physical phone test, 3-person user test, Docker runtime, and GitHub Actions CI check remain pending.

## Hardening Run Summary (`hardening` branch — not merged to `main`)
- Wrote [AUDIT.md](AUDIT.md) and [TEST_REPORT.md](TEST_REPORT.md).
- Hardened `validator.py` (encrypted/duplicate/spoofed-size/raw-NUL checks), `extractor.py` (process-group kill, stdout cap, prioritized API list, `/system/` command matching), `pipeline.py` & `main.py` (startup cleanup, stuck job recovery, delete-mid-run guard, Host/Origin CSRF & DNS-rebinding defence), `scorer.py` (`NaN` sanitization), `model_runner.py` (version/schema/NaN fail-closed), `explainer.py` (widened safety filter), `security.py` (pairing rate limit), `Dockerfile` & `docker-compose.yml`.
- Built streaming `MainActivity.java` `ACTION_SEND` share-to-scan bridge with cache cleanup and local `QrCodeSvg.tsx` for Wi-Fi pairing.
- Tested 2 real official F-Droid benign APKs (`markor` & `fdroid`): caught and fixed `.woff` high-entropy false positive (`markor` dropped from `High risk 70.0` → `No major indicators found 13.2`).
- Verification: `55/55` pytest (3x, **90%** line+branch coverage, `scorer.py` **100%/100%**, **6/6** mutants killed), `202/202` feature parity, `0` train/val/test leakage, `10/10` Vitest (3x), `4/4` Playwright + axe WCAG AA (3x), `make android-debug` green.


## Done
- **Docs & Rules:** Synced `docs/MASTER_PROMPT.md`, `docs/SPEC.md`, `.agents/AGENTS.md`, `AGENTS.md`.
- **Backend Core, Pipeline, API & CLI (pushed in `dc7e346`):**
  - Validator (size, magic, extension, ZIP bomb ratio, uncompressed limit, entry count, path traversal, SHA-256).
  - Subprocess-isolated Androguard extractor with timeout & partial fallback.
  - Five deep static analysers (hidden payloads, impersonation registry, call-graph reachability, source-to-sink heuristics, third-party libraries).
  - Signature **Promise vs. Proof** local claim-vs-capability contradiction checker.
  - `rules/catalogue.yaml` (20 rules + 7 critical scam combinations with citations and educational lessons).
  - Deterministic scorer (`0.6*rule + 0.4*model`, critical overrides, incomplete-parse & hidden-code guards, never says "safe").
  - Template explainer + optional mock-tested Gemini adapter (off by default, catalogue-ID-only payload, `"safe"` rejection fallback).
  - JSON & strictly HTML-escaped print-ready HTML exports, batch upload, search/filters, analytics, model info, Wi-Fi pairing with single-use codes & revocable tokens, `apkrisk scan` CLI.
  - P3 optional sandbox lab harness (`backend/app/analysis/sandbox.py`, disabled by default, fail-closed isolation checks, bait OTP matcher).
  - Verified: `ruff check`, `ruff format --check`, `pytest` (28/28 passed).
- **ML Pipeline (Real Drebin-215 Training & Evaluation):**
  - Feature parity gate: `202/215` features kept (`6.05%` dropped).
  - Removed `417` conflicting-label rows and `7,400` exact duplicates before splitting (`7,219` clean rows).
  - Winner: calibrated `hist_gradient_boosting` (`Precision=0.9525, Recall=0.9386, F1=0.9455, PR-AUC=0.9880, FPR=0.0145` on held-out test split).
  - Recorded ablations, evasion stress test, and 2010–2012 dataset warning in `docs/MODEL_CARD.md`.
- **Frontend UI, Expert ECharts & Android Client:**
  - Vigil design system (`index.css`, light/dark theme toggle, `48px`+ touch targets, accessible tap/hover/keyboard tooltips, never says "safe").
  - Primary screens: `CheckPage` (drag-drop, file picker, optional Promise vs. Proof prompt, live plain-word progress, labelled `Sample` cards), `ResultPage` (10-second verdict hero, 3 plain reasons, contradictions, next steps, `"I already installed it"`, share summary, `"Show details"`), `HistoryPage` (past checks, delete, Expert search/filter/side-by-side comparison), `HelpPage` (India `1930` / `cybercrime.gov.in`, US, UK checklists, common scams, lessons), `ConnectionPage` (USB default + opt-in Wi-Fi pairing UI).
  - Expert view toggle (off by default) unlocking `AnalyticsPage` & `ModelPage` with interactive Apache ECharts (score breakdown, model contribution waterfall, permission comparison matrix, static reference graph, analytics distributions/heatmap, confusion matrix, PR curve, calibration plot, interactive threshold slider, feature importance, ablations) + accessible table fallbacks beneath every chart.
  - `AndroidManifest.xml` updated with `ACTION_SEND` share-to-scan intent filter (no `REQUEST_INSTALL_PACKAGES`).
  - Playwright screenshots visually reviewed at laptop (`1280×800`) and phone (`390×844`); polish applied for centered claim toggle, wrapping sample badges, and mobile Expert nav tabs.
  - Updated `ARCHITECTURE.md`, `THREAT_MODEL.md`, `DEPLOYMENT.md`, `MOBILE_TESTING.md`, `DEMO.md`, `README.md`, `.github/workflows/ci.yml`.

## Code Audit & Fixes (2026-12-30)
Independent source-code review against `docs/PROGRESS.md`, `docs/MODEL_CARD.md`, `docs/THREAT_MODEL.md`, `docs/MOBILE_TESTING.md`, and `docs/SPEC.md` found and fixed:
- **Docker / startup / CI crash fixed:** `backend/app/analysis/model_runner.py` imported `joblib` and `numpy` at module top level while `Dockerfile`, `start.sh`, `start.bat`, and `.github/workflows/ci.yml` (`frontend` job) installed `--no-dev` without `--extra analysis --extra ml`. `Dockerfile` also omitted `COPY rules/ ./rules/`, and `docker-compose.yml` set `read_only: true` without writable `/app/data` or `/app/uploads`. Fixed all five files and lazy-imported `joblib`/`numpy` in `model_runner.py`.
- **Extractor safety & accuracy fixed:** `backend/app/analysis/extractor.py` now reads ZIP inspection samples via bounded `zf.open(...).read(65536)` (instead of `zf.read(...)[:65536]`), honors `callgraph_budget` with a deadline inside the DEX loop, prioritizes app-owned classes before SDKs when populating `method_api_map`, removes unused dead code (`xml_text`, `url_re`), and passes `registry_path` in `_minimal_zip_fallback`.
- **Deep analyser honesty & reachability fixed:** `backend/app/analysis/deep_analysers.py` now performs bounded multi-hop BFS (up to depth 4) instead of single-hop reachability, uses word-boundary matching for brand `name_aliases`, clarifies when `cert_sha256` is not yet recorded in `rules/impersonation_registry.yaml`, and marks `hidden_payloads_status="could_not_analyse"` on `zip_fallback`.
- **Model contribution honesty:** `ml/train.py` saves `selected_model_name="hist_gradient_boosting"` with `shap_explainer=None` and `base_estimator=lr_model`; `model_runner.py` now states explicitly when contributions come from a Logistic Regression linear surrogate rather than exact SHAP of the selected model.
- **Safety guardrail & claim matching tightened:** `backend/app/analysis/explainer.py` expands the `"safe"` rejection guardrail to catch phrases like `"appears safe"`, `"harmless"`, `"no risk"`, and band-downplaying replies. `backend/app/analysis/claims.py` uses word-boundary regexes so `"postponed"`, `"powerful"`, `"defined"`, and `"billion"` do not trigger false claim hints.
- **API list scaling:** `backend/app/api/routes.py` filters `band` in SQL and stops loading `report_json` blobs on `GET /api/scans`.
- **Feature parity bug noted:** `ml/prepare.py` had `"android.content.Context.registerReceiver"` (missing leading `L`) causing `Landroid.content.Context.registerReceiver` to be dropped. Key fixed; requires retraining on a machine with `data/` to regenerate `ml/feature_map.yaml` and `models/`.
- **Frontend fixes:** `ChartCard.tsx` now re-renders ECharts on Light/Dark theme toggle; `ResultPage.tsx` uses authenticated `downloadExport()` (Bearer token works in Wi-Fi mode) and links `"Learn more"` to `/help#lesson-<id>` with scroll-to-section in `HelpPage.tsx`; `ModelPage.tsx` computes confusion matrix total dynamically; `CheckPage.tsx` extends polling to cover the 60s backend timeout; `ConnectionPage.tsx` / `platform/index.ts` persist `tokenId` so token revoke survives reload.
- **Regression tests added** in `backend/tests/test_analysis.py` (expanded LLM rejection, multi-hop reachability, word-boundary claim hints).

## Remaining Gap Closure (2026-12-30)
Completed all 6 follow-up engineering items without inventing hashes or weakening security defaults:
1. **Android Share-to-Scan Bridge:** Added [ShareToScanPlugin.java](frontend/android/app/src/main/java/com/rajatkulkarni/apkriskanalyser/ShareToScanPlugin.java), registered it in `MainActivity.java` (`onCreate` + `onNewIntent` + startup stale-cache cleanup), wired `platform/index.ts`, and added confirmation/discard UI in `CheckPage.tsx`. Validates MIME/extension, ≤ 100 MB cap, and ZIP magic; uploads via native streaming `HttpURLConnection` (refusing plain HTTP to public hosts); always deletes temp cache copy in `finally` or on discard.
2. **Android LAN Wi-Fi Mode & QR Pairing:** Kept release `src/main/res/xml/network_security_config.xml` strict (`localhost`/`127.0.0.1` only) and added Gradle debug override `src/debug/res/xml/network_security_config.xml` for local RFC1918 LAN pairing (since Android XML does not support CIDR ranges). Installed `qrcode` + `@types/qrcode` and updated `ConnectionPage.tsx` with scannable QR generation (`{"url","code"}`), `BarcodeDetector` camera scanning, and smart paste parsing.
3. **ML Feature Parity & Impersonation Registry:** Fixed `Process.start` in `ml/prepare.py` and `ml/feature_map.yaml` to `Ljava/lang/Process;->start` (no longer matches `Thread;->start`), restored `Landroid.content.Context.registerReceiver` (`203/215` kept, `12` dropped = `5.58%`). Kept `cert_sha256: null` and `icon_sha256: null` in `rules/impersonation_registry.yaml` (official sources do not publish raw digests, and Vigil never invents hashes), adding explicit `validation_policy` fallback rules enforced in `deep_analysers.py`.
4. **Streaming ZIP Validator Hardening:** Updated `backend/app/analysis/validator.py` with bounded streaming decompression verification via `zf.open(info, "r")` (no disk extraction), checking actual decompressed byte counts, compression ratios, metadata consistency, and CRC-32 integrity.
5. **Backend Test Coverage:** Added `test_rejects_forged_zip_header_size` (`test_validator.py`), `test_feature_map_yaml_vectorization_and_parity` and `test_impersonation_registry_policy_and_verified_cert_fixture` (`test_analysis.py`), and `test_real_binary_apk_exercises_androguard_extraction` (`test_api.py`, constructing a spec-valid binary AXML + DEX 035 APK in memory with zero committed APKs).
6. **Docs Updated:** Updated `MOBILE_TESTING.md`, `THREAT_MODEL.md`, and `PROGRESS.md`.

## Verification Summary
- **Verified in this Windows checkout (2026-12-30):**
  - Installed `uv 0.14.0` + Python `3.12.16` and synced `--frozen --extra dev --extra analysis --extra ml` (72 packages including `androguard==4.1.4`, `scikit-learn==1.10.0`, `shap==0.54.1`).
  - Backend `uv run ruff check .` — **All checks passed (0 errors)**.
  - Backend `uv run ruff format --check .` — **49 files already formatted**.
  - Backend `uv run pytest -v` — **33 passed (33)** in 12.95s (including real Androguard extraction of in-memory binary AXML + DEX 035 APK, forged ZIP header check, `ml/feature_map.yaml` parity/vectorization, and impersonation registry policy tests; 1 upstream `StarletteDeprecationWarning`).
  - Frontend `npm install qrcode @types/qrcode` — **succeeded** (265 packages; npm audit reported 2 vulnerabilities: 1 moderate, 1 high).
  - Frontend `npm run lint` (`tsc -b --noEmit`) — **passed** (0 errors).
  - Frontend `npm run test` (`vitest run`) — **4 passed (4)** (351 ms).
  - Frontend `npm run build` (`vite build`) — **passed** (1.08s; 708 modules; warning: single 1,480.8 kB chunk).
  - `git diff --check` — **clean**.
- **Skipped (missing local data/hardware/SDK on this Windows host):**
  - `ml/prepare.py` + `ml/train.py` retraining (`data/` and `models/` are absent in this checkout).
  - Android Gradle build (`make android-debug`) — JDK 21 and Android SDK are not installed on this host.
  - Physical Android phone checklist (`docs/MOBILE_TESTING.md`), Playwright E2E (`npm run test:e2e`), Docker build (`docker compose up --build`), 50+ benign F-Droid APK false-alarm check, and 3-person non-technical user test.

## Remaining Manual Steps
- Re-run `ml/prepare.py` and `ml/train.py` where `data/` exists so `models/` matches the updated `203/215` feature map (`Process.start` + `registerReceiver` fixes).
- Install JDK 21 & Android SDK on this machine (or build in GitHub Actions CI) to compile `ShareToScanPlugin.java` / `MainActivity.java`, then test all physical-phone items in `docs/MOBILE_TESTING.md` (USB tunnel, 100 MB upload, share-to-scan from WhatsApp/Files, LAN Wi-Fi QR pairing, cache deletion, back button, lost connection).
- Populate `cert_sha256` / `icon_sha256` in `rules/impersonation_registry.yaml` only by inspecting official signed APKs with `apksigner verify --print-certs`.
- Download 50+ benign F-Droid APKs into gitignored `data/benign_apks/` and run `uv run python ml/evaluate.py` to measure false alarms.
- Conduct 3-person non-technical user test and record findings.

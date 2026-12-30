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

## Verification Summary
- Backend: `uv run ruff check . && uv run ruff format --check . && uv run pytest` — **28 passed**
- Frontend: `npm run lint`, `npm run test` (**4 passed**), `npm run build`, `npm run test:e2e` (**2 passed**)
- Android: `make android-debug` — **BUILD SUCCESSFUL** (`frontend/android/app/build/outputs/apk/debug/app-debug.apk`, 5.0 MB, gitignored)

## Pending Manual Follow-ups
- Physical Android phone testing (`docs/MOBILE_TESTING.md`: USB tunnel, 100 MB upload, share-to-scan, cache deletion, back button, lost connection).
- Run `gh auth login` to check GitHub Actions CI runs from CLI.
- Download 50+ benign F-Droid APKs into gitignored `data/benign_apks/` and run `uv run python ml/evaluate.py` to measure false alarms.
- Conduct non-technical user test with 3+ participants and record feedback.
- Docker daemon was not running locally (CI builds the Docker image).
- P3 live emulator execution intentionally off by default pending clean dedicated emulator setup.

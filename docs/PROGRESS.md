# Vigil (APK Risk Analyser) — Progress Log

Last updated: 2026-12-29

## Done
- **Stage A & Docs Sync:** Synced `docs/MASTER_PROMPT.md`, `docs/SPEC.md`, `.agents/AGENTS.md`, `AGENTS.md`.
- **Backend Core & Analysis Pipeline:**
  - `core/config.py`, `core/helplines.py` (India `1930` / `cybercrime.gov.in`, US, UK), `core/security.py` (Wi-Fi pairing + single-use short-lived codes + revocable tokens).
  - `db/models.py` & `db/session.py` (SQLModel/SQLite job queue and report store — APKs never persisted).
  - `analysis/validator.py` (size, magic bytes, extension, ZIP bomb ratio, uncompressed cap, entry count, path traversal, SHA-256).
  - `analysis/extractor.py` (Androguard subprocess extractor with timeout + partial fallback).
  - `analysis/deep_analysers.py` (hidden payloads, impersonation against verified-source-only registry, call-graph reachability, source-to-sink heuristics, third-party library separation).
  - `analysis/claims.py` (Promise vs. Proof local claim-vs-capability contradiction checker).
  - `rules/catalogue.yaml` & `analysis/rules.py` (20 individual rules + 7 critical scam combinations with citations and educational lessons).
  - `rules/impersonation_registry.yaml` (official packages; zero invented certificate hashes).
  - `analysis/model_runner.py` (calibrated inference, contribution explanations, novelty check, permission comparison matrix).
  - `analysis/scorer.py` (`0.6*rule + 0.4*model`, critical overrides, incomplete-parse & hidden-code guards, never says "safe").
  - `analysis/explainer.py` (calm template explainer + optional Gemini adapter off by default, strict catalogue-only payload, `"safe"` rejection fallback).
  - `analysis/samples.py` (3 visibly labelled synthetic `Sample` reports).
  - `analysis/exports.py` (JSON & XSS-escaped print-ready HTML export).
  - `analysis/sandbox.py` (P3 optional sandbox lab harness, disabled by default, strict isolation checks, bait OTP matcher).
  - `analysis/pipeline.py`, `api/schemas.py`, `api/routes.py`, `cli/main.py`, `main.py`.
- **ML Pipeline (Real Drebin-215 Run):**
  - Downloaded Drebin-215 feature-only CSVs into gitignored `data/raw/`.
  - Feature parity gate: kept `202/215` features (`6.05%` dropped, under `15%` gate).
  - Removed `417` conflicting-label rows and `7,400` exact duplicate rows before splitting (`7,219` clean rows).
  - Trained & compared permissions baseline, LR, RF, and HGB; winner `hist_gradient_boosting` calibrated with sigmoid on held-out calibration split, threshold `0.45` selected on separate validation slice, test set evaluated once: `Precision=0.9525, Recall=0.9386, F1=0.9455, PR-AUC=0.9880, FPR=0.0145`.
  - Documented exact metrics, ablations, and evasion stress test in `docs/MODEL_CARD.md`.
- **Verification:** `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest` (28/28 passed), regenerated `frontend/src/api/schema.d.ts`.

## In Progress
- Building full Frontend UI (Vigil design system, primary screens, Promise vs. Proof UI, Expert view toggle, interactive ECharts visualizations, Analytics, Model page, Comparison, Batch upload, Connection/QR pairing screen, Android share-to-scan intent + cache cleanup).

## Next
1. Complete Frontend UI + ECharts + i18n + light/dark toggle + responsive phone/laptop layout.
2. Add Android share-to-scan intent filter & file cache cleanup adapter.
3. Run Vitest, TypeScript lint, Vite build, Playwright E2E + laptop/phone screenshots, and `make android-debug`.
4. Update `ARCHITECTURE.md`, `THREAT_MODEL.md`, `DEPLOYMENT.md`, `MOBILE_TESTING.md`, `DEMO.md`, `README.md`, `.github/workflows/ci.yml`.
5. Commit and push completed product to `main`.

## Known Problems / Manual Follow-ups
- `gh` CLI is not authenticated — run `gh auth login` to check GitHub Actions runs.
- Docker daemon is not running locally.
- No physical Android phone connected (`docs/MOBILE_TESTING.md` manual verification pending).
- F-Droid 50+ benign APK false-alarm benchmark not run yet.
- Non-technical user test (3+ people) requires user manual run.

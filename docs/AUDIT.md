# Baseline Audit — Vigil (APK Risk Analyser)

Audited at commit `e18864f` on branch `hardening` before making any hardening edits.

## Baseline Checks Executed
- `uv run ruff check .` → Passed (0 errors)
- `uv run ruff format --check .` → Passed (50 files already formatted)
- `uv run pytest -v` → **28 passed, 0 failed**
- `cd frontend && npm run lint` → Passed
- `cd frontend && npm run test` → **4 passed, 0 failed**
- `cd frontend && npm run build` → Passed
- `cd frontend && npm run test:e2e` → **2 passed, 0 failed**
- `make android-debug` → **BUILD SUCCESSFUL** (`app-debug.apk`, 5.0 MB)

## Feature Audit Matrix
| Feature | Status | Evidence / Findings |
| --- | --- | --- |
| Upload validator (`validator.py`) | **Partial** | Checks size, extension, ZIP magic, manifest, entry count, uncompressed cap, ratio, traversal. **Missing:** encrypted entry rejection (`flag_bits & 0x1`), duplicate entry names, actual decompressed byte count verification (false declared size protection), nested archive detection warning, uppercase `.APK` explicit tests, exact boundary tests. |
| Subprocess extractor (`extractor.py`) | **Partial** | Runs Androguard in child process with `timeout`. **Missing:** process-group kill (`start_new_session` + `killpg`), stdout size cap, memory cap (`RLIMIT_AS`), strict crash/garbage-output tests. |
| Startup cleanup & stuck job recovery (`main.py`, `pipeline.py`) | **Missing** | Lifespan creates `uploads/` and tables only. Does **not** unlink leftover temp files from crashed runs or mark stuck `queued`/`validating`/`extracting` jobs as `failed` on startup. |
| Deleting scan while running (`pipeline.py`) | **Partial** | At start of job checks `record is None`, but before final commit could raise or recreate deleted record if deleted mid-scan. |
| Scoring & bands (`scorer.py`) | **Works (needs property tests)** | Deterministic formula `0.6*rule + 0.4*model + claim_bonus`, critical override, partial/hidden guards. Needs Hypothesis property tests, boundary tests (`34.999`, `35`, `69.999`, `70`), NaN prob guard, and mutation testing. |
| Model runner & feature parity (`model_runner.py`, `ml/feature_map.yaml`) | **Partial** | Loads `model_bundle.joblib`, checks Jaccard novelty. **Risks/gaps:** no `NaN`/`inf` probability guard, no schema/version mismatch fail-closed check, unverified whether all 202 mapped features can actually fire from `extractor.py`'s emitted strings. |
| Model-missing behaviour | **Works (needs UI clarity + STOP check)** | Falls back to `rule_weight=1.0, model_weight=0.0` (uses full rule score). UI shows `ML estimate: n/a` only inside details. Needs clearer notice + one-command build instructions. Changing formula is a **STOP** item. |
| Rules & critical combinations (`rules/catalogue.yaml`) | **Works (needs per-rule & FP tests)** | 20 rules + 7 combinations exist. Needs positive+negative test for every single rule/combo and legitimate app profile false-alarm tests. |
| Promise vs. Proof (`claims.py`) | **Partial** | 7 categories + local keyword detection + `+5`/cap `+15`. Needs full matrix tests, Hindi/Marathi/prompt-injection/long-message tests, and verification that pasted text is never logged/stored/exported. |
| Explainer & safety wording (`explainer.py`) | **Partial** | Template default, strict allowlist LLM payload. **Bug:** Gemini safety filter only checks 3 phrases (`" is safe"`, `"completely safe"`, `"100% safe"`), missing `"safe to install"`, `"looks safe"`, `"harmless"`, `"trusted"`, `"verified genuine"`, `"not malicious"`, etc. |
| HTML/JSON exports (`exports.py`) | **Works (needs hostile fuzz tests)** | Uses `html.escape(..., quote=True)`. Needs hostile payload tests across every single dynamic field. |
| REST API & browser CSRF/DNS rebinding (`main.py`, `routes.py`) | **Partial** | CORS restricts origins, but no `Host` / cross-site `Origin` enforcement for state-changing requests to `127.0.0.1` (malicious websites can attempt CSRF-style `POST`/`DELETE` on localhost). |
| Wi-Fi pairing & auth (`security.py`, `routes.py`) | **Partial** | Single-use hashed codes + revocable tokens. **Bugs/gaps:** no rate limiting on `/api/pairing/exchange`, no QR SVG, Docker port-forward shows bridge IP instead of `127.0.0.1`, and `network_security_config.xml` blocks cleartext LAN HTTP on Android (**STOP** item). |
| Docker packaging (`Dockerfile`, `docker-compose.yml`) | **Broken** | `Dockerfile` omits `analysis` & `ml` extras, omits `rules/` and `ml/`, and `docker-compose.yml` sets `read_only: true` without writable tmpfs/volume for `/app/data` and `/app/uploads`. |
| Android share-to-scan bridge (`MainActivity.java`) | **Missing** | `ACTION_SEND` intent filter is in `AndroidManifest.xml`, but `MainActivity.java` only calls `EdgeToEdge.enable(this)` and does **not** forward shared APKs to the WebView or clean cached copies. |
| Frontend & Accessibility | **Partial** | Clean primary UX, Expert view toggle, ECharts + table fallbacks. Needs axe accessibility tests, dark/light/360/390/1280px checks, corrupt `localStorage` resilience, mid-poll server death handling, and clearer `0.45` threshold explanation on `ModelPage`. |
| Benign F-Droid APK evaluation | **Missing** | No F-Droid APKs present in `data/benign_apks/`; real-world latency/memory/false-alarm rates unmeasured. |
| Hindi / Marathi i18n | **Missing** | Only `en.ts` exists (optional step after everything else is done). |
| Non-technical user test & physical phone test | **Not tested** | Requires user/physical device (**STOP** item). |

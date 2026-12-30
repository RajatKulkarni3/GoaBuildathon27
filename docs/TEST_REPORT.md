# Test & Hardening Report — Vigil (APK Risk Analyser)

Branch: `hardening` (branched from `main` at `e18864f`; **not merged to `main`**).

## 1. Bugs Found & Fixed During Hardening
1. **`validator.py` (HIGH):** Missing encrypted ZIP entry rejection (`flag_bits & 0x1`), duplicate entry rejection, actual decompressed byte count verification (spoofed size header defence), and raw central-directory NUL-byte filename scanning (Python's `zipfile` truncates `\x00` on read). Fixed using bounded 8 MB tail scan so 100 MB uploads do not buffer into RAM.
2. **`extractor.py` (HIGH):** Process-group kill (`start_new_session=True` + `os.killpg`) on timeout, 16 MB stdout cap against runaway child output, class-reference extraction (`new-instance`/`const-class`/`check-cast`), priority ordering before capping `api_calls` (prevents alphabetical truncation from dropping `Ljava/*`, `Ljavax/*`, `Ldalvik/*`, `Lorg/apache/*` ML features), and substring match for `/system/bin` and `/system/app` commands.
3. **`pipeline.py` & `main.py` (HIGH):** Added startup cleanup of orphaned `uploads/tmp-*.upload` files, recovery of jobs left stuck in non-terminal states across restarts, and mid-run deletion guards so deleting a scan never recreates it.
4. **`main.py` (HIGH):** Added localhost DNS-rebinding `Host` check and cross-origin state-changing `Origin` check (allowing strict same-origin `http(s)://<host>` after Playwright caught `:8000` port mismatch!).
5. **`scorer.py` (MEDIUM — caught by Hypothesis!):** When `rule_score=NaN`, `total_score` was sanitized to `0.0` but `ScoreBreakdown.rule_score` returned raw `nan`, violating determinism (`nan != nan`). Fixed to return `round(safe_rule_score, 1)`.
6. **`model_runner.py` (MEDIUM):** Added fail-closed verification for `model_version`, `feature_names`/`feature_rules` schema consistency, and `NaN`/infinite/out-of-range probabilities.
7. **`explainer.py` (MEDIUM):** Widened forbidden safety-claim filter from 3 phrases to block `"safe to install"`, `"looks safe"`, `"harmless"`, `"verified genuine"`, `"not malicious"`, `"zero risk"`, `"completely fine"`, `"is trusted"`, `"trusted app"` while allowing approved disclaimers (`"trusted device"`, `"cannot guarantee an app is free from harm"`).
8. **`security.py` & `routes.py` (MEDIUM):** Added sliding-window rate limit (5 attempts / 60 s → `429`) on `/api/pairing/exchange`.
9. **`deep_analysers.py` (HIGH — caught by real F-Droid APK testing!):** `net.gsantner.markor_164.apk` triggered a false-positive `High risk` (`COMBO_HIDDEN_PAYLOAD_NET`) because compressed `.woff` KaTeX web fonts had entropy `7.99`. Added `.woff` (and common media formats) to the high-entropy exclusion list while keeping magic-byte disguised-DEX/APK detection running *first*. Result: Markor moved from `High risk (70.0)` to `No major indicators found (13.2)`.
10. **`Dockerfile` & `docker-compose.yml` (HIGH):** Updated `Dockerfile` to copy `rules/` and `ml/` and install `--extra analysis --extra ml`; added writable `/app/data` volume, read-only `/app/models`, and `/app/uploads` tmpfs in `docker-compose.yml`.
11. **Android share-to-scan bridge (`MainActivity.java`):** Implemented streaming `ACTION_SEND` content-URI reader (sanitizes display names, enforces 100 MB cap, streams disk→HTTP without base64 RAM bloat, deletes cached copy on success/failure/cancel/startup, handles cold & warm starts).
12. **Local QR code SVG (`QrCodeSvg.tsx`):** Added locally generated QR SVG for Wi-Fi pairing with text fallback (zero external network calls).
13. **Model-missing & `0.45` threshold UX:** Added explicit rules-only banner on `CheckPage` and `ResultPage` with one-command train snippet, and clarified on `ModelPage` that `0.45` is an offline binary validation threshold, not the live 35/70 band formula.

## 2. Test Counts & Coverage
| Suite | Command | Result | Coverage |
| --- | --- | --- | --- |
| Backend lint & format | `uv run ruff check . && uv run ruff format --check .` | Passed (0 errors) | — |
| Backend tests (3x runs) | `uv run pytest -q` | **55 passed, 0 failed** (3 consecutive runs) | **90%** line+branch overall (`scorer.py` **100%/100%**, `exports.py` **100%**, `claims.py` **96%**, `security.py` **94%**, `validator.py` **87%**, `rules.py` **96%**, `sandbox.py` **96%**) |
| Targeted AST mutation testing | `uv run python scripts/mutate_check.py` | **6/6 mutants killed (100%)** | `scorer.py` & `claims.py` |
| Feature parity (synthetic) | `test_all_202_mapped_features_can_fire` | **202/202 fired** | 0 dead features |
| Drebin-215 split leakage check | `splits.npz` row hash overlap | **0 overlap** train↔val, train↔test, val↔test | 4,620 / 1,155 / 1,444 clean unique rows |
| Frontend type check | `cd frontend && npm run lint` | Passed (0 errors) | — |
| Frontend unit tests (3x runs) | `cd frontend && npm run test` | **10 passed, 0 failed** (3 consecutive runs) | **43.6% stmts / 45.9% lines** (below 80% target — listed honestly as remaining gap) |
| Frontend E2E + axe WCAG AA (3x runs) | `cd frontend && npm run test:e2e` | **4 passed, 0 failed** (laptop `1280×800` & phone `390×844`, light & dark, `360px` overflow check, corrupt `localStorage`, QR SVG) | Zero critical/serious axe violations |
| Android debug APK | `make android-debug` | **BUILD SUCCESSFUL** (`app-debug.apk`, gitignored) | Compiles `MainActivity.java` bridge cleanly |

## 3. Real Benign F-Droid APK Evaluation (2 APKs — lean due to 2.7 GB free disk)
| APK | Size | Parse | Non-zero ML Features | Rule Score | Model Prob | Band | Final Score | Time |
| --- | ---: | --- | --- | ---: | ---: | --- | ---: | ---: |
| `net.gsantner.markor_164.apk` | 11.3 MB | Complete (`partial=False`) | 22/202 (`api: 19, permission: 3`) | 22.0 | `0.0003` | `No major indicators found` | `13.2` | `5.18s` |
| `org.fdroid.fdroid_2000053.apk` | 12.2 MB | Complete (`partial=False`) | 26/202 (`api: 9, intent: 3, permission: 14`) | 33.0 | `0.0001` | `No major indicators found` | `19.8` | `7.63s` |

*(Note: F-Droid apps do not represent banking apps, and only 2 APKs were downloaded to stay safely within 2.7 GB free disk space. Full 50-APK benchmark: **not tested**.)*

## 4. Known Gaps & Items Marked "Not Tested"
- **Frontend unit coverage:** currently `45.9%` lines (below the `80%` stretch goal). Additional Vitest specs for `ChartCard`, `HistoryPage` comparison, and `ConnectionPage` pairing interactions would close this gap.
- **Branch coverage on `validator.py` (87%), `claims.py` (96%), `security.py` (94%):** a few rare OS-error/expiry branches remain uncovered (`scorer.py` is 100%/100%).
- **Docker build & runtime:** **not tested** locally because the Docker daemon is not running.
- **GitHub Actions CI:** **not tested** via CLI (`gh` is not authenticated).
- **Physical Android phone testing:** **not tested** (no device attached) — see manual checklist in [MOBILE_TESTING.md](MOBILE_TESTING.md).
- **3-person non-technical user test:** **not tested** (requires human participants).
- **Hindi / Marathi UI strings:** **not added** (deferred until remaining STOP decisions and phone tests complete).
- **Peak memory profiling across 10–50 benign APKs:** **not tested**.
- **Clean-clone test of `start.sh` / `start.bat`:** **not tested**.

## 5. STOP Items Awaiting Your Decision
1. **Model-missing scoring formula:** currently falls back to `rule_weight=1.0, model_weight=0.0` (100% rule score). Confirm whether you want to keep this or cap/change the formula.
2. **Android Wi-Fi cleartext traffic:** `network_security_config.xml` intentionally restricts cleartext HTTP to `localhost`/`127.0.0.1` only. As a result, **Wi-Fi mode to `http://192.168.x.x:8000` is blocked by Android OS** unless you approve LAN cleartext or TLS.
3. **Bands, thresholds, weights, and rules:** unchanged (`0.6`/`0.4`, `35`/`70`, `No major indicators found` / `Needs review` / `High risk`).
4. **Impersonation certificate SHA-256 hashes:** left `null` in `rules/impersonation_registry.yaml` until you supply verified official APKs.
5. **Drebin-215 Figshare licence:** API returned `{'value': None, 'name': None, 'url': None}` (already recorded in `MODEL_CARD.md`).

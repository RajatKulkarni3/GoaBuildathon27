# Architecture — Vigil (APK Risk Analyser)

```
Web browser / Android app (same React + Vite + Capacitor UI)
        │  REST (USB localhost adb reverse by default; opt-in Wi-Fi token mode)
        ▼
FastAPI (backend/app/main.py) + SQLite job queue & report store
        │
        ├─ 1. Validator      (size, extension, ZIP magic, bomb ratio, path traversal, SHA-256)
        ├─ 2. Extractor      (Androguard in isolated child subprocess with hard timeout)
        ├─ 3. Deep Analysers (hidden payloads, impersonation, reachability, source-to-sink, libraries)
        ├─ 4. Rules          (rules/catalogue.yaml — 20 rules + 7 critical scam combinations)
        ├─ 5. Claim Check    (Promise vs. Proof local deterministic contradiction check)
        ├─ 6. ML Model       (Drebin-215 calibrated HGB + contribution vector + novelty index)
        ├─ 7. Scorer         (0.6 rule + 0.4 model, critical overrides, incomplete/hidden guards)
        ├─ 8. Explainer      (template default; optional Gemini with catalogue-ID-only allowlist)
        └─ 9. Cleanup        (temporary APK deleted in finally block on success OR failure)
```

## Key Design Decisions
- **Single deployable service:** FastAPI serves `frontend/dist` and REST endpoints from `127.0.0.1:8000`.
- **Single UI codebase:** Capacitor wraps the exact React build for Android (`frontend/android/`).
- **Platform adapter:** `frontend/src/platform/index.ts` isolates server URL, auth tokens, and native sharing.
- **No APK persistence:** uploaded files stream to random temp filenames and are unlinked in `finally`.
- **OpenAPI-driven types:** `make openapi-types` regenerates `frontend/src/api/schema.d.ts` directly from FastAPI.
- **Optional P3 sandbox lab:** `backend/app/analysis/sandbox.py` is disabled by default (`SANDBOX_ENABLED=false`) and refuses to run unless all six isolation checks pass.

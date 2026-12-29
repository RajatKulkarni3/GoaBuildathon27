# Vigil (APK Risk Analyser)

Repository: <https://github.com/RajatKulkarni3/GoaBuildathon27>

Static-first Android APK risk analyser built to help a worried, non-technical person decide **before installing** an app received over WhatsApp, SMS, or email — without ever running it on their phone.

- **Web & Android share one codebase** (React + TypeScript + Vite + Tailwind CSS + Apache ECharts + Capacitor Android).
- **Backend & ML:** FastAPI + SQLModel/SQLite + Androguard (subprocess-isolated) + scikit-learn/Drebin-215 calibrated model.
- **Calm, jargon-free primary path** + optional **Expert view** toggle with interactive charts, comparison, batch upload, JSON/HTML exports, and model diagnostics.
- **Works fully without any LLM API key** (template explanations by default; optional Gemini adapter sends only fixed catalogue IDs and rejects `"safe"` claims).

## Non-Negotiable Safety Rules
- Static analysis by default; uploaded APKs are deleted in a `finally` block right after scanning (success or failure).
- Never calls an app `"safe"` — bands are **`High risk`**, **`Needs review`**, and **`No major indicators found`**, and every result reminds users to use the official app store.
- Deterministic scoring (`0.6 × rules + 0.4 × model`, configurable) with critical scam-combination overrides and incomplete-parse / hidden-code guards.
- Zero APKs, datasets, models, secrets, or keystores committed to git.

## Quick Start (One Command)
```bash
git clone https://github.com/RajatKulkarni3/GoaBuildathon27.git
cd GoaBuildathon27
./start.sh          # or: docker compose up --build  (Windows: start.bat)
```
Open <http://127.0.0.1:8000>.
- API docs: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>

## Train the Drebin-215 ML Model (Optional — rule-only works without it)
```bash
uv sync --frozen --extra dev --extra analysis --extra ml
uv run python ml/download.py     # downloads feature-only CSVs into gitignored data/raw/
uv run python ml/prepare.py      # feature parity gate (202/215 kept) + dedup + stratified split
uv run python ml/train.py        # CV tuning, calibration, ablations, evasion test -> models/
uv run python ml/evaluate.py     # prints real test metrics
```
See [docs/MODEL_CARD.md](docs/MODEL_CARD.md) for verified test metrics and honest 2010–2012 dataset limitations.

## CLI Usage
```bash
uv run apkrisk scan path/to/app.apk --claim wedding_invite --format text
uv run apkrisk scan path/to/app.apk --format json -o report.json
uv run apkrisk scan path/to/app.apk --format html -o report.html
```

## Android Debug Build & USB Mode
```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export ANDROID_HOME="$HOME/Android/Sdk"
make android-debug
./scripts/connect-usb.sh
adb install -r frontend/android/app/build/outputs/apk/debug/app-debug.apk
```
See [docs/MOBILE_TESTING.md](docs/MOBILE_TESTING.md) for the manual phone test checklist.

## Verification Commands
```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
cd frontend && npm run lint && npm run test && npm run build && npm run test:e2e
```

## Documentation
- [docs/SPEC.md](docs/SPEC.md) — full specification
- [docs/DESIGN.md](docs/DESIGN.md) — calm accessibility-first design guide
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — pipeline & design decisions
- [docs/MODEL_CARD.md](docs/MODEL_CARD.md) — verified Drebin-215 results & limits
- [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) — upload, XSS, LLM, Wi-Fi & sandbox risks
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — requirements before any public hosting
- [docs/MOBILE_TESTING.md](docs/MOBILE_TESTING.md) — Android checklist
- [docs/DEMO.md](docs/DEMO.md) — 3-minute demo script
- [docs/PROGRESS.md](docs/PROGRESS.md) — session progress log

## License
MIT License — see [LICENSE](LICENSE).

# APK Risk Analyser

Repository: <https://github.com/RajatKulkarni3/GoaBuildathon27>

> **Status: Stage A (Setup) only.** This repository currently contains only the project scaffold, configuration, CI, design specification, a FastAPI `GET /health` endpoint, a React app shell with empty placeholder pages, and a Capacitor Android debug shell that checks `/health` over USB. Product features, APK analysis, rules, ML models, and sandbox code have **not** been built yet.

See [docs/SPEC.md](docs/SPEC.md) for the full specification and [docs/DESIGN.md](docs/DESIGN.md) for the visual and UX design guide.

## Non-Negotiable Principles
- Static analysis by default; uploaded APKs are never executed on a real phone or the host.
- No APK/AAB files, datasets, models, secrets, or keystores are ever committed to git.
- Never call an app "safe" — bands are `High risk`, `Needs review`, and `No major indicators found`.
- Fully functional without any LLM API key.

## Prerequisites
- **Git**
- **Docker** + **Docker Compose** (recommended one-command run)
- Or for local development without Docker:
  - **uv** (`0.13.14`+) and **Python 3.12**
  - **Node.js 24 LTS** and **npm 11+**
- For Android debug builds & USB testing:
  - **JDK 21** (explicitly set `JAVA_HOME` if a newer JDK is active)
  - **Android SDK** (`platform-tools` / `adb`, `platforms;android-37`, matching `build-tools`)

## Quick Start (One Command)
```bash
git clone https://github.com/RajatKulkarni3/GoaBuildathon27.git
cd GoaBuildathon27
docker compose up --build
```
Then open <http://127.0.0.1:8000>.

- Health endpoint: <http://127.0.0.1:8000/health>
- OpenAPI docs: <http://127.0.0.1:8000/docs>

*(Alternatively, run `./start.sh` on Linux/macOS or `start.bat` on Windows. If Docker is not running, the script falls back to `uv` on `127.0.0.1:8000`.)*

The server binds to **`127.0.0.1:8000` only** and runs as a non-root user inside the container.

## Local Development
```bash
# Install backend + frontend dependencies
make setup

# Run linters (Ruff + TypeScript/ESLint check)
make lint

# Run unit tests (pytest + Vitest)
make test

# Build frontend into frontend/dist
make build

# Run Playwright smoke tests (after: cd frontend && npx playwright install chromium)
make e2e

# Regenerate frontend/src/api/schema.d.ts from FastAPI OpenAPI schema
make openapi-types
```

## Optional Dependency Groups (`pyproject.toml`)
Stage A installs only core FastAPI runtime dependencies (plus `dev` for lint/tests). Later stages use locked optional extras:
```bash
uv sync --extra analysis   # androguard
uv sync --extra ml         # pandas, scikit-learn, shap, joblib
uv sync --extra llm        # google-genai (optional)
```

## Android Debug Build & USB Connection
Build the debug APK (outputs are gitignored):
```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64   # adjust to your JDK 21 path
export ANDROID_HOME="$HOME/Android/Sdk"
make android-debug
```
APK output path: `frontend/android/app/build/outputs/apk/debug/app-debug.apk`.

Run the backend on your computer (`docker compose up` or `./start.sh`), connect your Android phone with USB debugging enabled, and forward port `8000`:
```bash
./scripts/connect-usb.sh     # Windows: scripts\connect-usb.bat
adb install -r frontend/android/app/build/outputs/apk/debug/app-debug.apk
```
The app reaches `http://127.0.0.1:8000/health` over the phone's own localhost tunnel — the server is never exposed to Wi-Fi or the internet. Cleartext HTTP is restricted in `network_security_config.xml` to `localhost` and `127.0.0.1` only.

## Project Layout
```
.agents/AGENTS.md       Working and safety rules
.github/workflows/      GitHub Actions CI (lint, test, web build, Docker, Android APK artifact)
backend/app/            FastAPI app shell + Stage B placeholders (api, analysis, core, db, cli)
backend/tests/          pytest tests
frontend/src/           React + TS + Vite + Tailwind app shell, platform adapter, i18n
frontend/tests/         Vitest + Playwright tests
frontend/android/       Capacitor Android project (build outputs gitignored)
rules/                  Rule catalogue placeholder
ml/                     Dataset / training / evaluation placeholders
docs/                   SPEC, DESIGN, and Stage B documentation placeholders
scripts/                USB adb reverse helper scripts
```

## License
MIT License — see [LICENSE](LICENSE).

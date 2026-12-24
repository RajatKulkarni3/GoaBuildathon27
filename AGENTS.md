# AGENTS.md

**Current scope:** Stage A (setup) only until the user types `BUILD`.

Read these before making changes:
- [.agents/AGENTS.md](.agents/AGENTS.md) — non-negotiable working and safety rules (sections 0 and 2 of the spec).
- [docs/SPEC.md](docs/SPEC.md) — full specification for **APK Risk Analyser**.

## Repository
- Remote: `https://github.com/RajatKulkarni3/GoaBuildathon27`
- Layout: repo root holds the project directly (no nested `apk-risk-analyser/` folder).

## Build and Test Commands
```bash
# Backend (Python 3.12 via uv)
uv sync --extra dev
uv run ruff check .
uv run ruff format --check .
uv run pytest

# Frontend (Node 24 LTS)
cd frontend
npm ci
npm run lint
npm run test
npm run build
npm run test:e2e

# Generate OpenAPI TypeScript types (after backend edits)
make openapi-types

# Run locally with Docker (127.0.0.1:8000 only)
docker compose up --build

# Android debug APK (requires JDK 21 and Android SDK)
make android-debug

# USB phone helper (forwards phone localhost:8000 -> computer localhost:8000)
./scripts/connect-usb.sh
```

See [README.md](README.md) for setup details and troubleshooting.

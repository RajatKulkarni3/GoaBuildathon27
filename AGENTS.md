# AGENTS.md

**Product display name:** Vigil (APK Risk Analyser). Keep existing repository, package, and app identifiers.

At the start of every session, read [docs/PROGRESS.md](docs/PROGRESS.md) and these rules:
- [.agents/AGENTS.md](.agents/AGENTS.md) — permissions, zero-spending hard rule, non-negotiable safety rules, and the **Agent Autonomy and Safety Policy**.
- [docs/MASTER_PROMPT.md](docs/MASTER_PROMPT.md) — full master prompt.
- [docs/SPEC.md](docs/SPEC.md) — full specification for **Vigil (APK Risk Analyser)**.

Update [docs/PROGRESS.md](docs/PROGRESS.md) after every completed task/phase.

## Mandatory Policy Summary (Full Text in `.agents/AGENTS.md`)
- **Workspace boundary:** Only operate inside `/home/rajat/Documents/Personal Study/Projects/GoaBuildathon27`. Do not read unrelated files or modify anything outside this repo, including shell, OS, user, or system configuration.
- **Commands:** Run routine dev commands and free local installs independently. Never use `sudo`, root, or system-wide installs. Never run destructive commands outside the repo or recursive deletes without verifying the exact target. Inspect untrusted commands first.
- **Git safety:** Work only on `main`. Inspect `git status` before making changes, never overwrite/discard uncommitted work, and never force-push, rewrite history, or change repo visibility. Commit and push normally when a phase is complete.
- **Zero spending:** Use Gemini only via the existing included Antigravity subscription. No API keys, billing accounts, paid services, credits, or trials. Stop if an operation could incur a cost.
- **Project & safety rules:** Follow `docs/MASTER_PROMPT.md` and `docs/SPEC.md`. Do not bypass tests, weaken security, commit/generate/download malware, run uploaded APKs outside the isolated sandbox, or introduce extra AI agents/APIs.
- **Checkpoints & reporting:** Follow the staged `BUILD`/`NEXT` workflow (one phase at a time; wait for `NEXT` before starting the next phase). At phase end, run relevant tests, inspect changes (`git status`, `git diff`, `git diff --check`), commit/push, update `docs/PROGRESS.md`, and report: files created/modified, commands executed, tests passed/failed, git commit/push status, remaining issues, and anything requiring manual intervention.

## Repository
- Remote: `https://github.com/RajatKulkarni3/GoaBuildathon27`
- Layout: repo root holds the project directly (no nested `apk-risk-analyser/` folder).

## Build and Test Commands
```bash
# Backend (Python 3.12 via uv)
uv sync --frozen --extra dev --extra analysis --extra ml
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
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export ANDROID_HOME="$HOME/Android/Sdk"
make android-debug

# USB phone helper (forwards phone localhost:8000 -> computer localhost:8000)
./scripts/connect-usb.sh
```

See [README.md](README.md) for setup details and troubleshooting.

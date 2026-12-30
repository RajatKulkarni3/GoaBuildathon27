#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  exec docker compose up --build
fi

echo "Docker daemon is not running; starting locally with uv on http://127.0.0.1:8000 ..."
if [ ! -d frontend/dist ]; then
  (cd frontend && npm ci && npm run build)
fi
uv sync --frozen --no-dev --extra analysis --extra ml
exec uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-8000}"

if ! command -v adb >/dev/null 2>&1; then
  if [ -x "$HOME/Android/Sdk/platform-tools/adb" ]; then
    export PATH="$HOME/Android/Sdk/platform-tools:$PATH"
  else
    echo "Error: adb not found. Install Android SDK platform-tools and add it to PATH." >&2
    exit 1
  fi
fi

echo "Waiting for an authorized Android device over USB..."
adb wait-for-device
adb reverse "tcp:${PORT}" "tcp:${PORT}"
echo "Forwarded phone http://127.0.0.1:${PORT} -> computer http://127.0.0.1:${PORT}"
echo "Active reverse tunnels:"
adb reverse --list

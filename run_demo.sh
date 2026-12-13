#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${PORT:-8765}"

if ! command -v zstd >/dev/null 2>&1; then
  echo "Error: system 'zstd' binary is required (e.g. 'brew install zstd' or 'apt install zstd')." >&2
  exit 1
fi

TMP_CHECK="$(mktemp -d)" && rmdir "$TMP_CHECK"

echo "Starting Diffgolf Shenzhen Track 1 Offline Demo on http://127.0.0.1:${PORT}"
echo "100% offline · zero external CDN · zero wallet connections · genuine dual-validator decode"
cd "$ROOT_DIR"

if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  exec "$ROOT_DIR/.venv/bin/python" -m uvicorn demo.server:app --host 127.0.0.1 --port "$PORT"
elif command -v uv >/dev/null 2>&1; then
  exec uv run --offline --frozen python -m uvicorn demo.server:app --host 127.0.0.1 --port "$PORT"
else
  exec python3 -m uvicorn demo.server:app --host 127.0.0.1 --port "$PORT"
fi
